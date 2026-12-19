"""Embeddings in pgvector: indexing of pending records and similarity search with filters."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import psycopg

from . import db
from .enriquecimiento import METODO_LLM
from .proveedores import Embeddings, crear_embeddings

log = logging.getLogger(__name__)

# Failed enrichment rows are left out of the join, so they behave like records not enriched yet.
JOIN_ENRIQUECIMIENTO = (f"LEFT JOIN enriquecimiento e ON e.registro_id = r.id AND e.metodo = '{METODO_LLM}' "
                        "AND e.error IS NULL")
MAX_TEXTO = 2000
TAMANO_LOTE = 16


@dataclass
class FiltrosBusqueda:
    """Filters shared by the search and the statistics. Empty values mean 'no filter'."""
    meses: list[int] | None = None
    temporada: int | None = None
    sentimiento: str | None = None      # from the LLM enrichment: only enriched records qualify
    categoria: str | None = None
    fuente: str | None = None
    canal: str | None = None
    producto_id: str | None = None
    temas: list[str] | None = None      # any of these topics (LLM enrichment)
    con_promo: bool = False             # only records whose enrichment mentions a promotion or event


def texto_para_embedding(reg: dict) -> str:
    partes = [reg.get("producto_titulo") or "", reg["titulo"]]
    if not reg["texto"].startswith(reg["titulo"][:40] or "\0"):
        partes.append(reg["texto"])
    return ". ".join(p.strip() for p in partes if p and p.strip())[:MAX_TEXTO]


def indexar(conn: psycopg.Connection, *, limite: int | None = None, solo_enriquecidos: bool = False,
            embeddings: Embeddings | None = None) -> int:
    """Embed every record that has no vector yet (enriched ones first). Idempotent and resumable."""
    embeddings = embeddings or crear_embeddings()
    pendientes = db.consultar(conn, f"""
        SELECT r.id, r.titulo, r.texto, r.producto_titulo
        FROM registros r
        LEFT JOIN embeddings v ON v.registro_id = r.id
        LEFT JOIN enriquecimiento e ON e.registro_id = r.id AND e.metodo = '{METODO_LLM}'
        WHERE v.registro_id IS NULL AND (NOT %(solo)s OR e.registro_id IS NOT NULL)
        ORDER BY (e.registro_id IS NULL), md5(r.id)
        LIMIT %(limite)s""", {"solo": solo_enriquecidos, "limite": limite})
    log.info("Embeddings: %d records pending", len(pendientes))
    hechos = 0
    for i in range(0, len(pendientes), TAMANO_LOTE):
        lote = pendientes[i:i + TAMANO_LOTE]
        vectores = embeddings.embeber([texto_para_embedding(r) for r in lote])
        with conn.cursor() as cur:
            cur.executemany("INSERT INTO embeddings (registro_id, vector) VALUES (%s, %s::vector) "
                            "ON CONFLICT (registro_id) DO UPDATE SET vector = EXCLUDED.vector",
                            [(r["id"], db.vector_sql(v)) for r, v in zip(lote, vectores)])
        conn.commit()
        hechos += len(lote)
        if (i // TAMANO_LOTE) % 10 == 9 or hechos == len(pendientes):
            log.info("Embedded %d/%d", hechos, len(pendientes))
    return hechos


def condiciones_sql(f: FiltrosBusqueda, params: dict) -> str:
    """WHERE fragment over `registros r` and `e` (JOIN_ENRIQUECIMIENTO). Fills `params`."""
    conds = ["TRUE"]
    if f.meses:
        conds.append("r.mes = ANY(%(meses)s)")
        params["meses"] = f.meses
    if f.temporada:
        conds.append("r.temporada = %(temporada)s")
        params["temporada"] = f.temporada
    if f.categoria:
        conds.append("r.categoria = %(categoria)s")
        params["categoria"] = f.categoria
    if f.fuente:
        conds.append("r.fuente = %(fuente)s")
        params["fuente"] = f.fuente
    if f.producto_id:
        conds.append("r.producto_id = %(producto_id)s")
        params["producto_id"] = f.producto_id
    if f.canal:
        conds.append("r.canal = %(canal)s")
        params["canal"] = f.canal
    if f.sentimiento:
        conds.append("e.sentimiento = %(sentimiento)s")
        params["sentimiento"] = f.sentimiento
    if f.temas:
        conds.append("e.temas && %(temas)s::text[]")
        params["temas"] = f.temas
    if f.con_promo:
        conds.append("e.promo IS NOT NULL")
    return " AND ".join(conds)


def buscar(conn: psycopg.Connection, consulta: str, filtros: FiltrosBusqueda | None = None, k: int = 6,
           embeddings: Embeddings | None = None, vector: list[float] | None = None) -> list[dict]:
    """The k records most similar to `consulta` (cosine) that satisfy the filters.

    Pass `vector` to reuse the embedding of the query across several searches.
    """
    if vector is None:
        vector = (embeddings or crear_embeddings()).embeber([consulta])[0]
    params: dict = {"q": db.vector_sql(vector), "k": k}
    donde = condiciones_sql(filtros or FiltrosBusqueda(), params)
    with conn.transaction():
        # Keep scanning the HNSW graph until k rows pass the filters (pgvector >= 0.8).
        conn.execute("SET LOCAL hnsw.iterative_scan = 'relaxed_order'")
        return db.consultar(conn, f"""
            SELECT r.id, r.fuente, r.canal, r.fecha, r.mes, r.url, r.titulo, r.texto, r.rating, r.interacciones,
                   r.producto_titulo, r.marca, r.categoria, e.sentimiento, e.temas, e.promo,
                   1 - (v.vector <=> %(q)s::vector) AS similitud
            FROM embeddings v
            JOIN registros r ON r.id = v.registro_id
            {JOIN_ENRIQUECIMIENTO}
            WHERE {donde}
            ORDER BY v.vector <=> %(q)s::vector
            LIMIT %(k)s""", params)
