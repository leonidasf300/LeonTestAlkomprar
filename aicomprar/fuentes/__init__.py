"""Data sources. Each one yields valid `Registro` objects; activate them with DATA_SOURCES."""

from __future__ import annotations

from typing import Iterator, Protocol

from ..config import Config
from ..errores import DatosError
from ..registro import Registro
from .amazon2023 import FuenteAmazon2023
from .web_noticias import FuenteWebNoticias


class Fuente(Protocol):
    nombre: str

    def registros(self) -> Iterator[Registro]: ...


FUENTES = {FuenteAmazon2023.nombre: FuenteAmazon2023, FuenteWebNoticias.nombre: FuenteWebNoticias}


def crear_fuente(nombre: str, cfg: Config, **opciones) -> Fuente:
    if nombre not in FUENTES:
        raise DatosError(f"Fuente desconocida: {nombre!r}. Disponibles: {', '.join(FUENTES)}.")
    return FUENTES[nombre](cfg, **opciones)
