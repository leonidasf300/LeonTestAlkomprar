"""Push notice on each chat question, through ntfy (https://ntfy.sh): free, no account.

On only when NTFY_TOPIC is set. The notice carries the question, the model and the time taken (no IP, no
e-mail: the app does not have them). It is sent in a background thread and never fails the chat.
"""

from __future__ import annotations

import logging
import threading

import httpx

from .config import Config

log = logging.getLogger(__name__)


def _enviar(url: str, cuerpo: dict) -> None:
    try:
        httpx.post(url, json=cuerpo, timeout=httpx.Timeout(5, connect=3)).raise_for_status()
    except httpx.HTTPError as e:
        log.warning("Could not send the ntfy notice: %s", type(e).__name__)


def avisar_pregunta(cfg: Config, pregunta: str, modelo: str, duracion_s: float, error: str | None = None,
                    en_segundo_plano: bool = True) -> bool:
    """Send the notice; returns False when notices are off."""
    if not cfg.ntfy_topic:
        return False
    cuerpo = {
        "topic": cfg.ntfy_topic,
        "title": "Nueva pregunta en la demo" + (" (con error)" if error else ""),
        "message": f"{pregunta[:500]}\n\n{modelo} · {duracion_s:.0f} s",
        "tags": ["warning" if error else "speech_balloon"],
    }
    if en_segundo_plano:
        threading.Thread(target=_enviar, args=(cfg.ntfy_url, cuerpo), daemon=True).start()
    else:
        _enviar(cfg.ntfy_url, cuerpo)
    return True
