"""ntfy notices: off without a topic, the right message with one, and a failure never reaches the chat."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import httpx
import streamlit as st
from streamlit.testing.v1 import AppTest

from aicomprar import avisos
from aicomprar.chatbot import Respuesta
from aicomprar.config import get_config

APP = str(Path(__file__).resolve().parent.parent / "aicomprar" / "ui.py")


def test_sin_tema_no_avisa(monkeypatch):
    enviados = []
    monkeypatch.setattr(avisos, "_enviar", lambda url, cuerpo: enviados.append(cuerpo))
    assert avisos.avisar_pregunta(replace(get_config(), ntfy_topic=""), "hola", "qwen2.5:7b", 3.0) is False
    assert enviados == []


def test_con_tema_envia_pregunta_modelo_y_tiempo(monkeypatch):
    enviados = []
    monkeypatch.setattr(avisos, "_enviar", lambda url, cuerpo: enviados.append((url, cuerpo)))
    cfg = replace(get_config(), ntfy_topic="tema-prueba", ntfy_url="https://ntfy.example")
    assert avisos.avisar_pregunta(cfg, "¿Quejas del mes 5?", "claude-sonnet-5-5", 13.4, en_segundo_plano=False)
    url, cuerpo = enviados[0]
    assert url == "https://ntfy.example" and cuerpo["topic"] == "tema-prueba"
    assert cuerpo["message"].startswith("¿Quejas del mes 5?") and "claude-sonnet-5-5 · 13 s" in cuerpo["message"]
    assert cuerpo["tags"] == ["speech_balloon"] and "error" not in cuerpo["title"]


def test_un_fallo_de_red_no_se_propaga(monkeypatch):
    def caido(*a, **k):
        raise httpx.ConnectError("sin red")
    monkeypatch.setattr(avisos.httpx, "post", caido)
    avisos._enviar("https://ntfy.example", {"topic": "x"})   # must not raise


def test_la_app_avisa_cada_pregunta(monkeypatch):
    import aicomprar.chatbot as chatbot

    avisos_enviados = []
    monkeypatch.setenv("NTFY_TOPIC", "tema-prueba")
    monkeypatch.setenv("DATABASE_URL", "postgresql://nadie:nada@localhost:1/nada")
    monkeypatch.setattr(avisos, "_enviar", lambda url, cuerpo: avisos_enviados.append(cuerpo))
    monkeypatch.setattr(chatbot, "responder", lambda pregunta, cfg=None, **_: Respuesta(
        pregunta=pregunta, texto="Respuesta de prueba.", periodo="julio de 2022", modelo=cfg.llm_model))
    get_config.cache_clear()
    st.cache_data.clear()
    try:
        at = AppTest.from_file(APP, default_timeout=60).run()
        at.chat_input[0].set_value("¿Qué opinó la gente en el mes 1?").run()
        assert not at.exception
    finally:
        get_config.cache_clear()
    for _ in range(50):          # the notice goes out in a background thread
        if avisos_enviados:
            break
        __import__("time").sleep(0.05)
    assert avisos_enviados and avisos_enviados[0]["message"].startswith("¿Qué opinó la gente en el mes 1?")
