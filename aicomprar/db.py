"""PostgreSQL access: connection, schema and idempotent load. DATABASE_URL is the only setting."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterable, Iterator

import logging

import psycopg
from psycopg.rows import dict_row

from .config import RAIZ, get_config
from .errores import BaseDatosError
from .registro import Registro

log = logging.getLogger(__name__)
ESQUEMA_SQL = RAIZ / "sql" / "schema.sql"
COLUMNAS = list(Registro.model_fields)


@contextmanager
def conectar() -> Iterator[psycopg.Connection]:
    """Connection with dict rows; commits on success. Connection problems become a clear message."""
    try:
        conn = psycopg.connect(get_config().database_url, row_factory=dict_row, connect_timeout=5)
    except psycopg.OperationalError as e:
        raise BaseDatosError(
            "No se pudo conectar a la base de datos. Verifique que el servicio esté arriba "
            f"(docker compose up -d db) y la variable DATABASE_URL. Detalle: {str(e).strip()}") from e
    try:
        with conn:
            yield conn
    except psycopg.errors.UndefinedTable as e:
        raise BaseDatosError("La base de datos no tiene el esquema. Ejecute: python -m aicomprar init-db") from e
    finally:
        conn.close()


def consultar(conn: psycopg.Connection, sql: str, params: Any = None) -> list[dict]:
    return conn.execute(sql, params).fetchall()


def aplicar_esquema(conn: psycopg.Connection) -> None:
    conn.execute(ESQUEMA_SQL.read_text(encoding="utf-8"))


def guardar_registros(conn: psycopg.Connection, registros: Iterable[Registro]) -> int:
    """Upsert by id, so loading the same records twice leaves the same rows."""
    columnas = ", ".join(COLUMNAS)
    marcadores = ", ".join(f"%({c})s" for c in COLUMNAS)
    actualiza = ", ".join(f"{c} = EXCLUDED.{c}" for c in COLUMNAS if c != "id")
    sql = f"INSERT INTO registros ({columnas}) VALUES ({marcadores}) ON CONFLICT (id) DO UPDATE SET {actualiza}"
    filas = [r.model_dump() for r in registros]
    if filas:
        with conn.cursor() as cur:
            cur.executemany(sql, filas)
    return len(filas)


def vector_sql(vector: list[float]) -> str:
    """pgvector text literal for a Python list."""
    return "[" + ",".join(f"{x:.6f}" for x in vector) + "]"


SQL_CONSULTA = """INSERT INTO consultas (sesion, pregunta, modelo, intencion, periodo, citas, suficiente, duracion_s, error)
    VALUES (%(sesion)s, %(pregunta)s, %(modelo)s, %(intencion)s, %(periodo)s, %(citas)s, %(suficiente)s,
            %(duracion_s)s, %(error)s)"""
CAMPOS_CONSULTA = ("sesion", "pregunta", "modelo", "intencion", "periodo", "citas", "suficiente", "duracion_s", "error")


def _insertar_consulta(conn: psycopg.Connection, fila: dict) -> None:
    try:
        conn.execute(SQL_CONSULTA, fila)
    except psycopg.errors.UndefinedTable:   # base created before this table existed
        conn.rollback()
        aplicar_esquema(conn)
        conn.execute(SQL_CONSULTA, fila)


def registrar_consulta(conn: psycopg.Connection | None = None, **datos: Any) -> bool:
    """Log one chat question in `consultas`. Never raises: a logging failure must not break the chat."""
    fila = {c: datos.get(c) for c in CAMPOS_CONSULTA}
    try:
        if conn is not None:
            _insertar_consulta(conn, fila)
        else:
            with psycopg.connect(get_config().database_url, connect_timeout=5) as nueva:
                _insertar_consulta(nueva, fila)
        return True
    except Exception:  # noqa: BLE001 - usage logging is best effort
        log.warning("Could not log the chat question", exc_info=True)
        return False
