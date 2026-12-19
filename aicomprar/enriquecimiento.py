"""LLM enrichment: sentiment, topics, promotion or event mentioned and a one-line summary.

Resumable and idempotent: one row per record and method (primary key), committed record by record,
and each run only takes the records of the requested sample that are still pending.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Literal

import psycopg
from pydantic import BaseModel, Field, field_validator

from . import db
from .proveedores import LLM, SalidaInvalidaError, crear_llm, generar_json
from .registro import CANAL_NOTICIA, CANAL_RESENA

log = logging.getLogger(__name__)

METODO_LLM = "llm"
SENTIMIENTOS = ("positivo", "neutro", "negativo")
TEMAS = ("calidad", "funcionamiento", "precio u oferta", "entrega", "devolución", "servicio al cliente",
         "facilidad de uso", "compatibilidad", "diseño", "otro")
SIN_PROMO = "ninguna"
PROMO_GENERICA = "oferta o descuento"
PROMOS = ("Prime Day", "Prime Early Access", "Black Friday", "Cyber Monday", "Navidad", "Amor y Amistad",
          "Día sin IVA", "Regreso a clases", PROMO_GENERICA)
MAX_TEXTO = 1500  # characters of the record sent to the LLM

# Fixed instructions (never interpolated) so Ollama reuses its prompt cache; compact JSON keys keep
# generation short, which is what dominates the time on CPU.
INSTRUCCIONES = """You label customer feedback for a consumer-electronics retailer. The input is one record: \
a product review (in English) or a news headline (in Spanish). Reply with one compact JSON object and nothing else:
{"s": sentiment, "t": [topics], "p": promotion, "r": summary}

s — overall sentiment: "positivo", "neutro" or "negativo". For a review, how the author feels about the \
product or the shopping experience; mixed or lukewarm opinions are "neutro". For news, the tone for shoppers.
t — 1 to 3 topics from this closed list, most important first:
  "calidad" (build quality, materials, durability)
  "funcionamiento" (whether it works, performance, defects, failures)
  "precio u oferta" (price, value for money, deals, discounts)
  "entrega" (shipping, delivery time, packaging, damaged or missing on arrival)
  "devolución" (returns, refunds, replacements, warranty)
  "servicio al cliente" (seller or support attention)
  "facilidad de uso" (setup, installation, instructions, usability)
  "compatibilidad" (fit or compatibility with other devices)
  "diseño" (looks, size, comfort)
  "otro"
p — the sales event or promotion explicitly mentioned: "Prime Day", "Prime Early Access", "Black Friday", \
"Cyber Monday", "Navidad" (Christmas season or Christmas gifts), "Amor y Amistad", "Día sin IVA", \
"Regreso a clases", "oferta o descuento" (a sale, deal, coupon or discount with no named event), or "ninguna".
r — one-line summary, always written in Spanish (translate the idea, never copy English text), at most 15 words."""


class SalidaEnriquecimiento(BaseModel):
    """Compact JSON the LLM must return (also used as the JSON Schema that constrains Ollama)."""
    s: Literal[SENTIMIENTOS]  # type: ignore[valid-type]
    t: list[Literal[TEMAS]] = Field(min_length=1)  # type: ignore[valid-type]
    p: Literal[PROMOS + (SIN_PROMO,)]  # type: ignore[valid-type]
    r: str

    @field_validator("t")
    @classmethod
    def _temas_unicos(cls, temas: list[str]) -> list[str]:
        return list(dict.fromkeys(temas))[:3]

    @field_validator("r")
    @classmethod
    def _resumen_corto(cls, resumen: str) -> str:
        return " ".join(resumen.split())[:240]


@dataclass
class ResumenEnriquecimiento:
    procesados: int = 0
    fallidos: int = 0
    pendientes: int = 0
    segundos: float = 0.0


def texto_para_llm(reg: dict) -> str:
    if reg["canal"] == CANAL_NOTICIA:
        cuerpo = reg["titulo"] if reg["texto"].startswith(reg["titulo"][:40]) else f"{reg['titulo']}\n{reg['texto']}"
        return f"[news]\n{cuerpo[:MAX_TEXTO]}"
    producto = f"Product: {reg['producto_titulo'][:100]}\n" if reg.get("producto_titulo") else ""
    return f"[review]\n{producto}Title: {reg['titulo']}\nText: {reg['texto'][:MAX_TEXTO]}"


# The review sample is proportional by month and star bucket. Records are ranked by their relative
# position inside the stratum, so the first N per month form a proportional sample and a larger N
# always contains the smaller one (100 per month reuses the 20 already enriched). por_mes NULL = all.
SQL_PENDIENTES = f"""
WITH estratos AS (
    SELECT id, mes,
           row_number() OVER e AS pos, count(*) OVER (PARTITION BY mes, estrato) AS n_estrato
    FROM (SELECT id, mes, CASE WHEN rating <= 2 THEN 'neg' WHEN rating = 3 THEN 'neu' ELSE 'pos' END AS estrato
          FROM registros WHERE canal = '{CANAL_RESENA}') r
    WINDOW e AS (PARTITION BY mes, estrato ORDER BY md5(id))
), muestra AS (
    SELECT id FROM (SELECT id, row_number() OVER (PARTITION BY mes ORDER BY (pos - 0.5) / n_estrato, md5(id)) AS orden
                    FROM estratos) o
    WHERE %(por_mes)s::int IS NULL OR orden <= %(por_mes)s::int
    UNION ALL
    SELECT id FROM registros WHERE canal <> '{CANAL_RESENA}'
)
SELECT r.id, r.canal, r.titulo, r.texto, r.producto_titulo
FROM muestra m
JOIN registros r ON r.id = m.id
LEFT JOIN enriquecimiento e ON e.registro_id = r.id AND e.metodo = '{METODO_LLM}'
WHERE (e.registro_id IS NULL OR (%(reintentar)s AND e.error IS NOT NULL))
  AND (%(fuentes)s::text[] IS NULL OR r.fuente = ANY(%(fuentes)s::text[]))
