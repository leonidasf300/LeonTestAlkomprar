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


PROVEEDORES_LLM: dict[str, Callable[[Config], LLM]] = {"ollama": OllamaLLM}
PROVEEDORES_EMBEDDINGS: dict[str, Callable[[Config], Embeddings]] = {"ollama": OllamaEmbeddings}


def crear_llm(cfg: Config | None = None) -> LLM:
    cfg = cfg or get_config()
    if cfg.llm_provider not in PROVEEDORES_LLM:
        raise ProveedorError(f"LLM_PROVIDER={cfg.llm_provider!r} no está disponible. "
                             f"Opciones: {', '.join(PROVEEDORES_LLM)}.")
    return PROVEEDORES_LLM[cfg.llm_provider](cfg)


def crear_embeddings(cfg: Config | None = None) -> Embeddings:
    cfg = cfg or get_config()
    if cfg.embeddings_provider not in PROVEEDORES_EMBEDDINGS:
        raise ProveedorError(f"EMBEDDINGS_PROVIDER={cfg.embeddings_provider!r} no está disponible. "
                             f"Opciones: {', '.join(PROVEEDORES_EMBEDDINGS)}.")
    return PROVEEDORES_EMBEDDINGS[cfg.embeddings_provider](cfg)
