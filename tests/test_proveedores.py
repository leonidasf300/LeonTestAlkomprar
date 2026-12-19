"""Swappable providers (F17): Anthropic and Hugging Face selected by configuration, with no real calls."""

from dataclasses import replace
from types import SimpleNamespace

import httpx
import pytest

from aicomprar import proveedores as prov
from aicomprar.config import get_config
from aicomprar.errores import ProveedorError


class ClienteAnthropicFalso:
    """Records the request and answers like the SDK's beta messages endpoint."""

    def __init__(self, texto='{"sentimiento": "positivo"}', stop_reason="end_turn"):
        self.pedidos = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._crear))
        self._resp = SimpleNamespace(stop_reason=stop_reason, content=[
            SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=texto)])

    def _crear(self, **kwargs):
        self.pedidos.append(kwargs)
        return self._resp


def cfg_anthropic(**cambios):
    return replace(get_config(), llm_provider="anthropic", anthropic_api_key="sk-test", **cambios)


def test_llm_provider_anthropic_se_elige_por_configuracion():
    llm = prov.crear_llm(cfg_anthropic())
    assert isinstance(llm, prov.AnthropicLLM)
    assert llm.modelo == "claude-opus-5-5"           # LLM_MODEL=qwen2.5:7b is not a Claude model
    assert prov.AnthropicLLM(cfg_anthropic(llm_model="claude-sonnet-5-5"), ClienteAnthropicFalso()).modelo \
        == "claude-sonnet-5-5"


def test_anthropic_pide_json_con_esquema_cerrado_y_devuelve_solo_texto():
    cliente = ClienteAnthropicFalso()
    llm = prov.AnthropicLLM(cfg_anthropic(), cliente)
    esquema = {"type": "object", "properties": {"sentimiento": {"type": "string"},
                                                "extra": {"type": "object", "properties": {}}}}
    assert llm.generar("instrucciones", "texto", esquema=esquema, max_tokens=200) == '{"sentimiento": "positivo"}'
    pedido = cliente.pedidos[0]
    formato = pedido["output_config"]["format"]
    assert formato["type"] == "json_schema" and formato["schema"]["additionalProperties"] is False
    assert formato["schema"]["properties"]["extra"]["additionalProperties"] is False
    assert pedido["system"] == "instrucciones" and pedido["max_tokens"] > 200
    assert "temperature" not in pedido and pedido["fallbacks"] == "default"


def test_anthropic_generar_json_valida_con_pydantic():
    from pydantic import BaseModel

    class Salida(BaseModel):
        sentimiento: str

    llm = prov.AnthropicLLM(cfg_anthropic(), ClienteAnthropicFalso())
    assert prov.generar_json(llm, "s", "u", Salida).sentimiento == "positivo"


def test_anthropic_errores_claros():
    with pytest.raises(ProveedorError, match="ANTHROPIC_API_KEY"):
        prov.crear_llm(replace(get_config(), llm_provider="anthropic", anthropic_api_key=""))
    llm = prov.AnthropicLLM(cfg_anthropic(), ClienteAnthropicFalso(stop_reason="refusal"))
    with pytest.raises(ProveedorError, match="negó"):
        llm.generar("s", "u")


def test_embeddings_hf_se_elige_por_configuracion(monkeypatch):
    llamadas = []

    def post_falso(url, json, headers, timeout):
        llamadas.append((url, json, headers))
        return httpx.Response(200, json=[[0.1] * 1024 for _ in json["inputs"]])

    monkeypatch.setattr(prov.httpx, "post", post_falso)
    emb = prov.crear_embeddings(replace(get_config(), embeddings_provider="hf", hf_token="hf_test"))
    assert isinstance(emb, prov.HuggingFaceEmbeddings)
    vectores = emb.embeber(["hola", "mundo"])
    assert len(vectores) == 2 and len(vectores[0]) == 1024
    assert "bge-m3" in llamadas[0][0] and llamadas[0][2]["Authorization"] == "Bearer hf_test"


def test_embeddings_hf_errores_claros(monkeypatch):
    with pytest.raises(ProveedorError, match="HF_TOKEN"):
        prov.crear_embeddings(replace(get_config(), embeddings_provider="hf", hf_token=""))
    monkeypatch.setattr(prov.httpx, "post", lambda *a, **k: httpx.Response(401, text="unauthorized"))
    emb = prov.crear_embeddings(replace(get_config(), embeddings_provider="hf", hf_token="malo"))
    with pytest.raises(ProveedorError, match="no es válido"):
        emb.embeber(["x"])


def test_proveedor_desconocido():
    with pytest.raises(ProveedorError, match="Opciones: ollama, anthropic"):
        prov.crear_llm(replace(get_config(), llm_provider="openai"))
