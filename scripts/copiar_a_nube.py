"""Copy the local database (records, enrichment, embeddings) to the cloud Postgres (Supabase).

Usage:
    uv run python scripts/copiar_a_nube.py               # refuses if the cloud base already has records
    uv run python scripts/copiar_a_nube.py --reemplazar  # empties the three data tables in the cloud first

Source: DATABASE_URL (local, from .env). Destination: DATABASE_URL_NUBE, or DATABASE_URL in secretos_nube.toml.
The usage log (`consultas`) is never copied or deleted. Connection strings are never printed.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
import tomllib
from pathlib import Path

import psycopg

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from aicomprar import db  # noqa: E402
from aicomprar.config import get_config  # noqa: E402

TABLAS = ("registros", "enriquecimiento", "embeddings")   # parents first (foreign keys)
SECRETOS = RAIZ / "secretos_nube.toml"


def url_destino() -> str:
    if os.environ.get("DATABASE_URL_NUBE"):
        return os.environ["DATABASE_URL_NUBE"]
    if SECRETOS.exists():
        url = tomllib.loads(SECRETOS.read_text(encoding="utf-8")).get("DATABASE_URL", "")
        if url.startswith("postgresql://"):
            return url
    sys.exit("Falta el destino: defina DATABASE_URL_NUBE o DATABASE_URL en secretos_nube.toml.")


def columnas(conn: psycopg.Connection, tabla: str) -> list[str]:
    filas = conn.execute("SELECT column_name FROM information_schema.columns WHERE table_schema = 'public' "
                         "AND table_name = %s ORDER BY ordinal_position", (tabla,)).fetchall()
    return [f[0] for f in filas]


def conteos(conn: psycopg.Connection) -> dict[str, int]:
    return {t: conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in TABLAS}


def copiar_tabla(origen: psycopg.Connection, destino: psycopg.Connection, tabla: str) -> None:
    cols_origen, cols_destino = columnas(origen, tabla), columnas(destino, tabla)
    if cols_origen != cols_destino:
        sys.exit(f"La tabla {tabla} no tiene las mismas columnas en local y en la nube: {cols_origen} vs {cols_destino}")
    lista = ", ".join(cols_origen)
    inicio = time.perf_counter()
    with origen.cursor().copy(f"COPY {tabla} ({lista}) TO STDOUT") as salida, \
            destino.cursor().copy(f"COPY {tabla} ({lista}) FROM STDIN") as entrada:
        for bloque in salida:
            entrada.write(bloque)
    print(f"  {tabla}: copiada en {time.perf_counter() - inicio:.1f} s")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reemplazar", action="store_true", help="vacía las tablas de datos de la nube antes de copiar")
    args = ap.parse_args()

    with psycopg.connect(get_config().database_url, connect_timeout=5) as origen, \
            psycopg.connect(url_destino(), connect_timeout=15) as destino:
        locales = conteos(origen)
        print("Local:", locales)
        db.aplicar_esquema(destino)   # idempotent: extension, tables, indexes (and the usage log)
        destino.commit()
        previos = conteos(destino)
        if any(previos.values()):
            if not args.reemplazar:
                print("Nube ya tiene datos:", previos, "\nUse --reemplazar para vaciarlas y copiar de nuevo.")
                return 1
            destino.execute("TRUNCATE registros CASCADE")   # cascades to enriquecimiento and embeddings only
            print("Nube vaciada (registros, enriquecimiento, embeddings; consultas se conserva).")

        print("Copiando…")
        for tabla in TABLAS:
            copiar_tabla(origen, destino, tabla)
        nube = conteos(destino)
        if nube != locales:
            destino.rollback()
            print("Los conteos no coinciden, se deshizo la copia:", nube)
            return 1
        destino.commit()
        destino.execute("ANALYZE")
        print("Nube:", nube, "\nCopia completa y verificada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
