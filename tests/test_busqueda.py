"""Embeddings and similarity search with filters."""

from aicomprar import db
from aicomprar.busqueda import FiltrosBusqueda, buscar, indexar
from aicomprar.registro import CANAL_NOTICIA

from .conftest import EmbeddingsFalsos, enriquecer_a_mano, registro


def _base(conn):
    regs = [
        registro(1, mes=1, categoria="Audio", texto="great sound quality headphones"),
        registro(2, mes=2, categoria="Audio", texto="terrible sound quality, stopped working"),
        registro(3, mes=2, categoria="Accesorios", texto="cable too short"),
        registro(4, mes=5, categoria="TV y video", texto="sound quality of this tv is fine"),
        registro(5, mes=5, canal=CANAL_NOTICIA, texto="descuentos de black friday en sonido"),
    ]
    db.guardar_registros(conn, regs)
    enriquecer_a_mano(conn, regs[0].id, "positivo", ["calidad"])
    enriquecer_a_mano(conn, regs[1].id, "negativo", ["funcionamiento"])
    return EmbeddingsFalsos()


def test_indexar_es_idempotente(conn):
    emb = _base(conn)
    assert indexar(conn, embeddings=emb) == 5
    assert indexar(conn, embeddings=emb) == 0
    assert db.consultar(conn, "SELECT count(*) AS n FROM embeddings")[0]["n"] == 5


def test_busqueda_devuelve_similares_y_respeta_filtros(conn):
    emb = _base(conn)
    indexar(conn, embeddings=emb)
    q = "sound quality"
    todos = buscar(conn, q, k=5, embeddings=emb)
    assert len(todos) == 5 and {todos[0]["id"], todos[1]["id"], todos[2]["id"]} == {"amazon2023:0001", "amazon2023:0002", "amazon2023:0004"}
    assert todos[0]["similitud"] >= todos[-1]["similitud"]
    assert [r["id"] for r in buscar(conn, q, FiltrosBusqueda(meses=[2]), embeddings=emb)] == ["amazon2023:0002", "amazon2023:0003"]
    assert {r["mes"] for r in buscar(conn, q, FiltrosBusqueda(temporada=2), embeddings=emb)} == {5}
    assert [r["id"] for r in buscar(conn, q, FiltrosBusqueda(sentimiento="negativo"), embeddings=emb)] == ["amazon2023:0002"]
    assert {r["categoria"] for r in buscar(conn, q, FiltrosBusqueda(categoria="Audio"), embeddings=emb)} == {"Audio"}
    assert [r["id"] for r in buscar(conn, q, FiltrosBusqueda(fuente="web_noticias"), embeddings=emb)] == ["web_noticias:0005"]
    assert buscar(conn, q, FiltrosBusqueda(meses=[3]), embeddings=emb) == []
