"""Overnight run (F18): enrich the pending reviews, then regenerate every result that depends on them.

Steps, each one resumable and idempotent (safe to interrupt and relaunch):
  1. LLM enrichment of pending reviews (all of them by default) and news;
  2. embeddings that are missing;
  3. sentiment comparison (pysentimiento and stars) -> docs/resultados/comparacion_sentimiento.md;
  4. evaluation of the 6 questions -> docs/resultados/evaluacion_6_preguntas.md;
  5. export -> entregables/base_procesada.csv;
  6. figures behind the findings -> docs/resultados/cifras_hallazgos.md.

Usage:
    uv run python scripts/completar_enriquecimiento.py              # full base (about 7 h on CPU)
    uv run python scripts/completar_enriquecimiento.py --por-mes 100  # only up to 100 reviews per month
    uv run python scripts/completar_enriquecimiento.py --limite 5     # quick check: 5 records

Progress goes to the console and to logs/completar_enriquecimiento_<date>.log.
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from datetime import datetime

from aicomprar import db
from aicomprar.busqueda import indexar
from aicomprar.config import RAIZ
from aicomprar.enriquecimiento import enriquecer
from aicomprar.errores import ErrorApp
from aicomprar.exportar import DESTINO, exportar

log = logging.getLogger("completar_enriquecimiento")


def configurar_logs() -> str:
    carpeta = RAIZ / "logs"
    carpeta.mkdir(exist_ok=True)
    archivo = carpeta / f"completar_enriquecimiento_{datetime.now():%Y%m%d_%H%M%S}.log"
    formato = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s", "%H:%M:%S")
    raiz = logging.getLogger()
    raiz.setLevel(logging.INFO)
    for manejador in (logging.StreamHandler(sys.stdout), logging.FileHandler(archivo, encoding="utf-8")):
        manejador.setFormatter(formato)
        raiz.addHandler(manejador)
    for ruidoso in ("httpx", "httpx2", "httpcore", "transformers", "urllib3", "huggingface_hub"):
        logging.getLogger(ruidoso).setLevel(logging.WARNING)
    return str(archivo.relative_to(RAIZ))


def paso(nombre: str, funcion, *args, **kwargs):
    log.info("== %s ==", nombre)
    inicio = time.monotonic()
    resultado = funcion(*args, **kwargs)
    log.info("%s: listo en %.0f s", nombre, time.monotonic() - inicio)
    return resultado


def comparar_sentimiento() -> str:
    try:
        from aicomprar.sentimiento import comparar
    except ImportError:
        return "omitida (instale el grupo de dependencias 'sentimiento')"
    with db.conectar() as conn:
        n_est, n_pys, res = comparar(conn)
    return (f"{n_pys} etiquetas nuevas de pysentimiento; exactitud LLM {100 * res['llm'].exactitud:.1f} %, "
            f"pysentimiento {100 * res['pysentimiento'].exactitud:.1f} % (n={res['llm'].n})")


def main() -> int:
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--por-mes", type=int, default=0, help="reseñas por mes a enriquecer (0 = todas)")
    ap.add_argument("--limite", type=int, help="máximo de registros a enriquecer en esta corrida")
    ap.add_argument("--sin-evaluacion", action="store_true", help="no correr la evaluación de las 6 preguntas")
    args = ap.parse_args()
    archivo_log = configurar_logs()
    log.info("Inicio. Log: %s", archivo_log)

    try:
        with db.conectar() as conn:
            r = paso("Enriquecimiento con el LLM", enriquecer, conn, por_mes=args.por_mes or None, limite=args.limite)
            log.info("Enriquecidos: %d · fallidos: %d · pendientes: %d", r.procesados, r.fallidos, r.pendientes)
            n = paso("Embeddings faltantes", indexar, conn)
            log.info("Embeddings nuevos: %d", n)
        log.info("Comparación de sentimiento: %s", paso("Comparación de sentimiento", comparar_sentimiento))
        codigo_eval = 0
        if not args.sin_evaluacion:
            from aicomprar.eval import main as evaluar
            codigo_eval = paso("Evaluación de las 6 preguntas", evaluar)
            log.info("Evaluación: %s", "6 de 6 pasan" if codigo_eval == 0 else f"código {codigo_eval} (ver informe)")
        with db.conectar() as conn:
            filas = paso("Export", exportar, conn)
        log.info("Export: %d registros en %s", filas, DESTINO.relative_to(RAIZ))
        from cifras_hallazgos import main as cifras  # sibling script in scripts/
        paso("Cifras de los hallazgos", cifras, [])
    except ErrorApp as e:
        log.error("%s", e)
        log.error("Puede relanzar el script: continúa donde quedó.")
        return 2
    except KeyboardInterrupt:
        log.warning("Interrumpido. Puede relanzar el script: continúa donde quedó.")
        return 130
    log.info("Fin. Pendientes por enriquecer: %d", r.pendientes)
    return codigo_eval


if __name__ == "__main__":
    sys.exit(main())
