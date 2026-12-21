"""Voice mode: text prepared for speech, and the UI keeps working with voice on (browser audio is tested by hand)."""

from datetime import date
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from aicomprar import config
from aicomprar.chatbot import Cita, Respuesta
from aicomprar.voz import texto_para_voz

APP = str(Path(__file__).resolve().parents[1] / "aicomprar" / "ui.py")


def test_texto_para_voz_quita_markdown_citas_y_enlaces():
    texto = ("**Percepción general:** el 70 % fue positivo [1][2, 3].\n\n"
             "- Queja principal: *funcionamiento* [4].\n- Ver [la fuente](https://example.com)!")
    assert texto_para_voz(texto) == [
        "Percepción general: el 70 % fue positivo.",
        "Queja principal: funcionamiento.",
        "Ver la fuente!",
    ]


def test_texto_para_voz_vacio():
    assert texto_para_voz("  **  ") == []


@pytest.fixture
def config_limpia():
    config.get_config.cache_clear()
    st.cache_data.clear()
    yield
    config.get_config.cache_clear()


def test_modo_voz_activo_no_rompe_el_chat(monkeypatch, config_limpia):
    import aicomprar.chatbot as chatbot

    def falso(pregunta, **_):
        return Respuesta(pregunta=pregunta, texto="**El 70 %** de las reseñas fue positivo [1].", periodo="julio de 2022",
                         citas=[Cita(1, "amazon2023:1", date(2022, 7, 3), "amazon2023", "reseña de cliente",
                                     "Great sound", producto="Auriculares X", rating=5, sentimiento="positivo")])

    monkeypatch.setattr(chatbot, "responder", falso)
    monkeypatch.setenv("DATABASE_URL", "postgresql://nadie:nada@localhost:1/nada")   # trends may fail; chat must not
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.toggle(key="modo_voz").set_value(True).run()
    at.chat_input[0].set_value("¿Qué opinó la gente en el mes 1?").run()
    assert not at.exception
    assert any("70 %" in m.value for m in at.markdown)
    at.run()   # rerun: the answer is now rendered from history with its listen button
    assert not at.exception
