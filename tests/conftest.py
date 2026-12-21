"""Shared fixtures: an isolated Postgres schema per test and fake providers (no Ollama needed)."""

import json
import zlib
from datetime import datetime, timezone
from uuid import uuid4

import psycopg
import pytest
from psycopg.rows import dict_row

from aicomprar import avisos, db
from aicomprar.config import get_config
from aicomprar.registro import CANAL_NOTICIA, CANAL_RESENA, Registro


@pytest.fixture(autouse=True)
def _sin_registro_de_uso(request, monkeypatch):
    """Tests never write to the real usage log; tests marked `registro` exercise the real function."""
    if "registro" not in request.keywords:
        monkeypatch.setattr(db, "registrar_consulta", lambda *a, **k: True)


@pytest.fixture(autouse=True)
def _sin_avisos_reales(monkeypatch):
    """Tests never send real ntfy notices, even when NTFY_TOPIC is set on the machine."""
    monkeypatch.setattr(avisos, "_enviar", lambda url, cuerpo: None)


@pytest.fixture
def conn():
    """Connection whose search_path points to a throwaway schema with the real tables."""
    try:
        c = psycopg.connect(get_config().database_url, row_factory=dict_row, connect_timeout=3)
    except psycopg.OperationalError:
        pytest.skip("Postgres not available: docker compose up -d db")
    esquema = f"test_{uuid4().hex[:10]}"
    c.execute(f"CREATE SCHEMA {esquema}")
    c.execute(f"SET search_path TO {esquema}, public")
    db.aplicar_esquema(c)
    c.commit()
    try:
        yield c
    finally:
        c.rollback()
        c.execute(f"DROP SCHEMA {esquema} CASCADE")
        c.commit()
        c.close()


def registro(n: int, *, mes: int = 1, canal: str = CANAL_RESENA, categoria: str = "Audio", rating: int | None = 5,
             interacciones: int = 0, texto: str = "Great sound quality", producto: str = "P1") -> Registro:
    """A valid Registro dated on day 10 of window month `mes`."""
    cfg = get_config()
    es_noticia = canal == CANAL_NOTICIA
    fuente = "web_noticias" if es_noticia else "amazon2023"
    return Registro(
        id=f"{fuente}:{n:04d}", fuente=fuente, fecha=cfg.inicio_mes(mes).replace(day=10), canal=canal,
        url=f"https://example.com/{n}", autor_hash=f"{n:016d}", titulo=f"Title {n}", texto=texto,
        idioma="es" if es_noticia else "en", rating=None if es_noticia else rating,
        interacciones=None if es_noticia else interacciones, producto_id=None if es_noticia else producto,
        producto_titulo=None if es_noticia else f"Product {producto}", marca="Diario Ejemplo" if es_noticia else "Brand",
        categoria_origen="fixture", categoria="Otros" if es_noticia else categoria)


def enriquecer_a_mano(conn, registro_id: str, sentimiento: str, temas: list[str] | None = None,
                      promo: str | None = None, error: str | None = None) -> None:
    conn.execute("INSERT INTO enriquecimiento (registro_id, metodo, sentimiento, temas, promo, resumen, error) "
                 "VALUES (%s, 'llm', %s, %s, %s, 'resumen', %s)", (registro_id, sentimiento, temas or [], promo, error))


class LLMFalso:
    """Returns canned outputs: `json_salida` when a schema is requested, `texto` otherwise."""

    def __init__(self, json_salida: dict | str | None = None, texto: str = ""):
        self.json_salida, self.texto, self.llamadas = json_salida, texto, []

    def generar(self, sistema, usuario, *, esquema=None, max_tokens=512, temperatura=0.0) -> str:
        self.llamadas.append({"usuario": usuario, "con_esquema": esquema is not None})
        if esquema is None:
            return self.texto
        return self.json_salida if isinstance(self.json_salida, str) else json.dumps(self.json_salida)


class EmbeddingsFalsos:
    """Hashed bag of words in 1024 dimensions: cosine similarity reflects shared words."""

    def embeber(self, textos: list[str]) -> list[list[float]]:
        vectores = []
        for texto in textos:
            v = [0.0] * 1024
            for palabra in texto.lower().split():
                v[zlib.crc32(palabra.strip(".,¿?").encode()) % 1024] += 1.0
            vectores.append(v if any(v) else [1.0] + [0.0] * 1023)
        return vectores
