"""Sidebar model selector: listing Ollama chat models and passing the chosen one to the chatbot."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import httpx
import streamlit as st
from streamlit.testing.v1 import AppTest

from aicomprar import proveedores
from aicomprar.chatbot import Respuesta
from aicomprar.config import get_config

APP = str(Path(__file__).resolve().parent.parent / "aicomprar" / "ui.py")


class _Resp:
    def __init__(self, datos):
        self._datos = datos

    def raise_for_status(self):
        pass

    def json(self):
        return self._datos


def test_lista_modelos_de_chat_sin_embeddings(monkeypatch):
    datos = {"models": [{"name": "qwen2.5:7b"}, {"name": "bge-m3:latest"}, {"name": "llama3.1:8b"},
                        {"name": "nomic-embed-text:latest"}]}
    monkeypatch.setattr(proveedores.httpx, "get", lambda *a, **k: _Resp(datos))
    assert proveedores.modelos_ollama(get_config()) == ["llama3.1:8b", "qwen2.5:7b"]


def test_ollama_caido_devuelve_lista_vacia(monkeypatch):
    def caido(*a, **k):
        raise httpx.ConnectError("refused")
    monkeypatch.setattr(proveedores.httpx, "get", caido)
    assert proveedores.modelos_ollama(get_config()) == []


def test_modelo_elegido_llega_al_chatbot(monkeypatch):
    import aicomprar.chatbot as chatbot

    usados = []

    def falso(pregunta, cfg=None, **_):
        usados.append((cfg.llm_provider, cfg.llm_model))
        return Respuesta(pregunta=pregunta, texto="Respuesta de prueba.", periodo="julio de 2022", modelo=cfg.llm_model)

    monkeypatch.setattr(chatbot, "responder", falso)
    monkeypatch.setattr(proveedores, "modelos_ollama", lambda cfg=None: ["llama3.1:8b", cfg.llm_model])
    monkeypatch.setenv("DATABASE_URL", "postgresql://nadie:nada@localhost:1/nada")
    st.cache_data.clear()   # the model list is cached across AppTest runs in the same process
    at = AppTest.from_file(APP, default_timeout=60).run()
    selector = at.selectbox(key="modelo_chat")
    assert selector.value == get_config().llm_model          # the configured model is the default
    assert "llama3.1:8b · Ollama (local)" in selector.options
    selector.set_value("llama3.1:8b").run()
    at.chat_input[0].set_value("¿Qué opinó la gente en el mes 1?").run()
    assert not at.exception
    assert usados == [("ollama", "llama3.1:8b")]
    assert any("Modelo: llama3.1:8b" in c.value for c in at.caption)


def test_con_clave_de_anthropic_se_puede_elegir_claude(monkeypatch):
    """Local switch Ollama -> Claude: the chosen Claude model is answered by the Anthropic provider."""
    import aicomprar.chatbot as chatbot

    usados = []

    def falso(pregunta, cfg=None, **_):
        usados.append((cfg.llm_provider, cfg.llm_model))
        return Respuesta(pregunta=pregunta, texto="Respuesta de prueba.", periodo="julio de 2022", modelo=cfg.llm_model)

    monkeypatch.setattr(chatbot, "responder", falso)
    monkeypatch.setattr(proveedores, "modelos_chat",
                        lambda cfg=None: [cfg.llm_model, proveedores.MODELO_CLAUDE_CHAT])
    monkeypatch.setenv("DATABASE_URL", "postgresql://nadie:nada@localhost:1/nada")
    st.cache_data.clear()
    at = AppTest.from_file(APP, default_timeout=60).run()
    selector = at.selectbox(key="modelo_chat")
    assert f"{proveedores.MODELO_CLAUDE_CHAT} · Claude (nube)" in selector.options
    selector.set_value(proveedores.MODELO_CLAUDE_CHAT).run()
    at.chat_input[0].set_value("¿Qué opinó la gente en el mes 1?").run()
    assert not at.exception
    assert usados == [("anthropic", proveedores.MODELO_CLAUDE_CHAT)]


def test_modelos_chat_mezcla_proveedores(monkeypatch):
    monkeypatch.setattr(proveedores, "modelos_ollama", lambda cfg=None: ["qwen2.5:7b", "llama3.2:3b"])
    local = replace(get_config(), llm_provider="ollama", llm_model="qwen2.5:7b", anthropic_api_key="")
    assert proveedores.modelos_chat(local) == ["qwen2.5:7b", "llama3.2:3b"]           # no key: no Claude
    con_clave = replace(local, anthropic_api_key="x")
    assert proveedores.modelos_chat(con_clave) == ["qwen2.5:7b", "llama3.2:3b", proveedores.MODELO_CLAUDE_CHAT]
    nube = replace(con_clave, llm_provider="anthropic", llm_model="claude-sonnet-5-5")
    monkeypatch.setattr(proveedores, "modelos_ollama", lambda cfg=None: [])          # no Ollama in the cloud
    assert proveedores.modelos_chat(nube) == ["claude-sonnet-5-5"]
    assert proveedores.proveedor_de("claude-sonnet-5-5") == "anthropic"
    assert proveedores.proveedor_de("qwen2.5:7b") == "ollama"


def test_config_reemplazada_no_toca_la_original():
    cfg = get_config()
    otra = replace(cfg, llm_model="llama3.1:8b")
    assert cfg.llm_model != "llama3.1:8b" and otra.embeddings_model == cfg.embeddings_model
