"""LLM and embeddings providers behind a minimal interface (the only abstraction needed for the cloud).

Local: Ollama for both. Select with LLM_PROVIDER / EMBEDDINGS_PROVIDER; new providers register in
the two dictionaries at the bottom.
"""

from __future__ import annotations

import json
import logging
from typing import Callable, Protocol, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from .config import Config, get_config
from .errores import ProveedorError

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

NUM_CTX = 4096            # one context size for every call, so Ollama never reloads the model
MANTENER_MODELO = "30m"


class SalidaInvalidaError(ProveedorError):
    """The LLM answered, but not with the JSON that was asked for (after retries)."""


class LLM(Protocol):
    def generar(self, sistema: str, usuario: str, *, esquema: dict | None = None,
                max_tokens: int = 512, temperatura: float = 0.0) -> str:
        """Return the model text. With `esquema` (a JSON Schema) the text must be a JSON object."""
        ...


class Embeddings(Protocol):
    def embeber(self, textos: list[str]) -> list[list[float]]: ...


def _post_ollama(cfg: Config, ruta: str, cuerpo: dict, modelo: str, timeout_s: float) -> dict:
    """POST to Ollama turning every failure into a ProveedorError with a clear message in Spanish."""
    try:
        resp = httpx.post(f"{cfg.ollama_host}{ruta}", json=cuerpo, timeout=httpx.Timeout(timeout_s, connect=5))
    except httpx.ConnectError as e:
        raise ProveedorError(f"No se pudo conectar con Ollama en {cfg.ollama_host}. Verifique que esté en "
                             "ejecución (`ollama serve`) y la variable OLLAMA_HOST.") from e
    except httpx.TimeoutException as e:
        raise ProveedorError(f"Ollama no respondió en {timeout_s:.0f} s (modelo {modelo}). En CPU el modelo es "
                             "lento; reintente o use un modelo más pequeño.") from e
    except httpx.HTTPError as e:
        raise ProveedorError(f"Error de red al llamar a Ollama: {e}") from e
    if resp.status_code == 404:
        raise ProveedorError(f"Ollama no tiene el modelo {modelo!r}. Descárguelo con: ollama pull {modelo}")
    if resp.status_code >= 400:
        raise ProveedorError(f"Ollama respondió con el error {resp.status_code}: {resp.text[:200]}")
    try:
        return resp.json()
    except ValueError as e:
        raise ProveedorError("Ollama devolvió una respuesta que no es JSON.") from e


class OllamaLLM:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def generar(self, sistema: str, usuario: str, *, esquema: dict | None = None,
                max_tokens: int = 512, temperatura: float = 0.0) -> str:
        cuerpo = {
            "model": self.cfg.llm_model,
            # The fixed instructions go first so Ollama can reuse its prompt cache across calls.
            "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],
            "stream": False,
            "keep_alive": MANTENER_MODELO,
            "options": {"temperature": temperatura, "num_ctx": NUM_CTX, "num_predict": max_tokens},
        }
        if esquema is not None:
            cuerpo["format"] = esquema
        datos = _post_ollama(self.cfg, "/api/chat", cuerpo, self.cfg.llm_model, timeout_s=600)
        return (datos.get("message") or {}).get("content", "").strip()


class OllamaEmbeddings:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def embeber(self, textos: list[str]) -> list[list[float]]:
        if not textos:
            return []
        cuerpo = {"model": self.cfg.embeddings_model, "input": textos, "keep_alive": MANTENER_MODELO}
        vectores = _post_ollama(self.cfg, "/api/embed", cuerpo, self.cfg.embeddings_model, 300).get("embeddings")
        if not vectores or len(vectores) != len(textos):
            raise ProveedorError("Ollama no devolvió un embedding por cada texto.")
        return vectores


