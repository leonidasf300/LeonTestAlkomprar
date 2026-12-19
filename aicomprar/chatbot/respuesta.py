"""Step 4 of the chatbot: the answer in Spanish, written only from the statistics and the examples.

The LLM writes the prose and cites the numbered sources; the code then checks the citations,
guarantees the key figures computed by SQL and builds the structured citation list.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from ..config import Config
from ..proveedores import LLM
from ..registro import CANAL_NOTICIA
from .estadisticas import Estadisticas
from .filtros import Filtros, normalizar

MAX_EXTRACTO = 280
MIN_CITAS = 2
SIN_DATOS = "No hay datos suficientes"


@dataclass
class Cita:
    numero: int
    id: str
    fecha: date
    fuente: str               # amazon2023, web_noticias
    tipo: str                 # "reseña de cliente" or "noticia del sector"
    extracto: str
    url: str | None = None
    medio: str | None = None  # outlet, for news
    categoria: str | None = None
    rating: int | None = None
    sentimiento: str | None = None

    def como_texto(self) -> str:
        origen = f"{self.fuente} ({self.tipo}{', ' + self.medio if self.medio else ''})"
        return f"[{self.numero}] {self.fecha.isoformat()} · {origen} · \"{self.extracto}\" · id {self.id}"


@dataclass
class Respuesta:
    pregunta: str
    texto: str
    citas: list[Cita] = field(default_factory=list)
    filtros: Filtros | None = None
    periodo: str = ""
    estadisticas: dict = field(default_factory=dict)
    suficiente: bool = True   # False when the answer is "no hay datos suficientes"

    def como_texto(self) -> str:
        """Plain rendering for the terminal: answer followed by the citations (date · source · excerpt)."""
        if not self.citas:
            return self.texto
        return self.texto + "\n\nCitas:\n" + "\n".join(c.como_texto() for c in self.citas)


def instrucciones(cfg: Config) -> str:
    return f"""Eres el analista de percepción de clientes de {cfg.empresa_nombre}, un retailer de tecnología. \
Respondes preguntas del equipo de Mercadeo.

Reglas:
1. Responde siempre en español, en un máximo de 150 palabras, directo al punto.
2. Usa únicamente las ESTADÍSTICAS y las FUENTES que recibes. No inventes cifras, productos ni promociones.
3. Empieza con las cifras clave de las ESTADÍSTICAS, copiadas tal como aparecen: porcentajes, conteos y los \
nombres exactos de categorías, temas o promociones.
4. Ilustra con las FUENTES y cítalas con su número entre corchetes, por ejemplo [1] o [3]. Cita al menos dos \
fuentes y nunca un número que no esté en la lista.
5. Las reseñas son opiniones de clientes y están en inglés: parafraséalas en español. Las noticias son contexto \
del sector, no opiniones de clientes: preséntalas como "según noticias del sector".
6. Si las ESTADÍSTICAS incluyen una limitación, menciónala."""


def extracto(reg: dict) -> str:
    texto = reg["titulo"] if reg["texto"].startswith(reg["titulo"][:40] or "\0") else f"{reg['titulo']}. {reg['texto']}"
    texto = " ".join(texto.split())
    return texto if len(texto) <= MAX_EXTRACTO else texto[:MAX_EXTRACTO].rsplit(" ", 1)[0] + "…"


def a_cita(numero: int, reg: dict) -> Cita:
    es_noticia = reg["canal"] == CANAL_NOTICIA
    return Cita(numero=numero, id=reg["id"], fecha=reg["fecha"].date(), fuente=reg["fuente"],
                tipo="noticia del sector" if es_noticia else "reseña de cliente", extracto=extracto(reg),
                url=reg.get("url"), medio=reg.get("marca") if es_noticia else None,
                categoria=None if es_noticia else reg.get("categoria"), rating=reg.get("rating"),
                sentimiento=reg.get("sentimiento"))


def _linea_fuente(c: Cita) -> str:
    if c.tipo == "noticia del sector":
        detalle = c.medio or "medio desconocido"
    else:
        detalle = " · ".join(x for x in (c.categoria, f"{c.rating} estrellas" if c.rating else None,
                                         f"sentimiento {c.sentimiento}" if c.sentimiento else None) if x)
    return f"[{c.numero}] {c.tipo} · {c.fecha.isoformat()} · {detalle} · \"{c.extracto}\""


def construir_prompt(pregunta: str, periodo: str, est: Estadisticas, fuentes: list[Cita]) -> str:
    return (f"PREGUNTA: {pregunta}\nPERIODO: {periodo}\n\nESTADÍSTICAS (calculadas con SQL sobre la base):\n"
            f"{est.texto}\n\nFUENTES:\n" + "\n".join(_linea_fuente(c) for c in fuentes) + "\n\nRESPUESTA:")


def faltan_hechos(texto: str, hechos: list[str]) -> list[str]:
    """Key facts missing from the answer (accent- and case-insensitive; percentages match whole numbers)."""
    plano = re.sub(r"\s+%", "%", normalizar(texto))
    faltan = []
    for hecho in hechos:
        h = normalizar(hecho)
        presente = re.search(rf"(?<![\d.,]){re.escape(h)}", plano) if re.fullmatch(r"\d+%", h) else h in plano
        if not presente:
            faltan.append(hecho)
    return faltan


def componer(texto_llm: str, est: Estadisticas, fuentes: list[Cita]) -> tuple[str, list[Cita]]:
    """Validate the LLM draft: drop citations that do not exist, guarantee the key figures and at least
    MIN_CITAS citations (and one news item when the question is about promotions)."""
    validos = {c.numero for c in fuentes}
    texto = re.sub(r"\[(\d+)\]", lambda m: m.group(0) if int(m.group(1)) in validos else "", texto_llm).strip()
    if faltan_hechos(texto, est.hechos):
        texto += f"\n\n**Cifras clave (SQL):** {est.resumen[0].upper()}{est.resumen[1:]}"
    citados = {int(n) for n in re.findall(r"\[(\d+)\]", texto)}
    citas = [c for c in fuentes if c.numero in citados]
    if est.intencion == "promociones" and not any(c.tipo == "noticia del sector" for c in citas):
        citas += [c for c in fuentes if c.tipo == "noticia del sector"][:1]
    for c in fuentes:  # top-ranked sources complete the minimum when the LLM cited too few
        if len(citas) >= MIN_CITAS:
            break
        if c not in citas:
            citas.append(c)
    return texto, sorted(citas, key=lambda c: c.numero)


def redactar(llm: LLM, cfg: Config, pregunta: str, periodo: str, est: Estadisticas,
             fuentes: list[Cita]) -> tuple[str, list[Cita]]:
    borrador = llm.generar(instrucciones(cfg), construir_prompt(pregunta, periodo, est, fuentes), max_tokens=450)
    return componer(borrador, est, fuentes)


def sin_datos(cfg: Config, motivo: str) -> str:
    return (f"{SIN_DATOS} para responder: {motivo}. La base cubre {cfg.descripcion_ventana()} "
            "y solo incluye los registros ya cargados y analizados.")
