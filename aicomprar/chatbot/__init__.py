"""Chatbot with a fixed flow. Use `responder(pregunta)`; it returns a `Respuesta` with text and citations."""

from .flujo import responder
from .respuesta import Cita, Respuesta

__all__ = ["responder", "Respuesta", "Cita"]
