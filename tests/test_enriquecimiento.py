"""Enrichment: resumable, idempotent, proportional nested sample, flagged failures, Ollama down."""

from dataclasses import replace

import pytest

from aicomprar import db
from aicomprar.config import get_config
from aicomprar.enriquecimiento import SQL_PENDIENTES, enriquecer
from aicomprar.errores import ProveedorError
from aicomprar.proveedores import OllamaLLM
from aicomprar.registro import CANAL_NOTICIA

from .conftest import LLMFalso, registro

SALIDA_OK = {"s": "negativo", "t": ["funcionamiento", "funcionamiento", "calidad"], "p": "ninguna", "r": "Dejó de  funcionar."}


def _cargar_basico(conn):
    regs = [registro(i, mes=1 + i % 6, rating=1 + i % 5) for i in range(6)] + [registro(99, canal=CANAL_NOTICIA)]
    db.guardar_registros(conn, regs)


def test_enriquecimiento_reanudable_y_sin_duplicados(conn):
    _cargar_basico(conn)
    llm = LLMFalso(SALIDA_OK)
    primera = enriquecer(conn, por_mes=None, limite=3, llm=llm)   # "interrupted" after 3 records
    assert (primera.procesados, primera.pendientes) == (3, 4)
    segunda = enriquecer(conn, por_mes=None, llm=llm)             # relaunch: continues where it left off
    assert (segunda.procesados, segunda.pendientes, segunda.fallidos) == (4, 0, 0)
    assert enriquecer(conn, por_mes=None, llm=llm).procesados == 0
    filas = db.consultar(conn, "SELECT * FROM enriquecimiento")
    assert len(filas) == 7 and len(llm.llamadas) == 7
    assert filas[0]["temas"] == ["funcionamiento", "calidad"]          # duplicates removed
    assert filas[0]["promo"] is None and filas[0]["resumen"] == "Dejó de funcionar."


def test_json_invalido_reintenta_y_marca_el_registro(conn, caplog):
    db.guardar_registros(conn, [registro(1)])
    malo = LLMFalso('{"s": "enojado"')
    resumen = enriquecer(conn, por_mes=None, llm=malo)
    assert resumen.fallidos == 1 and len(malo.llamadas) == 3           # 1 attempt + 2 retries
    fila = db.consultar(conn, "SELECT * FROM enriquecimiento")[0]
    assert fila["error"] and fila["sentimiento"] == "neutro" and fila["temas"] == []   # flagged defaults
    assert "default values stored and flagged" in caplog.text
    assert enriquecer(conn, por_mes=None, llm=LLMFalso(SALIDA_OK)).procesados == 0     # not retried by default
    assert enriquecer(conn, por_mes=None, reintentar_fallidos=True, llm=LLMFalso(SALIDA_OK)).procesados == 1
    fila = db.consultar(conn, "SELECT * FROM enriquecimiento")[0]
    assert fila["error"] is None and fila["sentimiento"] == "negativo"


def test_muestra_por_mes_es_proporcional_y_anidada(conn):
    ratings = [1] * 8 + [3] * 4 + [5] * 28                              # 20 % negative, 10 % neutral, 70 % positive
    db.guardar_registros(conn, [registro(i, mes=1, rating=r) for i, r in enumerate(ratings)]
                         + [registro(100 + i, mes=2, rating=5) for i in range(30)])
    def muestra(por_mes):
        ids = [f["id"] for f in db.consultar(conn, SQL_PENDIENTES, {"por_mes": por_mes, "fuentes": None, "reintentar": False})]
        return set(ids)
    diez, veinte = muestra(10), muestra(20)
    assert len(diez) == 20 and len(veinte) == 40                         # exactly N per month
    mes1 = db.consultar(conn, "SELECT rating, count(*) AS n FROM registros WHERE id = ANY(%s) AND mes = 1 GROUP BY 1",
                        (list(diez),))
    assert {f["rating"]: f["n"] for f in mes1} == {1: 2, 3: 1, 5: 7}
    assert diez <= veinte                                                # a larger sample contains the smaller one


def test_ollama_caido_da_un_mensaje_claro():
    llm = OllamaLLM(replace(get_config(), ollama_host="http://127.0.0.1:9"))
    with pytest.raises(ProveedorError, match="No se pudo conectar con Ollama"):
        llm.generar("sistema", "hola")
