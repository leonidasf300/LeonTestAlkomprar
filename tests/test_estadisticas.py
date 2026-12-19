"""Fixed SQL statistics against a small known dataset."""

import pytest

from aicomprar import db
from aicomprar.busqueda import FiltrosBusqueda
from aicomprar.chatbot import estadisticas as est
from aicomprar.config import get_config
from aicomprar.registro import CANAL_NOTICIA

from .conftest import enriquecer_a_mano, registro

cfg = get_config()


@pytest.fixture
def datos(conn):
    """Month 5: 6 enriched Audio/TV reviews + 1 failed + 1 not enriched; month 1: 2 reviews; 2 news."""
    filas = [  # n, mes, categoria, rating, votos, producto, sentimiento, temas, promo
        (1, 5, "Audio", 5, 10, "P1", "positivo", ["calidad"], "Black Friday"),
        (2, 5, "Audio", 5, 0, "P1", "positivo", ["calidad", "precio u oferta"], None),
        (3, 5, "Audio", 1, 30, "P2", "negativo", ["funcionamiento", "devolución"], None),
        (4, 5, "TV y video", 2, 2, "P3", "negativo", ["funcionamiento"], None),
        (5, 5, "TV y video", 1, 0, "P3", "negativo", ["entrega"], "Black Friday"),
        (6, 5, "TV y video", 3, 0, "P3", "neutro", ["diseño"], None),
        (7, 1, "Accesorios", 5, 1, "P4", "positivo", ["calidad"], "Prime Day"),
        (8, 1, "Accesorios", 4, 0, "P5", "positivo", ["diseño"], None),
    ]
    db.guardar_registros(conn, [registro(n, mes=m, categoria=c, rating=r, interacciones=v, producto=p)
                                for n, m, c, r, v, p, *_ in filas]
                         + [registro(20, mes=5, categoria="Audio", interacciones=7, producto="P1"),   # not enriched
                            registro(21, mes=5, categoria="Audio", producto="P9"),                    # failed enrichment
                            registro(30, mes=5, canal=CANAL_NOTICIA), registro(31, mes=5, canal=CANAL_NOTICIA)])
    for n, *_, sentimiento, temas, promo in filas:
        enriquecer_a_mano(conn, f"amazon2023:{n:04d}", sentimiento, temas, promo)
    enriquecer_a_mano(conn, "amazon2023:0021", "neutro", [], None, error="json inválido")
    enriquecer_a_mano(conn, "web_noticias:0030", "neutro", ["precio u oferta"], "Black Friday")
    enriquecer_a_mano(conn, "web_noticias:0031", "neutro", ["precio u oferta"], "Cyber Monday")
    return conn


MES5 = FiltrosBusqueda(meses=[5])


def test_distribucion_de_sentimiento(datos):
    d = est.distribucion_sentimiento(datos, MES5)
    assert d["n"] == 6                                              # failed, not enriched and news excluded
    assert d["conteo"] == {"positivo": 2, "neutro": 1, "negativo": 3}
    assert d["porcentaje"] == {"positivo": 33, "neutro": 17, "negativo": 50} and d["predominante"] == "negativo"
    assert est.distribucion_sentimiento(datos, FiltrosBusqueda(meses=[3]))["n"] == 0


def test_top_temas_de_quejas(datos):
    temas = est.temas_por_sentimiento(datos, MES5, "negativo")
    assert temas[0] == {"tema": "funcionamiento", "n": 2}
    assert {t["tema"] for t in temas[1:]} == {"devolución", "entrega"}
    assert est.temas_por_sentimiento(datos, FiltrosBusqueda(meses=[5], categoria="Audio"), "negativo")[0]["n"] == 1


def test_top_categorias_y_productos_por_volumen_e_interaccion(datos):
    categorias = est.top_categorias(datos, MES5)                    # every loaded review counts, enriched or not
    assert [(c["categoria"], c["resenas"], c["interacciones"]) for c in categorias] == [("Audio", 5, 47), ("TV y video", 3, 2)]
    productos = est.top_productos(datos, MES5)
    assert [(p["producto_id"], p["resenas"], p["interacciones"]) for p in productos[:2]] == [("P2", 1, 30), ("P1", 3, 17)]


def test_top_promociones_con_resenas_y_noticias(datos):
    d = est.top_promociones(datos, MES5)
    assert d["promos"][0] == {"promo": "Black Friday", "menciones": 3, "en_resenas": 2, "en_noticias": 1, "interacciones": 10}
    assert d["promos"][1]["promo"] == "Cyber Monday"
    assert (d["resenas_analizadas"], d["resenas_con_promo"]) == (6, 2)
    assert [p["promo"] for p in est.top_promociones(datos, FiltrosBusqueda())["promos"]] == ["Black Friday", "Prime Day", "Cyber Monday"]


def test_categorias_mejor_valoradas_con_minimo(datos):
    todas = est.categorias_mejor_valoradas(datos, FiltrosBusqueda(), min_resenas=2)
    assert [(c["categoria"], c["pct_positivo"], c["n"]) for c in todas] == [("Accesorios", 100, 2), ("Audio", 67, 3), ("TV y video", 0, 3)]
    assert [c["categoria"] for c in est.categorias_mejor_valoradas(datos, FiltrosBusqueda(), min_resenas=3)] == ["Audio", "TV y video"]


def test_bloques_por_intencion(datos):
    quejas = est.estadisticas_por_intencion(datos, "quejas", MES5, cfg, "noviembre de 2022 (mes 5)")
    assert quejas.suficiente and quejas.hechos == ["funcionamiento"] and "3 de 6" in quejas.texto
    opinion = est.estadisticas_por_intencion(datos, "opinion_general", MES5, cfg, "noviembre de 2022 (mes 5)")
    assert opinion.hechos == ["33%", "17%", "50%", "negativo"]
    promos = est.estadisticas_por_intencion(datos, "promociones", MES5, cfg, "noviembre de 2022 (mes 5)")
    assert promos.hechos == ["Black Friday", "limitaci"] and "Limitación" in promos.resumen
    vacio = est.estadisticas_por_intencion(datos, "quejas", FiltrosBusqueda(meses=[3]), cfg, "septiembre de 2022 (mes 3)")
    assert not vacio.suficiente and "no hay reseñas negativas" in vacio.motivo
