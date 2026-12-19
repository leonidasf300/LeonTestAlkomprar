"""Step 2 of the chatbot: fixed SQL statistics per intent.

Sentiment, topics and promotions come from the LLM enrichment (only enriched records count);
volume and interaction (`helpful_vote`) are computed over every loaded review. Each intent returns
the figures, a Spanish text block for the LLM, the key facts the answer must contain and a
deterministic one-sentence summary used when the LLM leaves a key fact out.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import psycopg

from .. import db
from ..busqueda import JOIN_ENRIQUECIMIENTO, FiltrosBusqueda, condiciones_sql
from ..config import Config
from ..enriquecimiento import PROMO_GENERICA
from ..registro import CANAL_NOTICIA, CANAL_RESENA

DESDE = f"FROM registros r {JOIN_ENRIQUECIMIENTO}"
ES_RESENA = f"r.canal = '{CANAL_RESENA}'"
MIN_RESENAS_CON_PROMO = 30   # below this, promotion figures are reported with a limitation note


@dataclass
class Estadisticas:
    intencion: str
    suficiente: bool = True
    motivo: str = ""                                   # why there is not enough data
    datos: dict = field(default_factory=dict)          # raw figures (for the UI and the evaluation)
    texto: str = ""                                    # block handed to the LLM
    hechos: list[str] = field(default_factory=list)    # strings the answer must contain
    resumen: str = ""                                  # deterministic sentence with the key figures


def _donde(f: FiltrosBusqueda, params: dict, **cambios) -> str:
    return condiciones_sql(replace(f, **cambios), params)


def _enumerar(partes: list[str]) -> str:
    return "; ".join(f"{i}. {p}" for i, p in enumerate(partes, 1))


def _lista(nombres: list[str]) -> str:
    return nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]


# --- fixed queries ----------------------------------------------------------------------
def distribucion_sentimiento(conn: psycopg.Connection, f: FiltrosBusqueda) -> dict:
    """Counts and rounded percentages per sentiment over enriched customer reviews."""
    params: dict = {}
    filas = db.consultar(conn, f"""
        SELECT e.sentimiento, count(*) AS n {DESDE}
        WHERE {_donde(f, params, sentimiento=None)} AND {ES_RESENA} AND e.sentimiento IS NOT NULL
        GROUP BY e.sentimiento""", params)
    conteo = {s: 0 for s in ("positivo", "neutro", "negativo")} | {x["sentimiento"]: x["n"] for x in filas}
    n = sum(conteo.values())
    return {"n": n, "conteo": conteo,
            "porcentaje": {s: round(100 * c / n) if n else 0 for s, c in conteo.items()},
            "predominante": max(conteo, key=conteo.get) if n else None}


def temas_por_sentimiento(conn: psycopg.Connection, f: FiltrosBusqueda, sentimiento: str, limite: int = 5) -> list[dict]:
    """Most frequent topics among customer reviews with the given sentiment."""
    params: dict = {"limite": limite}
    return db.consultar(conn, f"""
        SELECT t.tema, count(*) AS n {DESDE} CROSS JOIN LATERAL unnest(e.temas) AS t(tema)
        WHERE {_donde(f, params, sentimiento=sentimiento)} AND {ES_RESENA}
        GROUP BY t.tema ORDER BY n DESC, t.tema LIMIT %(limite)s""", params)


def top_categorias(conn: psycopg.Connection, f: FiltrosBusqueda) -> list[dict]:
    """Categories by number of reviews, with their interactions (all loaded reviews)."""
    params: dict = {}
    return db.consultar(conn, f"""
        SELECT r.categoria, count(*) AS resenas, coalesce(sum(r.interacciones), 0) AS interacciones {DESDE}
        WHERE {_donde(f, params)} AND {ES_RESENA}
        GROUP BY r.categoria ORDER BY resenas DESC, interacciones DESC, r.categoria""", params)


def top_productos(conn: psycopg.Connection, f: FiltrosBusqueda, limite: int = 5) -> list[dict]:
    """Products by interactions and number of reviews (all loaded reviews)."""
    params: dict = {"limite": limite}
    return db.consultar(conn, f"""
        SELECT r.producto_id, max(r.producto_titulo) AS producto, max(r.categoria) AS categoria,
               count(*) AS resenas, coalesce(sum(r.interacciones), 0) AS interacciones {DESDE}
        WHERE {_donde(f, params)} AND {ES_RESENA} AND r.producto_id IS NOT NULL
        GROUP BY r.producto_id ORDER BY interacciones DESC, resenas DESC, producto LIMIT %(limite)s""", params)


def top_promociones(conn: psycopg.Connection, f: FiltrosBusqueda, limite: int = 5) -> dict:
    """Promotions or events by mentions (reviews and news) and by interactions in reviews."""
    params: dict = {"limite": limite}
    donde = _donde(f, params, sentimiento=None, temas=None, canal=None, fuente=None)
    promos = db.consultar(conn, f"""
        SELECT e.promo, count(*) AS menciones,
               count(*) FILTER (WHERE {ES_RESENA}) AS en_resenas,
               count(*) FILTER (WHERE r.canal = '{CANAL_NOTICIA}') AS en_noticias,
               coalesce(sum(r.interacciones) FILTER (WHERE {ES_RESENA}), 0) AS interacciones {DESDE}
        WHERE {donde} AND e.promo IS NOT NULL
        GROUP BY e.promo ORDER BY menciones DESC, interacciones DESC, e.promo LIMIT %(limite)s""", params)
    base = db.consultar(conn, f"""
        SELECT count(*) AS resenas, count(e.promo) AS con_promo {DESDE}
        WHERE {donde} AND {ES_RESENA} AND e.sentimiento IS NOT NULL""", params)[0]
    return {"promos": promos, "resenas_analizadas": base["resenas"], "resenas_con_promo": base["con_promo"]}


def categorias_mejor_valoradas(conn: psycopg.Connection, f: FiltrosBusqueda, min_resenas: int) -> list[dict]:
    """Categories by share of positive reviews, with at least `min_resenas` enriched reviews."""
    params: dict = {"min": min_resenas}
    return db.consultar(conn, f"""
        SELECT r.categoria, count(*) AS n, count(*) FILTER (WHERE e.sentimiento = 'positivo') AS positivas,
               round(100.0 * count(*) FILTER (WHERE e.sentimiento = 'positivo') / count(*))::int AS pct_positivo,
               round(avg(r.rating), 1)::float AS rating_promedio {DESDE}
        WHERE {_donde(f, params, sentimiento=None)} AND {ES_RESENA} AND e.sentimiento IS NOT NULL
        GROUP BY r.categoria HAVING count(*) >= %(min)s
        ORDER BY 1.0 * count(*) FILTER (WHERE e.sentimiento = 'positivo') / count(*) DESC, n DESC, r.categoria""",
                        params)


# --- one builder per intent ---------------------------------------------------------------
def _opinion_general(conn, f, cfg, periodo) -> Estadisticas:
    dist = distribucion_sentimiento(conn, f)
    if not dist["n"]:
        return Estadisticas("opinion_general", False, f"no hay reseñas de clientes analizadas para {periodo}")
    pct, pred = dist["porcentaje"], dist["predominante"]
    positivos = temas_por_sentimiento(conn, f, "positivo", 4)
    negativos = temas_por_sentimiento(conn, f, "negativo", 4)
    cifras = f"{pct['positivo']}% positivo, {pct['neutro']}% neutro y {pct['negativo']}% negativo"
    temas = lambda filas: ", ".join(f"{t['tema']} ({t['n']})" for t in filas) or "sin datos"  # noqa: E731
    return Estadisticas(
        "opinion_general", datos={"sentimiento": dist, "temas_positivos": positivos, "temas_negativos": negativos},
        texto=(f"Reseñas de clientes analizadas en {periodo}: {dist['n']}.\n"
               f"Distribución de sentimiento: {cifras}. Sentimiento predominante: {pred}.\n"
               f"Temas más frecuentes en reseñas positivas (n.º de reseñas): {temas(positivos)}.\n"
               f"Temas más frecuentes en reseñas negativas (n.º de reseñas): {temas(negativos)}."),
        hechos=[f"{pct[s]}%" for s in ("positivo", "neutro", "negativo")] + [pred],
        resumen=(f"de {dist['n']} reseñas de clientes analizadas en {periodo}, el sentimiento fue {cifras}; "
                 f"predomina el sentimiento {pred}."))


def _ranking_productos(conn, f, cfg, periodo) -> Estadisticas:
    categorias = top_categorias(conn, f)
    if not categorias:
        return Estadisticas("ranking_productos", False, f"no hay reseñas de clientes para {periodo}")
    por_interaccion = sorted(categorias, key=lambda c: -c["interacciones"])
    productos = top_productos(conn, f)
    cat = lambda c: f"{c['categoria']} ({c['resenas']} reseñas, {c['interacciones']} votos de utilidad)"  # noqa: E731
    top3 = [c["categoria"] for c in categorias[:3]]
    return Estadisticas(
        "ranking_productos",
        datos={"categorias": categorias, "categorias_por_interaccion": por_interaccion, "productos": productos},
        texto=(f"Reseñas de clientes en {periodo}: {sum(c['resenas'] for c in categorias)}.\n"
               f"Categorías con más reseñas (visibilidad): {_enumerar([cat(c) for c in categorias[:5]])}.\n"
               f"Categorías con más interacción (votos de utilidad): {_enumerar([cat(c) for c in por_interaccion[:3]])}.\n"
               "Productos con más interacción: " + _enumerar([
                   f"\"{(p['producto'] or 'sin título')[:70]}\" ({p['categoria']}): {p['resenas']} reseñas, "
                   f"{p['interacciones']} votos de utilidad" for p in productos]) + "."),
        hechos=top3,
        resumen=(f"las categorías con más reseñas en {periodo} fueron {_lista([cat(c) for c in categorias[:3]])}; "
                 f"por interacción lideran {_lista([c['categoria'] for c in por_interaccion[:3]])}."))


def _promociones(conn, f, cfg, periodo) -> Estadisticas:
    datos = top_promociones(conn, f, limite=10)
    promos = datos["promos"]
    if not promos:
        return Estadisticas("promociones", False,
                            f"ningún registro analizado de {periodo} menciona promociones o eventos comerciales")
    # Named events lead the ranking; generic "sale or discount" mentions are reported apart.
    generica = next((p for p in promos if p["promo"] == PROMO_GENERICA), None)
    principales = [p for p in promos if p["promo"] != PROMO_GENERICA] or promos
    escaso = datos["resenas_con_promo"] < MIN_RESENAS_CON_PROMO
    limitacion = (f"Limitación: solo {datos['resenas_con_promo']} de {datos['resenas_analizadas']} reseñas de "
                  "clientes analizadas mencionan una promoción, así que la interacción (votos de utilidad) se mide "
                  "con pocos datos; las noticias son contexto del sector, no opiniones de clientes.")
    linea = lambda p: (f"{p['promo']}: {p['menciones']} menciones ({p['en_resenas']} en reseñas de clientes, "  # noqa: E731
                       f"{p['en_noticias']} en noticias del sector), {p['interacciones']} votos de utilidad en reseñas")
    aparte = (f"Además hay {generica['menciones']} menciones de ofertas o descuentos sin un evento con nombre "
              f"({generica['en_resenas']} en reseñas de clientes, {generica['en_noticias']} en noticias del sector).\n"
              if generica and generica is not principales[0] else "")
    return Estadisticas(
        "promociones", datos=datos | {"escaso": escaso},
        texto=(f"Promociones o eventos más mencionados en {periodo}: {_enumerar([linea(p) for p in principales[:5]])}.\n"
               + aparte
               + (limitacion if escaso else f"{datos['resenas_con_promo']} de {datos['resenas_analizadas']} reseñas "
                  "analizadas mencionan una promoción.")),
        hechos=[principales[0]["promo"]] + (["limitaci"] if escaso else []),
        resumen=(f"la promoción o evento más mencionado en {periodo} fue {linea(principales[0])}"
                 + (f"; le siguen {_lista([p['promo'] for p in principales[1:3]])}" if len(principales) > 1 else "")
                 + "." + (f" {limitacion}" if escaso else "")))


def _quejas(conn, f, cfg, periodo) -> Estadisticas:
    dist = distribucion_sentimiento(conn, f)
    temas = temas_por_sentimiento(conn, f, "negativo", 5)
    negativas = dist["conteo"]["negativo"]
    if not negativas or not temas:
        return Estadisticas("quejas", False, f"no hay reseñas negativas analizadas para {periodo}")
    tema = lambda t: f"{t['tema']} ({t['n']} reseñas)"  # noqa: E731
    return Estadisticas(
        "quejas", datos={"sentimiento": dist, "temas_quejas": temas},
        texto=(f"Reseñas negativas en {periodo}: {negativas} de {dist['n']} reseñas de clientes analizadas "
               f"({dist['porcentaje']['negativo']}%).\n"
               f"Temas de queja más frecuentes en las reseñas negativas: {_enumerar([tema(t) for t in temas])}."),
        hechos=[temas[0]["tema"]],
        resumen=(f"el principal tema de queja en {periodo} fue {temas[0]['tema']} ({temas[0]['n']} de {negativas} "
                 "reseñas negativas)"
                 + (f", seguido de {_lista([tema(t) for t in temas[1:3]])}" if len(temas) > 1 else "") + "."))


def _mejor_valorados(conn, f, cfg, periodo) -> Estadisticas:
    minimo = cfg.min_resenas_ranking
    categorias = categorias_mejor_valoradas(conn, f, minimo)
    if not categorias:
        return Estadisticas("mejor_valorados", False,
                            f"ninguna categoría tiene al menos {minimo} reseñas analizadas en {periodo}")
    cat = lambda c: (f"{c['categoria']}: {c['pct_positivo']}% de reseñas positivas ({c['positivas']} de {c['n']}), "  # noqa: E731
                     f"calificación promedio {c['rating_promedio']} estrellas")
    return Estadisticas(
        "mejor_valorados", datos={"categorias": categorias, "min_resenas": minimo},
        texto=(f"Categorías ordenadas por % de reseñas positivas en {periodo} (mínimo {minimo} reseñas analizadas): "
               f"{_enumerar([cat(c) for c in categorias])}."),
        hechos=[categorias[0]["categoria"]],
        resumen=(f"la categoría con mejores comentarios en {periodo} fue {cat(categorias[0])}"
                 + (f"; le siguen {_lista([c['categoria'] for c in categorias[1:3]])}" if len(categorias) > 1 else "")
                 + "."))


CONSTRUCTORES = {"opinion_general": _opinion_general, "ranking_productos": _ranking_productos,
                 "promociones": _promociones, "quejas": _quejas, "mejor_valorados": _mejor_valorados}


def estadisticas_por_intencion(conn: psycopg.Connection, intencion: str, f: FiltrosBusqueda, cfg: Config,
                               periodo: str) -> Estadisticas:
    return CONSTRUCTORES[intencion](conn, f, cfg, periodo)
