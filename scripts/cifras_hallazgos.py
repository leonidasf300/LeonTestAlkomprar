"""Reproducible figures behind docs/resultados/hallazgos.md (F23).

Runs every query the findings document quotes and writes them as Spanish Markdown tables to
docs/resultados/cifras_hallazgos.md. Re-run after any enrichment to refresh the numbers:

    uv run python scripts/cifras_hallazgos.py
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from aicomprar import db, tendencias  # noqa: E402
from aicomprar.config import get_config  # noqa: E402
from aicomprar.errores import ErrorApp  # noqa: E402
from aicomprar.registro import CANAL_NOTICIA, CANAL_RESENA  # noqa: E402

ES_RESENA = f"r.canal = '{CANAL_RESENA}'"
JOIN_LLM = tendencias.JOIN_LLM


def estrellas_por_mes(conn) -> list[dict]:
    """Every loaded review: average stars, share of 1-2 stars and helpful votes per month."""
    return db.consultar(conn, f"""
        SELECT r.mes, count(*) AS resenas, round(avg(r.rating), 2)::float AS estrellas_prom,
               round(100.0 * count(*) FILTER (WHERE r.rating <= 2) / count(*), 1)::float AS pct_1_2,
               coalesce(sum(r.interacciones), 0) AS votos_utiles
        FROM registros r WHERE {ES_RESENA} GROUP BY r.mes ORDER BY r.mes""")


def temas_por_temporada(conn, sentimiento: str, top: int = 6) -> list[dict]:
    """Most frequent topics of enriched reviews with the given sentiment, per season.

    pct_resenas is the share of those reviews (not of topic mentions) that mention the topic.
    """
    return db.consultar(conn, f"""
        WITH base AS (
            SELECT r.temporada, e.temas FROM registros r {JOIN_LLM}
            WHERE {ES_RESENA} AND e.sentimiento = %(s)s
        ), total AS (SELECT temporada, count(*) AS resenas FROM base GROUP BY temporada),
        t AS (
            SELECT b.temporada, tema, count(*) AS n,
                   row_number() OVER (PARTITION BY b.temporada ORDER BY count(*) DESC, tema) AS pos
            FROM base b CROSS JOIN LATERAL unnest(b.temas) AS tema GROUP BY b.temporada, tema)
        SELECT t.temporada, t.tema, t.n, tot.resenas,
               round(100.0 * t.n / tot.resenas, 1)::float AS pct_resenas
        FROM t JOIN total tot USING (temporada) WHERE pos <= %(top)s ORDER BY t.temporada, pos""",
        {"s": sentimiento, "top": top})


def sentimiento_por_temporada(conn) -> list[dict]:
    return db.consultar(conn, f"""
        SELECT r.temporada, e.sentimiento, count(*) AS n,
               round(100.0 * count(*) / sum(count(*)) OVER (PARTITION BY r.temporada), 1)::float AS pct
        FROM registros r {JOIN_LLM}
        WHERE {ES_RESENA} AND e.sentimiento IS NOT NULL
        GROUP BY r.temporada, e.sentimiento ORDER BY r.temporada, e.sentimiento""")


def comparacion_metodos(conn) -> list[dict]:
    """Agreement of the LLM and pysentimiento with the star label, on reviews that have all three."""
    return db.consultar(conn, """
        SELECT m.metodo, count(*) AS n,
               round(100.0 * count(*) FILTER (WHERE m.sentimiento = s.sentimiento) / count(*), 1)::float
                   AS pct_acuerdo_estrellas
        FROM enriquecimiento m
        JOIN enriquecimiento s ON s.registro_id = m.registro_id AND s.metodo = 'estrellas'
        WHERE m.metodo IN ('llm', 'pysentimiento') AND m.error IS NULL AND m.sentimiento IS NOT NULL
          AND EXISTS (SELECT 1 FROM enriquecimiento x WHERE x.registro_id = m.registro_id
                      AND x.metodo = CASE m.metodo WHEN 'llm' THEN 'pysentimiento' ELSE 'llm' END
                      AND x.error IS NULL)
        GROUP BY m.metodo ORDER BY m.metodo""")


def desacuerdos_llm_estrellas(conn) -> list[dict]:
    """Cross table of LLM sentiment versus the star label (where they disagree it is worth reading)."""
    return db.consultar(conn, """
        SELECT s.sentimiento AS segun_estrellas, l.sentimiento AS segun_llm, count(*) AS n
        FROM enriquecimiento l
        JOIN enriquecimiento s ON s.registro_id = l.registro_id AND s.metodo = 'estrellas'
        WHERE l.metodo = 'llm' AND l.error IS NULL AND l.sentimiento IS NOT NULL
        GROUP BY 1, 2 ORDER BY 1, 2""")


def noticias_por_mes(conn) -> list[dict]:
    return db.consultar(conn, f"""
        SELECT r.mes, count(*) AS noticias,
               count(*) FILTER (WHERE e.promo IS NOT NULL) AS con_promocion
        FROM registros r {JOIN_LLM}
        WHERE r.canal = '{CANAL_NOTICIA}' GROUP BY r.mes ORDER BY r.mes""")


def resenas_con_promocion(conn) -> list[dict]:
    """Enriched reviews that mention a promotion or event, with their helpful votes."""
    return db.consultar(conn, f"""
        SELECT r.mes, count(*) AS resenas, coalesce(sum(r.interacciones), 0) AS votos_utiles
        FROM registros r {JOIN_LLM}
        WHERE {ES_RESENA} AND e.promo IS NOT NULL GROUP BY r.mes ORDER BY r.mes""")


def tabla(filas: list[dict], columnas: list[str] | None = None) -> str:
    if not filas:
        return "_Sin datos._\n"
    columnas = columnas or list(filas[0])
    lineas = ["| " + " | ".join(columnas) + " |", "|" + "---|" * len(columnas)]
    lineas += ["| " + " | ".join(str(f[c]) for c in columnas) + " |" for f in filas]
    return "\n".join(lineas) + "\n"


def generar(conn) -> str:
    cfg = get_config()
    resumen = tendencias.resumen_base(conn)
    categorias = tendencias.categorias_por_temporada(conn)
    for c in categorias:
        c["votos_por_resena"] = round(c["interacciones"] / c["resenas"], 2)
        c["en_ranking"] = "sí" if c["enriquecidas"] >= cfg.min_resenas_ranking else "no"
    secciones = [
        ("Base analizada", tabla([resumen])),
        ("1. Volumen, estrellas y votos útiles por mes (todas las reseñas cargadas)", tabla(estrellas_por_mes(conn))),
        ("2. Sentimiento por temporada (reseñas analizadas con el LLM)", tabla(sentimiento_por_temporada(conn))),
        ("3. Sentimiento por mes (reseñas analizadas con el LLM)", tabla(tendencias.sentimiento_por_mes(conn))),
        ("4. Temas de las reseñas negativas por temporada", tabla(temas_por_temporada(conn, "negativo"))),
        ("5. Temas de las reseñas positivas por temporada", tabla(temas_por_temporada(conn, "positivo"))),
        ("6. Principales temas de queja por mes", tabla(tendencias.quejas_por_mes(conn))),
        (f"7. Categorías por temporada (entran al ranking con al menos {cfg.min_resenas_ranking} reseñas analizadas)",
         tabla(categorias)),
        ("8. Noticias por mes y cuántas mencionan una promoción o evento", tabla(noticias_por_mes(conn))),
        ("9. Promociones o eventos con nombre, por mes", tabla(tendencias.promociones_por_mes(conn))),
        ("10. Reseñas que mencionan una promoción o evento", tabla(resenas_con_promocion(conn))),
        ("11. Acuerdo de cada método con las estrellas (mismas reseñas)", tabla(comparacion_metodos(conn))),
        ("12. Sentimiento del LLM frente a las estrellas", tabla(desacuerdos_llm_estrellas(conn))),
    ]
    cuerpo = "\n".join(f"## {titulo}\n\n{contenido}" for titulo, contenido in secciones)
    return (f"# Cifras de los hallazgos\n\n"
            f"Generado el {datetime.now():%Y-%m-%d %H:%M} con `uv run python scripts/cifras_hallazgos.py`. "
            f"Cada tabla es una consulta del script; los meses 1 a 6 son julio a diciembre de 2022 "
            f"y las temporadas 1 y 2 son julio–septiembre y octubre–diciembre.\n\n{cuerpo}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--salida", type=Path, default=RAIZ / "docs" / "resultados" / "cifras_hallazgos.md")
    args = p.parse_args(argv)
    try:
        with db.conectar() as conn:
            texto = generar(conn)
    except ErrorApp as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(texto, encoding="utf-8")
    print(f"Cifras escritas en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
