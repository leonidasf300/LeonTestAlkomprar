"""Sentiment comparison (F09): star mapping, metrics and the stored labels, with a fake classifier."""

from types import SimpleNamespace

import pytest

from aicomprar import db, sentimiento as sen

from .conftest import enriquecer_a_mano, registro


def test_estrellas_a_sentimiento():
    assert [sen.sentimiento_estrellas(r) for r in (1, 2, 3, 4, 5)] == \
        ["negativo", "negativo", "neutro", "positivo", "positivo"]


def test_metricas_exactitud_f1_y_matriz():
    ref = ["positivo", "positivo", "negativo", "neutro"]
    pred = ["positivo", "negativo", "negativo", "positivo"]
    m = sen.metricas(ref, pred)
    assert m.n == 4 and m.exactitud == pytest.approx(0.5)
    assert m.matriz["positivo"]["negativo"] == 1 and m.matriz["neutro"]["positivo"] == 1
    # F1: positivo 0.5, negativo 0.667, neutro 0 -> macro 0.389
    assert m.f1_macro == pytest.approx((0.5 + 2 / 3 + 0) / 3)


class AnalizadorFalso:
    """Predicts from a keyword, like pysentimiento's output objects."""

    def predict(self, textos):
        salida = []
        for t in textos:
            etiqueta = "NEG" if "bad" in t else "NEU" if "ok" in t else "POS"
            salida.append(SimpleNamespace(output=etiqueta, probas={etiqueta: 0.9, "x": 0.1}))
        return salida


@pytest.mark.db
def test_comparar_guarda_etiquetas_y_escribe_informe(conn, tmp_path, monkeypatch):
    monkeypatch.setattr(sen, "INFORME", tmp_path / "comparacion.md")
    regs = [registro(1, rating=5), registro(2, rating=1), registro(3, rating=3), registro(4, rating=5)]
    regs[1] = regs[1].model_copy(update={"texto": "bad product"})
    regs[2] = regs[2].model_copy(update={"texto": "it is ok"})
    db.guardar_registros(conn, regs)
    for n, s in ((1, "positivo"), (2, "negativo"), (3, "positivo")):   # review 4 has no LLM label
        enriquecer_a_mano(conn, f"amazon2023:{n:04d}", s)

    n_est, n_pys, res = sen.comparar(conn, AnalizadorFalso())
    assert (n_est, n_pys) == (3, 3)                       # only reviews with an LLM label take part
    assert res["pysentimiento"].exactitud == pytest.approx(1.0)
    assert res["llm"].exactitud == pytest.approx(2 / 3)
    texto = sen.informe(conn, tmp_path / "comparacion.md") and (tmp_path / "comparacion.md").read_text("utf-8")
    assert "Exactitud" in texto and "Matriz de confusión — LLM" in texto
    assert sen.comparar(conn, AnalizadorFalso())[:2] == (0, 0)   # idempotent: nothing pending the second time
