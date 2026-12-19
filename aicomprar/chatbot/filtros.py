"""Step 1 of the chatbot: filters and intent from the question.

The LLM proposes the filters as JSON; the code validates them against the question (explicit time
expressions are parsed deterministically, and topic, category and sentiment filters must be backed
by a word of the question). If the LLM fails, the rule-based extraction alone is used.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from typing import Literal

from pydantic import BaseModel, Field

from ..config import MESES_ES, Config
from ..enriquecimiento import SENTIMIENTOS, TEMAS
from ..proveedores import LLM, SalidaInvalidaError, generar_json
from ..registro import TAXONOMIA

log = logging.getLogger(__name__)

INTENCIONES = ("opinion_general", "ranking_productos", "promociones", "quejas", "mejor_valorados")


class FiltrosLLM(BaseModel):
    """JSON the LLM must return."""
    meses: list[int]
    temporada: int | None
    temas: list[Literal[TEMAS]]  # type: ignore[valid-type]
    sentimiento: Literal[SENTIMIENTOS] | None  # type: ignore[valid-type]
    categoria: Literal[TAXONOMIA] | None  # type: ignore[valid-type]
    intencion: Literal[INTENCIONES]  # type: ignore[valid-type]


class Filtros(BaseModel):
    """Validated filters used by the rest of the flow."""
    meses: list[int] = Field(default_factory=list)
    temporada: int | None = None
    temas: list[str] = Field(default_factory=list)
    sentimiento: str | None = None
    categoria: str | None = None
    intencion: str = "opinion_general"
    fuera_de_ventana: bool = False
    origen: str = "llm"   # "llm" or "reglas" (fallback)

    def meses_efectivos(self, cfg: Config) -> list[int]:
        """Months to filter by: explicit months, else those of the season, else [] (whole window)."""
        if self.meses:
            return sorted(set(self.meses))
        return cfg.meses_de_temporada(self.temporada) if self.temporada else []


# --- rule-based extraction ------------------------------------------------------------
ORDINALES = {"primer": 1, "primero": 1, "primera": 1, "segundo": 2, "segunda": 2, "tercer": 3, "tercero": 3,
             "tercera": 3, "cuarto": 4, "cuarta": 4, "quinto": 5, "quinta": 5, "sexto": 6, "sexta": 6,
             "uno": 1, "dos": 2, "tres": 3}
# A filter is kept only when one of these word prefixes appears in the question.
CLAVES_TEMA = {
    "entrega": ("entrega", "envio", "despacho", "domicilio", "empaque"),
    "devolución": ("devoluc", "reembolso", "garantia"),
    "servicio al cliente": ("servicio", "atencion", "soporte"),
    "calidad": ("calidad", "material", "durab"),
    "precio u oferta": ("precio", "costo", "caro", "barat"),
    "funcionamiento": ("funciona", "rendimiento", "defect", "falla"),
    "facilidad de uso": ("facilidad", "instalac", "configurac", "usabilidad"),
    "compatibilidad": ("compatib",),
    "diseño": ("diseno", "tamano", "comodidad", "apariencia"),
}
CLAVES_CATEGORIA = {
    "Computadores y tablets": ("computador", "portatil", "laptop", "tablet", "monitor"),
    "Audio": ("audio", "audifono", "auricular", "parlante", "sonido"),
    "TV y video": ("televisor", "television", "tv", "proyector"),
    "Celulares y wearables": ("celular", "telefono", "smartwatch", "reloj", "wearable"),
    "Accesorios": ("accesorio", "cable", "cargador", "funda"),
    "Cámaras y seguridad": ("camara", "seguridad", "vigilancia"),
}
CLAVES_SENTIMIENTO = {
    "negativo": ("negativ", "queja", "mal", "critic", "insatisf", "reclam"),
    "positivo": ("positiv", "buen", "elogi", "satisfech", "favorable"),
    "neutro": ("neutr",),
}
CLAVES_INTENCION = (  # first match wins
    ("quejas", ("queja", "reclam", "problema", "inconform", "molest", "insatisf", "falla")),
    ("promociones", ("descuento", "promoci", "oferta", "rebaja", "campan", "black friday", "cyber", "prime day")),
    ("mejor_valorados", ("mejores comentario", "mejor comentario", "mejor valorad", "mejor calificad",
                         "mejores opinion", "mejores resen", "mas valorad", "mejor recibid", "favorit")),
    ("ranking_productos", ("visibilidad", "interes", "popular", "mas vendid", "mas comentad", "mas resen",
                           "mas mencion", "destacad", "tendencia")),
)


def normalizar(texto: str) -> str:
    """Lowercase without accents, for keyword matching."""
    return unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()


def _con_prefijo(texto: str, claves: tuple[str, ...]) -> bool:
    return any(re.search(rf"\b{re.escape(c)}", texto) for c in claves)


def _periodo(texto: str, cfg: Config) -> tuple[list[int], int | None, bool, bool]:
    """(months, season, outside window, explicit) from time expressions such as 'mes 5' or 'julio'."""
    n, meses, temporada, fuera = cfg.ventana_meses, [], None, False
    numeros: list[int] = []
    for m in re.finditer(r"\bmes(?:es)?\s+(\d+(?:\s*(?:,|y|e|al?|-)\s*\d+)*)", texto):
        valores = [int(x) for x in re.findall(r"\d+", m.group(1))]
        if len(valores) == 2 and re.search(r"\d\s*(?:al?|-)\s*\d", m.group(1)):
            valores = list(range(valores[0], valores[1] + 1))
        numeros += valores
    for palabra, valor in ORDINALES.items():
        if re.search(rf"\b{palabra} mes\b", texto):
            numeros.append(valor)
        if re.search(rf"\b{palabra} temporada\b|\btemporada {palabra}\b", texto):
            temporada = valor
    if re.search(r"\bultimo mes\b", texto):
        numeros.append(n)
    if (m := re.search(r"\btemporada (\d+)\b", texto)):
        temporada = int(m.group(1))
    nombres_ventana = {MESES_ES[cfg.inicio_mes(i).month - 1]: i for i in range(1, n + 1)}
    for nombre in MESES_ES:
        if re.search(rf"\b{nombre}\b", texto):
            numeros.append(nombres_ventana.get(nombre, 0))
    anios = {cfg.inicio_mes(i).year for i in range(1, n + 1)}
    if any(int(a) not in anios for a in re.findall(r"\b(?:19|20)\d{2}\b", texto)):
        fuera = True
    explicito = bool(numeros) or temporada is not None or fuera
    meses = sorted({x for x in numeros if 1 <= x <= n})
    if any(not 1 <= x <= n for x in numeros) or (temporada is not None and temporada not in (1, 2)):
        fuera = True
    return meses, temporada if temporada in (1, 2) else None, fuera, explicito


def filtros_por_reglas(pregunta: str, cfg: Config) -> tuple[Filtros, bool]:
    """Keyword-based filters (the fallback) and whether the question has an explicit time expression."""
    texto = normalizar(pregunta)
    meses, temporada, fuera, explicito = _periodo(texto, cfg)
    intencion = next((i for i, claves in CLAVES_INTENCION if _con_prefijo(texto, claves)), "opinion_general")
    return Filtros(
        meses=meses, temporada=temporada, fuera_de_ventana=fuera, intencion=intencion, origen="reglas",
        temas=[t for t, claves in CLAVES_TEMA.items() if _con_prefijo(texto, claves)],
        sentimiento=next((s for s, claves in CLAVES_SENTIMIENTO.items() if _con_prefijo(texto, claves)), None),
        categoria=next((c for c, claves in CLAVES_CATEGORIA.items() if _con_prefijo(texto, claves)), None),
    ), explicito


# --- LLM extraction ---------------------------------------------------------------------
def instrucciones(cfg: Config) -> str:
    tabla = "; ".join(f"mes {i} = {cfg.nombre_mes(i)}" for i in range(1, cfg.ventana_meses + 1))
    return f"""You extract search filters from a question asked in Spanish by the Marketing team of \
{cfg.empresa_nombre}, a consumer-electronics retailer. Reply with one JSON object and nothing else.

