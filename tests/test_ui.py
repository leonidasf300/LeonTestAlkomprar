"""Streamlit UI (F14–F16) rendered headless with AppTest: tabs, trends panel and clear error messages."""

from datetime import date
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from aicomprar import config
from aicomprar.chatbot import Cita, Respuesta

APP = str(Path(__file__).resolve().parents[1] / "aicomprar" / "ui.py")


@pytest.fixture(autouse=True)
def config_limpia():
    config.get_config.cache_clear()
    st.cache_data.clear()   # the trends query is cached between runs
    yield
    config.get_config.cache_clear()


@pytest.mark.db
def test_la_app_carga_con_chat_y_tendencias():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception and not at.error
    assert "Percepción de clientes" in at.title[0].value
    assert [t.label for t in at.tabs] == ["💬 Chat", "📈 Tendencias"]
    assert len([b for b in at.button if b.key and b.key.startswith("ejemplo_")]) == 6
    assert "Sentimiento por mes" in [s.value for s in at.subheader]
    assert {m.label for m in at.metric} >= {"Reseñas cargadas", "Reseñas analizadas con IA"}


def test_base_caida_muestra_mensaje_claro_sin_traza(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://nadie:nada@localhost:1/nada")
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert any("No se pudo conectar a la base de datos" in e.value for e in at.error)


def test_pregunta_muestra_respuesta_y_citas(monkeypatch):
    """The chat renders the answer, the period and expandable citations (responder is faked)."""
    import aicomprar.chatbot as chatbot

    def falso(pregunta, **_):
        return Respuesta(pregunta=pregunta, texto="El 70 % de las reseñas fue positivo [1][2].", periodo="julio de 2022",
                         citas=[Cita(1, "amazon2023:1", date(2022, 7, 3), "amazon2023", "reseña de cliente",
                                     "Great sound", producto="Auriculares X", rating=5, sentimiento="positivo"),
                                Cita(2, "web_noticias:2", date(2022, 7, 12), "web_noticias", "noticia del sector",
                                     "Prime Day 2022", url="https://example.com", medio="El Tiempo")])

    monkeypatch.setattr(chatbot, "responder", falso)
    monkeypatch.setenv("DATABASE_URL", "postgresql://nadie:nada@localhost:1/nada")   # trends tab may fail; chat must not
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("¿Qué opinó la gente en el mes 1?").run()
    assert not at.exception
    assert any("70 %" in m.value for m in at.markdown)
    assert any(e.label.startswith("📎 Fuentes citadas (2)") for e in at.expander)
    assert any("Periodo analizado: julio de 2022" in c.value for c in at.caption)


@pytest.mark.db
def test_ollama_caido_muestra_mensaje_claro_sin_traza(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "http://localhost:1")   # same failure as a stopped Ollama: connection refused
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("¿Cuáles fueron las principales quejas del mes 5?").run()
    assert not at.exception
    assert any("No se pudo conectar con Ollama" in e.value for e in at.error)
    assert not any("Traceback" in m.value for m in at.markdown)