def generar_json(llm: LLM, sistema: str, usuario: str, modelo: type[T], *, max_tokens: int = 256,
                 reintentos: int = 2) -> T:
    """Ask for JSON and validate it with a pydantic model; retry on invalid output.

    Connection problems propagate at once (retrying would not help). Invalid JSON is retried with a
    little temperature and, if it persists, raises SalidaInvalidaError so the caller applies its default.
    """
    ultimo = ""
    for intento in range(reintentos + 1):
        texto = llm.generar(sistema, usuario, esquema=modelo.model_json_schema(), max_tokens=max_tokens,
                            temperatura=0.0 if intento == 0 else 0.4)
        try:
            return modelo.model_validate(json.loads(texto))
        except (ValueError, ValidationError) as e:
            ultimo = f"{type(e).__name__}: {str(e)[:200]}"
            log.warning("LLM returned invalid JSON (attempt %d of %d): %s | output: %.120r",
                        intento + 1, reintentos + 1, ultimo, texto)
    raise SalidaInvalidaError(f"El modelo no devolvió un JSON válido tras {reintentos + 1} intentos ({ultimo}).")


# --- cloud providers (section 8 of arquitectura.md) ------------------------------------------
MODELO_ANTHROPIC_POR_DEFECTO = "claude-opus-5-5"
MODELO_CLAUDE_CHAT = "claude-sonnet-5-5"   # offered in the chat selector when ANTHROPIC_API_KEY is set
MARGEN_RAZONAMIENTO = 4096   # adaptive thinking shares max_tokens with the visible answer


def _esquema_estricto(esquema):
    """Structured outputs need every object closed (additionalProperties: false)."""
    if isinstance(esquema, dict):
        esquema = {k: _esquema_estricto(v) for k, v in esquema.items()}
        if esquema.get("type") == "object":
            esquema.setdefault("additionalProperties", False)
    elif isinstance(esquema, list):
        esquema = [_esquema_estricto(v) for v in esquema]
    return esquema


