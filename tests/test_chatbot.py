"""The fixed flow end to end with fake providers: citations, key figures, 'no hay datos suficientes'."""

import pytest

from aicomprar import db
from aicomprar.busqueda import indexar
from aicomprar.chatbot import responder
from aicomprar.chatbot.estadisticas import Estadisticas
from aicomprar.chatbot.respuesta import a_cita, componer, faltan_hechos, normalizar_citas
from aicomprar.config import get_config
from aicomprar.errores import ErrorApp
from aicomprar.registro import CANAL_NOTICIA

from .conftest import EmbeddingsFalsos, LLMFalso, enriquecer_a_mano, registro

cfg = get_config()
FILTROS = {"meses": [], "temporada": None, "temas": [], "sentimiento": None, "categoria": None}


@pytest.fixture
def base(conn):
    regs = ([registro(i, mes=1, rating=5, texto="great sound, love it") for i in range(1, 4)]
            + [registro(4, mes=1, rating=1, texto="stopped working after a week"),
               registro(5, mes=2, rating=1, texto="arrived broken"),
               registro(6, mes=5, rating=4, texto="bought on black friday, great deal"),
               registro(7, mes=5, canal=CANAL_NOTICIA, texto="Black Friday: descuentos en tecnología")])
    db.guardar_registros(conn, regs)
    for i in (1, 2, 3):
        enriquecer_a_mano(conn, f"amazon2023:{i:04d}", "positivo", ["calidad"])
    enriquecer_a_mano(conn, "amazon2023:0004", "negativo", ["funcionamiento"])
    enriquecer_a_mano(conn, "amazon2023:0005", "negativo", ["entrega"])
    enriquecer_a_mano(conn, "amazon2023:0006", "positivo", ["precio u oferta"], "Black Friday")
    enriquecer_a_mano(conn, "web_noticias:0007", "neutro", ["precio u oferta"], "Black Friday")
    indexar(conn, embeddings=EmbeddingsFalsos())
    return conn


def _preguntar(conn, pregunta, intencion, borrador):
    llm = LLMFalso(FILTROS | {"intencion": intencion}, texto=borrador)
    return responder(pregunta, conn=conn, llm=llm, embeddings=EmbeddingsFalsos(), cfg=cfg), llm


def test_respuesta_con_citas_del_periodo_y_cifras_garantizadas(base):
    r, llm = _preguntar(base, "¿Qué opinó la gente durante el mes 1?", "opinion_general",
                        "A los clientes les gustó el sonido [1], aunque hubo fallas [4] y algo más [9].")
    assert r.suficiente and r.periodo == "julio de 2022 (mes 1)"
    assert "[9]" not in r.texto                                         # citation that does not exist is removed
    assert "Cifras clave (SQL)" in r.texto and "75% positivo, 0% neutro y 25% negativo" in r.texto
    assert len(r.citas) >= 2 and all(c.fecha.month == 7 and c.tipo == "reseña de cliente" for c in r.citas)
    existentes = {f["id"] for f in db.consultar(base, "SELECT id FROM registros")}
    assert {c.id for c in r.citas} <= existentes
    assert "ESTADÍSTICAS" in llm.llamadas[-1]["usuario"] and "75% positivo" in llm.llamadas[-1]["usuario"]
    assert "2022-07-10" in r.como_texto() and "amazon2023 (reseña de cliente)" in r.como_texto()


def test_no_se_agregan_cifras_si_el_llm_ya_las_dijo(base):
    r, _ = _preguntar(base, "¿Qué opinó la gente durante el mes 1?", "opinion_general",
                      "El 75 % fue positivo, el 0 % neutro y el 25 % negativo; predomina lo positivo [1][2].")
    assert "Cifras clave" not in r.texto and [c.numero for c in r.citas] == [1, 2]


def test_fuera_de_la_ventana_no_hay_datos_suficientes(base):
    r, llm = _preguntar(base, "¿Qué opinó la gente en marzo de 2023?", "opinion_general", "no debería usarse")
    assert not r.suficiente and r.texto.startswith("No hay datos suficientes") and r.citas == []
    assert all(l["con_esquema"] for l in llm.llamadas)                  # the answer LLM call never happened


def test_periodo_sin_datos_no_hay_datos_suficientes(base):
    r, _ = _preguntar(base, "¿Cuáles fueron las quejas del mes 3?", "quejas", "no debería usarse")
    assert not r.suficiente and "No hay datos suficientes" in r.texto and "septiembre de 2022" in r.texto


def test_promociones_cita_una_noticia_y_reconoce_la_limitacion(base):
    r, _ = _preguntar(base, "¿Qué descuentos o promociones generaron mayor interacción?", "promociones",
                      "Black Friday fue lo más mencionado [1].")
    assert any(c.tipo == "noticia del sector" and c.medio == "Diario Ejemplo" for c in r.citas)
    assert "Limitación" in r.texto and "web_noticias (noticia del sector, Diario Ejemplo)" in r.como_texto()


def test_quejas_solo_cita_resenas_negativas(base):
    r, _ = _preguntar(base, "¿Cuáles fueron las principales quejas?", "quejas", "Hubo fallas [1] y roturas [2].")
    assert {c.sentimiento for c in r.citas} == {"negativo"} and "Cifras clave" in r.texto


def test_pregunta_vacia():
    with pytest.raises(ErrorApp, match="Escriba una pregunta"):
        responder("   ", llm=LLMFalso(), embeddings=EmbeddingsFalsos(), cfg=cfg)


def test_hechos_clave():
    assert faltan_hechos("El 65% fue positivo", ["5%"]) == ["5%"]       # 5% is not inside 65%
    assert faltan_hechos("Un 5 % neutro; tema: Devolución", ["5%", "devolución"]) == []


def test_citas_agrupadas_se_normalizan():
    assert normalizar_citas("a [1, 3] b [2-4] c [Fuente 5] d [1 y 2] e [7]") == "a [1][3] b [2][3][4] c [5] d [1][2] e [7]"
    assert normalizar_citas("precio [USB 3.0] y año [2022]") == "precio [USB 3.0] y año [2022]"


def test_componer_completa_el_minimo_de_citas():
    fuentes = [a_cita(i, registro(i).model_dump() | {"sentimiento": "positivo"}) for i in (1, 2, 3)]
    texto, citas = componer("Todo bien [2].", Estadisticas("quejas", hechos=[]), fuentes)
    assert [c.numero for c in citas] == [1, 2] and texto == "Todo bien [2]."
