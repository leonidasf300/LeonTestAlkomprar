"""Common Registro contract: every source yields exactly this, and nothing downstream knows the source."""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .config import get_config

TAXONOMIA = ("Computadores y tablets", "Audio", "TV y video", "Celulares y wearables",
             "Accesorios", "Cámaras y seguridad", "Otros")
CANAL_RESENA = "reseña_producto"
CANAL_NOTICIA = "noticia"
CANALES = (CANAL_RESENA, CANAL_NOTICIA, "red_social")


def hash_corto(*partes: str) -> str:
    """Stable 16-hex digest; used for ids and to anonymize authors (the original id is never stored)."""
    return hashlib.sha256("|".join(partes).encode("utf-8")).hexdigest()[:16]


class Registro(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    fuente: str = Field(min_length=1)
    fecha: datetime
    fecha_sintetica: bool = False
    canal: Literal["reseña_producto", "noticia", "red_social"]
    url: str | None = None
    autor_hash: str = Field(min_length=8)
    titulo: str = ""
    texto: str = Field(min_length=1)
    idioma: Literal["en", "es"]
    rating: int | None = Field(default=None, ge=1, le=5)
    interacciones: int | None = Field(default=None, ge=0)
    compra_verificada: bool | None = None
    producto_id: str | None = None
    producto_titulo: str | None = None
    marca: str | None = None
    precio: float | None = Field(default=None, ge=0)
    categoria_origen: str
    categoria: Literal[TAXONOMIA]  # type: ignore[valid-type]
    # Derived at ingest from `fecha` and the configured window; never provided by the source.
    mes: int = 0
    temporada: int = 0

    @model_validator(mode="after")
    def _validar_y_derivar(self) -> "Registro":
        if not self.id.startswith(f"{self.fuente}:"):
            raise ValueError(f"id must be prefixed with the source: {self.id!r}")
        if self.fecha.tzinfo is None:
            raise ValueError("fecha must be timezone-aware")
        cfg = get_config()
        mes = cfg.mes_de(self.fecha)
        if mes is None:
            raise ValueError(f"fecha {self.fecha.date()} is outside the analysis window")
        self.mes = mes
        self.temporada = cfg.temporada_de(mes)
        return self