class AnthropicLLM:
    """Claude through the official SDK. LLM_MODEL is used when it names a Claude model."""

    def __init__(self, cfg: Config, cliente=None):
        if not cfg.anthropic_api_key and cliente is None:
            raise ProveedorError("LLM_PROVIDER=anthropic requiere la variable ANTHROPIC_API_KEY.")
        import anthropic
        self._anthropic = anthropic
        self.cliente = cliente or anthropic.Anthropic(api_key=cfg.anthropic_api_key)
        self.modelo = cfg.llm_model if cfg.llm_model.startswith("claude") else MODELO_ANTHROPIC_POR_DEFECTO

    def generar(self, sistema: str, usuario: str, *, esquema: dict | None = None,
                max_tokens: int = 512, temperatura: float = 0.0) -> str:
        # Current Claude models reject sampling parameters, so `temperatura` is not sent.
        output_config: dict = {"effort": "low"}   # short extraction and grounded writing: low effort is enough
        if esquema is not None:
            output_config["format"] = {"type": "json_schema", "schema": _esquema_estricto(esquema)}
        a = self._anthropic
        try:
            resp = self.cliente.beta.messages.create(
                model=self.modelo, max_tokens=max_tokens + MARGEN_RAZONAMIENTO, system=sistema,
                messages=[{"role": "user", "content": usuario}], output_config=output_config,
                betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        except a.AuthenticationError as e:
            raise ProveedorError("La clave ANTHROPIC_API_KEY no es válida.") from e
        except a.RateLimitError as e:
            raise ProveedorError("La API de Anthropic limitó las solicitudes; intente de nuevo en un momento.") from e
        except a.APIConnectionError as e:
            raise ProveedorError("No se pudo conectar con la API de Anthropic. Revise la conexión a internet.") from e
        except a.APIStatusError as e:
            raise ProveedorError(f"La API de Anthropic respondió con el error {e.status_code}.") from e
        if resp.stop_reason == "refusal":
            raise ProveedorError("El modelo se negó a responder esta solicitud.")
        return "".join(b.text for b in resp.content if b.type == "text").strip()


class HuggingFaceEmbeddings:
    """bge-m3 on a Hugging Face endpoint (same model as local, so stored vectors stay valid)."""

    def __init__(self, cfg: Config):
        if not cfg.hf_token:
            raise ProveedorError("EMBEDDINGS_PROVIDER=hf requiere la variable HF_TOKEN.")
        self.cfg = cfg

    def embeber(self, textos: list[str]) -> list[list[float]]:
        if not textos:
            return []
        try:
            resp = httpx.post(self.cfg.hf_embeddings_url, json={"inputs": textos},
                              headers={"Authorization": f"Bearer {self.cfg.hf_token}"},
                              timeout=httpx.Timeout(120, connect=10))
        except httpx.HTTPError as e:
            raise ProveedorError(f"No se pudo conectar con Hugging Face: {type(e).__name__}.") from e
        if resp.status_code in (401, 403):
            raise ProveedorError("HF_TOKEN no es válido o no tiene acceso al modelo de embeddings.")
        if resp.status_code >= 400:
            raise ProveedorError(f"Hugging Face respondió con el error {resp.status_code}: {resp.text[:200]}")
        vectores = resp.json()
        if not isinstance(vectores, list) or len(vectores) != len(textos):
            raise ProveedorError("Hugging Face no devolvió un embedding por cada texto.")
        return vectores


PROVEEDORES_LLM: dict[str, Callable[[Config], LLM]] = {"ollama": OllamaLLM, "anthropic": AnthropicLLM}
PROVEEDORES_EMBEDDINGS: dict[str, Callable[[Config], Embeddings]] = {"ollama": OllamaEmbeddings,
                                                                      "hf": HuggingFaceEmbeddings}


def crear_llm(cfg: Config | None = None) -> LLM:
    cfg = cfg or get_config()
    if cfg.llm_provider not in PROVEEDORES_LLM:
        raise ProveedorError(f"LLM_PROVIDER={cfg.llm_provider!r} no está disponible. "
                             f"Opciones: {', '.join(PROVEEDORES_LLM)}.")
    return PROVEEDORES_LLM[cfg.llm_provider](cfg)


def modelos_ollama(cfg: Config | None = None) -> list[str]:
    """Chat models installed in Ollama (embedding models left out). Empty list when Ollama is unreachable."""
    cfg = cfg or get_config()
    try:
        resp = httpx.get(f"{cfg.ollama_host}/api/tags", timeout=httpx.Timeout(5, connect=2))
        resp.raise_for_status()
        nombres = [m["name"] for m in resp.json().get("models", [])]
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        log.warning("Could not list Ollama models at %s", cfg.ollama_host)
        return []
    embeddings = cfg.embeddings_model.split(":")[0]
    return sorted(n for n in nombres if not (n.split(":")[0] == embeddings or "embed" in n))


def proveedor_de(modelo: str) -> str:
    """LLM provider that serves a model name: Claude models go to Anthropic, the rest to Ollama."""
    return "anthropic" if modelo.startswith("claude") else "ollama"


def modelos_chat(cfg: Config | None = None) -> list[str]:
    """Models that can answer the chat: the configured one, the Ollama chat models that answer right now
    and Claude when there is an API key. No duplicates, configured model first."""
    cfg = cfg or get_config()
    opciones = [cfg.llm_model] + modelos_ollama(cfg)
    if cfg.anthropic_api_key:
        opciones.append(cfg.llm_model if cfg.llm_provider == "anthropic" else MODELO_CLAUDE_CHAT)
    return list(dict.fromkeys(opciones))


def crear_embeddings(cfg: Config | None = None) -> Embeddings:
    cfg = cfg or get_config()
    if cfg.embeddings_provider not in PROVEEDORES_EMBEDDINGS:
        raise ProveedorError(f"EMBEDDINGS_PROVIDER={cfg.embeddings_provider!r} no está disponible. "
                             f"Opciones: {', '.join(PROVEEDORES_EMBEDDINGS)}.")
    return PROVEEDORES_EMBEDDINGS[cfg.embeddings_provider](cfg)
