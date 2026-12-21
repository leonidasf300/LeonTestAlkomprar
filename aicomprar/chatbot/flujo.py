"""The fixed chatbot flow: filters (LLM) → SQL statistics → vector search → cited answer (LLM).

`responder` is the single entry point for the CLI, the evaluation and the UI. It raises ErrorApp
subclasses (database or provider down) whose message can be shown to the user as-is.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from dataclasses import replace

import psycopg

from .. import db
from ..busqueda import FiltrosBusqueda, buscar
from ..config import Config, get_config
from ..errores import ErrorApp
from ..proveedores import LLM, Embeddings, crear_embeddings, crear_llm
from ..registro import CANAL_NOTICIA, CANAL_RESENA
from .estadisticas import Estadisticas, estadisticas_por_intencion
from .filtros import Filtros, extraer_filtros
from .respuesta import Respuesta, a_cita, redactar, sin_datos

log = logging.getLogger(__name__)
K_EJEMPLOS = 6


def describir_periodo(filtros: Filtros, cfg: Config) -> str:
    if filtros.fuera_de_ventana:
        return "fuera de la ventana de análisis"
    meses = filtros.meses_efectivos(cfg)
    if not meses:
        return f"{cfg.nombre_mes(1)} a {cfg.nombre_mes(cfg.ventana_meses)} (toda la ventana)"
    if filtros.temporada and not filtros.meses:
        return f"{cfg.nombre_mes(meses[0])} a {cfg.nombre_mes(meses[-1])} (temporada {filtros.temporada})"
    nombres = [cfg.nombre_mes(m) for m in meses]
    etiqueta = f"mes {meses[0]}" if len(meses) == 1 else "meses " + ", ".join(map(str, meses[:-1])) + f" y {meses[-1]}"
    return (nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]) + f" ({etiqueta})"


def _planes_de_busqueda(filtros: Filtros, base: FiltrosBusqueda, est: Estadisticas) -> list[tuple[FiltrosBusqueda, int]]:
    """Which examples illustrate each intent: (filters, k) searches, all inside the question's period."""
    resena = replace(base, canal=CANAL_RESENA)
    if filtros.intencion == "quejas":
        return [(replace(resena, sentimiento="negativo"), K_EJEMPLOS)]
    if filtros.intencion == "mejor_valorados":
        mejores = [c["categoria"] for c in est.datos["categorias"][:2]]
        return [(replace(resena, sentimiento="positivo", categoria=c), K_EJEMPLOS // len(mejores)) for c in mejores]
    if filtros.intencion == "ranking_productos":  # one review of each product with the most interaction
        return [(replace(resena, producto_id=p["producto_id"]), 1) for p in est.datos["productos"]]
    if filtros.intencion == "promociones":  # customer mentions plus industry news about campaigns
        promo = replace(base, temas=None, con_promo=True)
        return [(replace(promo, canal=CANAL_RESENA), 3), (replace(promo, canal=CANAL_NOTICIA), 4)]
    if filtros.sentimiento:
        return [(replace(resena, sentimiento=filtros.sentimiento), K_EJEMPLOS)]
    return [(replace(resena, sentimiento=s), k) for s, k in (("positivo", 3), ("negativo", 2), ("neutro", 1))]


def _buscar_ejemplos(conn: psycopg.Connection, pregunta: str, filtros: Filtros, base: FiltrosBusqueda,
                     est: Estadisticas, embeddings: Embeddings) -> list[dict]:
    vector = embeddings.embeber([pregunta])[0]
    planes = _planes_de_busqueda(filtros, base, est)
    planes.append((replace(base, canal=CANAL_RESENA), K_EJEMPLOS))  # safety net: any review of the period
    ejemplos: dict[str, dict] = {}
    for i, (f, k) in enumerate(planes):
        if i == len(planes) - 1 and len(ejemplos) >= 2:
            break
        for reg in buscar(conn, pregunta, f, k, vector=vector):
            ejemplos.setdefault(reg["id"], reg)
    return list(ejemplos.values())


@contextmanager
def _conexion(conn: psycopg.Connection | None):
    if conn is not None:
        yield conn
    else:
        with db.conectar() as propia:
            yield propia


def responder(pregunta: str, *, conn: psycopg.Connection | None = None, llm: LLM | None = None,
              embeddings: Embeddings | None = None, cfg: Config | None = None) -> Respuesta:
    """Answer a Marketing question in Spanish with citations, grounded in the database."""
    pregunta = (pregunta or "").strip()
    if not pregunta:
        raise ErrorApp("Escriba una pregunta.")
    cfg = cfg or get_config()
    llm = llm or crear_llm(cfg)
    embeddings = embeddings or crear_embeddings(cfg)

    filtros = extraer_filtros(pregunta, llm, cfg)
    periodo = describir_periodo(filtros, cfg)
    resultado = Respuesta(pregunta=pregunta, texto="", filtros=filtros, periodo=periodo,
                          modelo=getattr(llm, "modelo", cfg.llm_model))
    if filtros.fuera_de_ventana:
        resultado.suficiente = False
        resultado.texto = sin_datos(cfg, "la pregunta se refiere a un periodo fuera de la ventana de análisis")
        return resultado

    with _conexion(conn) as c:
        base = FiltrosBusqueda(meses=filtros.meses_efectivos(cfg) or None, categoria=filtros.categoria,
                               temas=filtros.temas or None)
        est = estadisticas_por_intencion(c, filtros.intencion, base, cfg, periodo)
        resultado.estadisticas = est.datos
        ejemplos = _buscar_ejemplos(c, pregunta, filtros, base, est, embeddings) if est.suficiente else []
    if not est.suficiente or not ejemplos:
        resultado.suficiente = False
        resultado.texto = sin_datos(cfg, est.motivo or f"no hay registros indexados de {periodo} para citar")
        return resultado

    fuentes = [a_cita(i, reg) for i, reg in enumerate(ejemplos, 1)]
    resultado.texto, resultado.citas = redactar(llm, cfg, pregunta, periodo, est, fuentes)
    log.info("Answered %r: intent=%s, period=%s, %d citations", pregunta, filtros.intencion, periodo,
             len(resultado.citas))
    return resultado