ORDER BY md5(r.id)
"""

SQL_GUARDAR = f"""
INSERT INTO enriquecimiento (registro_id, metodo, sentimiento, temas, promo, resumen, error, creado_en)
VALUES (%(id)s, '{METODO_LLM}', %(sentimiento)s, %(temas)s, %(promo)s, %(resumen)s, %(error)s, now())
ON CONFLICT (registro_id, metodo) DO UPDATE SET sentimiento = EXCLUDED.sentimiento, temas = EXCLUDED.temas,
    promo = EXCLUDED.promo, resumen = EXCLUDED.resumen, error = EXCLUDED.error, creado_en = EXCLUDED.creado_en
"""


def enriquecer_registro(llm: LLM, reg: dict) -> dict:
    """Row for the enriquecimiento table. Invalid LLM output (after retries) yields flagged defaults."""
    try:
        salida = generar_json(llm, INSTRUCCIONES, texto_para_llm(reg), SalidaEnriquecimiento, max_tokens=120)
    except SalidaInvalidaError as e:
        log.error("Enrichment failed for %s, default values stored and flagged: %s", reg["id"], e)
        return {"id": reg["id"], "sentimiento": "neutro", "temas": [], "promo": None, "resumen": None,
                "error": str(e)[:300]}
    return {"id": reg["id"], "sentimiento": salida.s, "temas": salida.t,
            "promo": None if salida.p == SIN_PROMO else salida.p, "resumen": salida.r, "error": None}


def enriquecer(conn: psycopg.Connection, *, por_mes: int | None = 20, limite: int | None = None,
               fuentes: list[str] | None = None, reintentar_fallidos: bool = False,
               llm: LLM | None = None) -> ResumenEnriquecimiento:
    """Enrich the pending records of the sample: `por_mes` reviews per month (None = all) plus the news.

    `limite` caps how many records this run processes. Safe to interrupt and relaunch.
    """
    llm = llm or crear_llm()
    pendientes = db.consultar(conn, SQL_PENDIENTES, {"por_mes": por_mes, "fuentes": fuentes,
                                                    "reintentar": reintentar_fallidos})
    lote = pendientes[:limite] if limite is not None else pendientes
    resumen = ResumenEnriquecimiento(pendientes=len(pendientes))
    log.info("Enrichment: %d pending in the sample, %d in this run", len(pendientes), len(lote))
    inicio = time.monotonic()
    for i, reg in enumerate(lote, 1):
        fila = enriquecer_registro(llm, reg)
        conn.execute(SQL_GUARDAR, fila)
        conn.commit()  # record by record: an interruption loses nothing
        resumen.procesados += 1
        resumen.fallidos += fila["error"] is not None
        resumen.pendientes -= 1
        resumen.segundos = time.monotonic() - inicio
        if i % 10 == 0 or i == len(lote):
            log.info("Enriched %d/%d (%.1f s per record, %d failed)", i, len(lote), resumen.segundos / i,
                     resumen.fallidos)
    return resumen
