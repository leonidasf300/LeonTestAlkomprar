"""Usage log: every chat question is stored, and a logging failure never breaks the chat."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from aicomprar import db
from aicomprar.chatbot import Respuesta

APP = str(Path(__file__).resolve().parent.parent / "aicomprar" / "ui.py")


@pytest.mark.db
@pytest.mark.registro
def test_registrar_consulta_guarda_la_fila(conn):
    assert db.registrar_consulta(conn, sesion="abc123", pregunta="¿Quejas del mes 5?", modelo="qwen2.5:7b",
                                 intencion="quejas", citas=4, suficiente=True, duracion_s=43.2)
    fila = conn.execute("SELECT sesion, pregunta, modelo, citas, error FROM consultas").fetchone()
    assert fila == {"sesion": "abc123", "pregunta": "¿Quejas del mes 5?", "modelo": "qwen2.5:7b", "citas": 4,
                    "error": None}


@pytest.mark.registro
def test_registro_sin_base_no_falla(monkeypatch):
    from dataclasses import replace

    from aicomprar.config import get_config
    caida = replace(get_config(), database_url="postgresql://nadie:nada@localhost:1/nada")
    monkeypatch.setattr(db, "get_config", lambda: caida)   # leaves the shared cached config untouched
    assert db.registrar_consulta(sesion="x", pregunta="hola") is False


def test_la_interfaz_registra_cada_pregunta(monkeypatch):
    import aicomprar.chatbot as chatbot

    registradas = []
    monkeypatch.setattr(chatbot, "responder", lambda pregunta, cfg=None, **_: Respuesta(
        pregunta=pregunta, texto="Respuesta.", periodo="julio de 2022", modelo="qwen2.5:7b"))
    monkeypatch.setattr(db, "registrar_consulta", lambda **d: registradas.append(d) or True)
    monkeypatch.setenv("DATABASE_URL", "postgresql://nadie:nada@localhost:1/nada")
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("¿Qué opinó la gente en el mes 1?").run()
    assert not at.exception
    assert len(registradas) == 1
    r = registradas[0]
    assert r["pregunta"] == "¿Qué opinó la gente en el mes 1?" and r["modelo"] == "qwen2.5:7b"
    assert r["error"] is None and len(r["sesion"]) == 12
