"""Filter and intent extraction: rules, validation of the LLM output, fallback, and the 6 questions."""

import httpx
import pytest

from aicomprar.chatbot.filtros import extraer_filtros, filtros_por_reglas
from aicomprar.config import get_config
from aicomprar.eval import preguntas
from aicomprar.proveedores import crear_llm

from .conftest import LLMFalso

cfg = get_config()
VACIO = {"meses": [], "temporada": None, "temas": [], "sentimiento": None, "categoria": None,
         "intencion": "opinion_general"}


@pytest.mark.parametrize("pregunta, meses, temporada, fuera", [
    ("¿Qué opinaron durante el Mes 1?", [1], None, False),
    ("¿Qué pasó en los meses 3 y 4?", [3, 4], None, False),
    ("Resumen de los meses 2, 3 y 5", [2, 3, 5], None, False),
    ("¿Qué pasó del mes 2 al 4?", [2, 3, 4], None, False),
    ("¿Cómo fue el primer mes?", [1], None, False),
    ("Opiniones de noviembre", [5], None, False),
    ("Percepción en la primera temporada", [], 1, False),
    ("Percepción en la temporada 2", [], 2, False),
    ("¿Qué productos tuvieron mayor interés?", [], None, False),       # 'mayor' is not the month 'mayo'
    ("¿Qué opinaron en marzo de 2023?", [], None, True),
    ("¿Y en el mes 9?", [], None, True),
    ("Opiniones de mayo", [], None, True),
    ("Quejas en la tercera temporada", [], None, True),
])
def test_periodo_por_reglas(pregunta, meses, temporada, fuera):
    f, _ = filtros_por_reglas(pregunta, cfg)
    assert (f.meses, f.temporada, f.fuera_de_ventana) == (meses, temporada, fuera)


def test_la_salida_del_llm_se_valida_contra_la_pregunta():
    # The model invents a topic, a category and a wrong month: none is backed by the question.
    inventado = VACIO | {"meses": [5], "temas": ["entrega"], "categoria": "Audio", "sentimiento": "negativo",
                         "intencion": "quejas"}
    f = extraer_filtros("¿De qué se quejaron los clientes durante el mes 2?", LLMFalso(inventado), cfg)
    assert (f.meses, f.temas, f.categoria, f.intencion, f.origen) == ([2], [], None, "quejas", "llm")
    assert f.sentimiento == "negativo"                                  # backed by "quejaron"
    respaldado = VACIO | {"temas": ["entrega"], "categoria": "Audio", "meses": [9, 6]}
    f = extraer_filtros("¿Qué dicen de la entrega de los audífonos?", LLMFalso(respaldado), cfg)
    assert (f.temas, f.categoria, f.meses) == (["entrega"], "Audio", [6])


def test_si_el_llm_falla_se_usan_las_reglas(caplog):
    llm = LLMFalso("esto no es JSON")
    f = extraer_filtros("¿Cuáles fueron las principales quejas sobre la entrega en el mes 5?", llm, cfg)
    assert (f.origen, f.intencion, f.meses, f.temas) == ("reglas", "quejas", [5], ["entrega"])
    assert len(llm.llamadas) == 2 and "fell back to rules" in caplog.text


ESPERADOS = {1: ("opinion_general", [1]), 2: ("opinion_general", [1, 2, 3]), 3: ("ranking_productos", [3, 4]),
             4: ("promociones", []), 5: ("quejas", [5]), 6: ("mejor_valorados", [])}


@pytest.mark.ollama
def test_las_6_preguntas_del_enunciado_con_el_llm_real():
    try:
        httpx.get(cfg.ollama_host, timeout=3)
    except httpx.HTTPError:
        pytest.skip("Ollama not running")
    llm = crear_llm(cfg)
    for numero, pregunta, _ in preguntas(cfg):
        f = extraer_filtros(pregunta, llm, cfg)
        assert f.origen == "llm", pregunta
        assert (f.intencion, f.meses_efectivos(cfg)) == ESPERADOS[numero], pregunta
        assert (f.temas, f.categoria, f.fuera_de_ventana) == ([], None, False), pregunta
        assert f.sentimiento in (None, "negativo" if numero == 5 else None), pregunta
