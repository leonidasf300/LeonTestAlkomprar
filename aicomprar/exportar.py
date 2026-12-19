"""Export of the processed and enriched base (F21): one row per record with date, source, content and labels."""

from __future__ import annotations

import csv
from pathlib import Path

import psycopg

from .config import RAIZ

DESTINO = RAIZ / "entregables" / "base_procesada.csv"

SQL_EXPORT = """
SELECT r.id, r.fuente, r.canal, r.fecha::date AS fecha, r.mes, r.temporada, r.url,
       r.titulo, r.texto, r.idioma, r.rating, r.interacciones, r.compra_verificada,
       r.producto_id, r.producto_titulo, r.marca, r.precio, r.categoria,
       l.sentimiento AS sentimiento_llm, array_to_string(l.temas, '; ') AS temas_llm, l.promo AS promo_llm,
       l.resumen AS resumen_llm, l.error AS error_llm,
       p.sentimiento AS sentimiento_pysentimiento, e.sentimiento AS sentimiento_estrellas
FROM registros r
LEFT JOIN enriquecimiento l ON l.registro_id = r.id AND l.metodo = 'llm'
LEFT JOIN enriquecimiento p ON p.registro_id = r.id AND p.metodo = 'pysentimiento'
LEFT JOIN enriquecimiento e ON e.registro_id = r.id AND e.metodo = 'estrellas'
ORDER BY r.fecha, r.id
"""


def exportar(conn: psycopg.Connection, destino: Path = DESTINO) -> int:
    """Write the CSV (UTF-8 with BOM so Excel opens accents correctly). Returns the number of rows."""
    with conn.cursor() as cur:
        cur.execute(SQL_EXPORT)
        columnas = [d.name for d in cur.description]
        filas = cur.fetchall()
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", encoding="utf-8-sig", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=columnas)
        escritor.writeheader()
        for fila in filas:
            escritor.writerow(fila if isinstance(fila, dict) else dict(zip(columnas, fila)))
    return len(filas)
