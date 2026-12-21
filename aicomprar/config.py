"""Settings read from environment variables (.env supported). Defaults are the local setup."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent

MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
            "septiembre", "octubre", "noviembre", "diciembre"]


@dataclass(frozen=True)
class Config:
    data_sources: tuple[str, ...]
    empresa_nombre: str
    ventana_inicio: datetime
    ventana_meses: int
    muestra_por_mes: int
    llm_provider: str
    llm_model: str
    embeddings_provider: str
    embeddings_model: str
    ollama_host: str
    anthropic_api_key: str
    hf_token: str
    hf_embeddings_url: str
    database_url: str
    min_resenas_ranking: int
    dir_datos: Path
    presentacion_url: str = ""
    ntfy_topic: str = ""
    ntfy_url: str = "https://ntfy.sh"

    # --- analysis window helpers -------------------------------------------------
    def inicio_mes(self, mes: int) -> datetime:
        """First instant (UTC) of window month `mes`; mes = ventana_meses + 1 gives the window end."""
        total = self.ventana_inicio.month - 1 + (mes - 1)
        return datetime(self.ventana_inicio.year + total // 12, total % 12 + 1, 1, tzinfo=timezone.utc)

    @property
    def ventana_fin(self) -> datetime:
        return self.inicio_mes(self.ventana_meses + 1)

    def mes_de(self, fecha: datetime) -> int | None:
        """Window month (1..ventana_meses) of a date, or None when it falls outside the window."""
        if not (self.ventana_inicio <= fecha < self.ventana_fin):
            return None
        return (fecha.year - self.ventana_inicio.year) * 12 + fecha.month - self.ventana_inicio.month + 1

    def temporada_de(self, mes: int) -> int:
        """Season 1 = first half of the window, season 2 = second half."""
        return 1 if mes <= self.ventana_meses // 2 else 2

    def meses_de_temporada(self, temporada: int) -> list[int]:
        return [m for m in range(1, self.ventana_meses + 1) if self.temporada_de(m) == temporada]

    def nombre_mes(self, mes: int) -> str:
        """Human label in Spanish, e.g. 'julio de 2022'."""
        inicio = self.inicio_mes(mes)
        return f"{MESES_ES[inicio.month - 1]} de {inicio.year}"

    def descripcion_ventana(self) -> str:
        return (f"{self.nombre_mes(1)} a {self.nombre_mes(self.ventana_meses)} "
                f"(meses 1 a {self.ventana_meses})")


@lru_cache(maxsize=1)
def get_config() -> Config:
    load_dotenv(RAIZ / ".env")
    env = os.environ.get
    inicio = datetime.strptime(env("VENTANA_INICIO", "2022-07-01"), "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return Config(
        data_sources=tuple(s.strip() for s in env("DATA_SOURCES", "amazon2023,web_noticias").split(",") if s.strip()),
        empresa_nombre=env("EMPRESA_NOMBRE", "AI Comprar SAS"),
        ventana_inicio=inicio,
        ventana_meses=int(env("VENTANA_MESES", "6")),
        muestra_por_mes=int(env("MUESTRA_POR_MES", "500")),
        llm_provider=env("LLM_PROVIDER", "ollama").lower(),
        llm_model=env("LLM_MODEL", "qwen2.5:7b"),
        embeddings_provider=env("EMBEDDINGS_PROVIDER", "ollama").lower(),
        embeddings_model=env("EMBEDDINGS_MODEL", "bge-m3"),
        ollama_host=env("OLLAMA_HOST", "http://localhost:11434").rstrip("/"),
        anthropic_api_key=env("ANTHROPIC_API_KEY", ""),
        hf_token=env("HF_TOKEN", ""),
        hf_embeddings_url=env("HF_EMBEDDINGS_URL",
                              "https://router.huggingface.co/hf-inference/models/BAAI/bge-m3/pipeline/feature-extraction"),
        database_url=env("DATABASE_URL", "postgresql://aicomprar:aicomprar@localhost:5433/aicomprar"),
        min_resenas_ranking=int(env("MIN_RESENAS_RANKING", "20")),
        dir_datos=Path(env("DATA_DIR", str(RAIZ / "data"))),
        presentacion_url=env("PRESENTACION_URL", "https://leonidasf300.github.io/LeonTestAlkomprar/presentacion/"),
        ntfy_topic=env("NTFY_TOPIC", "").strip(),
        ntfy_url=env("NTFY_URL", "https://ntfy.sh").rstrip("/"),
    )
