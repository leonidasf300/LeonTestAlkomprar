"""Trend queries for the Marketing panel (F15): one aggregated query per chart, all from the database.

Sentiment, complaint topics and promotions use the LLM enrichment (only enriched rows); volume and
interaction use every loaded review, like the chatbot statistics.
"""

from __future__ import annotations

import psycopg

from . import db
from .config import Config
from .enriquecimiento import PROMO_GENERICA
from .registro import CANAL_NOTICIA, CANAL_RESENA

JOIN_LLM = "LEFT JOIN enriquecimiento e ON e.registro_id = r.id AND e.metodo = 'llm' AND e.error IS NULL"
ES_RESENA = f"r.canal = '{CANAL_RESENA}'"


def etiqueta_mes(cfg: Config, mes: int) -> str:
    """Short label such as 'M1 · jul 2022' (window month number plus calendar month)."""
    nombre = cfg.nombre_mes(mes)                       # 'julio de 2022'
    mes_txt, anio = nombre.split(" de ")
    return f"M{mes} · {mes_txt[:3]} {anio}"


def resumen_base(conn: psycopg.Connection) -> dict:
    fila = db.consultar(conn, f"""
        SELECT count(*) FILTER (WHERE {ES_RESENA}) AS resenas,
               count(*) FILTER (WHERE r.canal = '{CANAL_NOTICIA}') AS noticias,
               count(e.registro_id) FILTER (WHERE {ES_RESENA}) AS resenas_enriquecidas,
               count(e.registro_id) FILTER (WHERE r.canal = '{CANAL_NOTICIA}') AS noticias_enriquecidas,
               min(r.fecha)::date AS desde, max(r.fecha)::date AS hasta
        FROM registros r {JOIN_LLM}""")[0]
    return fila


def sentimiento_por_mes(conn: psycopg.Connection) -> list[dict]:
    """Share of each sentiment per window month, over enriched customer reviews."""
    return db.consultar(conn, f"""
        SELECT r.mes, e.sentimiento, count(*) AS n,
               round(100.0 * count(*) / sum(count(*)) OVER (PARTITION BY r.mes), 1)::float AS pct
        FROM registros r {JOIN_LLM}
        WHERE {ES_RESENA} AND e.sentimiento IS NOT NULL
        GROUP BY r.mes, e.sentimiento ORDER BY r.mes, e.sentimiento""")


def quejas_por_mes(conn: psycopg.Connection, top: int = 5) -> list[dict]:
    """Topics of negative reviews per month, keeping the `top` topics overall."""
    return db.consultar(conn, f"""
        WITH quejas AS (
            SELECT r.mes, t.tema FROM registros r {JOIN_LLM} CROSS JOIN LATERAL unnest(e.temas) AS t(tema)
            WHERE {ES_RESENA} AND e.sentimiento = 'negativo'
        ), principales AS (
            SELECT tema FROM quejas GROUP BY tema ORDER BY count(*) DESC, tema LIMIT %(top)s
        )
        SELECT q.mes, q.tema, count(*) AS n FROM quejas q JOIN principales p USING (tema)
        GROUP BY q.mes, q.tema ORDER BY q.mes, n DESC""", {"top": top})


def categorias_por_temporada(conn: psycopg.Connection) -> list[dict]:
    """Per season and category: volume and interactions (all reviews) and % positive (enriched)."""
    return db.consultar(conn, f"""
        SELECT r.temporada, r.categoria, count(*) AS resenas,
               coalesce(sum(r.interacciones), 0) AS interacciones,
               count(e.sentimiento) AS enriquecidas,
               round(100.0 * count(*) FILTER (WHERE e.sentimiento = 'positivo')
                     / nullif(count(e.sentimiento), 0))::int AS pct_positivo
        FROM registros r {JOIN_LLM}
        WHERE {ES_RESENA}
        GROUP BY r.temporada, r.categoria ORDER BY r.temporada, resenas DESC""")


def promociones_por_mes(conn: psycopg.Connection) -> list[dict]:
    """Named events or promotions mentioned per month, split into reviews and news."""
    return db.consultar(conn, f"""
        SELECT r.mes, e.promo,
               count(*) FILTER (WHERE {ES_RESENA}) AS en_resenas,
               count(*) FILTER (WHERE r.canal = '{CANAL_NOTICIA}') AS en_noticias
        FROM registros r {JOIN_LLM}
        WHERE e.promo IS NOT NULL AND e.promo <> %(generica)s
        GROUP BY r.mes, e.promo ORDER BY r.mes, count(*) DESC, e.promo""", {"generica": PROMO_GENERICA})