The data covers {cfg.ventana_meses} months: {tabla}. \
Temporada 1 = meses {cfg.meses_de_temporada(1)}; temporada 2 = meses {cfg.meses_de_temporada(2)}.

Fields:
- "meses": window month numbers the question refers to, [] if none. "mes 5" is window month 5 (not May); \
a month name maps through the table above.
- "temporada": 1 or 2 only when the question says temporada (season); otherwise null.
- "temas": only aspects the question explicitly asks about, from {list(TEMAS)}. Usually [].
- "sentimiento": "positivo", "neutro" or "negativo" only if the question is restricted to that kind of \
opinion; otherwise null.
- "categoria": one of {list(TAXONOMIA)} only if the question names that product category; otherwise null.
- "intencion": one of
  "opinion_general": what people thought or said, overall perception, sentiment
  "ranking_productos": which products or categories got the most attention, visibility, interest or volume
  "promociones": discounts, promotions, campaigns, sales events
  "quejas": complaints, problems, what went wrong
  "mejor_valorados": which products or categories are best rated or received the best comments

Examples:
Q: ¿Cómo se sintieron los clientes en {cfg.nombre_mes(2).split()[0]}?
A: {{"meses":[2],"temporada":null,"temas":[],"sentimiento":null,"categoria":null,"intencion":"opinion_general"}}
Q: ¿De qué se quejaron los compradores de audífonos en la segunda temporada?
A: {{"meses":[],"temporada":2,"temas":[],"sentimiento":"negativo","categoria":"Audio","intencion":"quejas"}}
Q: ¿Qué se dijo sobre la entrega en los meses 2 y 6?
A: {{"meses":[2,6],"temporada":null,"temas":["entrega"],"sentimiento":null,"categoria":null,"intencion":"opinion_general"}}
Q: ¿Qué campañas tuvieron más eco?
A: {{"meses":[],"temporada":null,"temas":[],"sentimiento":null,"categoria":null,"intencion":"promociones"}}"""


def extraer_filtros(pregunta: str, llm: LLM, cfg: Config) -> Filtros:
    """LLM extraction validated against the question; rule-based fallback when the LLM output is invalid."""
    reglas, periodo_explicito = filtros_por_reglas(pregunta, cfg)
    try:
        crudo = generar_json(llm, instrucciones(cfg), f"Q: {pregunta}\nA:", FiltrosLLM, max_tokens=120, reintentos=1)
    except SalidaInvalidaError as e:
        log.warning("Filter extraction fell back to rules: %s", e)
        return reglas
    if periodo_explicito:  # 'mes 5', 'julio', 'primera temporada': the deterministic reading wins
        meses, temporada = reglas.meses, reglas.temporada
    else:
        meses = sorted({m for m in crudo.meses if 1 <= m <= cfg.ventana_meses})
        temporada = crudo.temporada if crudo.temporada in (1, 2) else None
    filtros = Filtros(
        meses=meses, temporada=temporada, fuera_de_ventana=reglas.fuera_de_ventana, intencion=crudo.intencion,
        # Filters the question does not back with a word are dropped: a 7B model tends to over-fill them.
        temas=[t for t in dict.fromkeys(crudo.temas) if t in reglas.temas],
        sentimiento=crudo.sentimiento if crudo.sentimiento == reglas.sentimiento else None,
        categoria=crudo.categoria if crudo.categoria == reglas.categoria else None,
    )
    log.info("Filters: %s (LLM raw: %s)", filtros.model_dump(exclude_defaults=True), crudo.model_dump())
    return filtros
