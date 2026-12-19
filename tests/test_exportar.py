"""Export of the processed base (F21)."""

import csv

import pytest

from aicomprar import db, exportar

from .conftest import enriquecer_a_mano, registro


@pytest.mark.db
def test_exporta_todas_las_filas_con_etiquetas(conn, tmp_path):
    db.guardar_registros(conn, [registro(1, texto="Ótimo, ñandú"), registro(2, rating=1)])
    enriquecer_a_mano(conn, "amazon2023:0001", "positivo", ["calidad", "precio u oferta"], "Black Friday")
    destino = tmp_path / "base.csv"
    assert exportar.exportar(conn, destino) == 2
    with destino.open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    assert len(filas) == 2
    assert {"fecha", "fuente", "texto", "sentimiento_llm", "temas_llm", "promo_llm"} <= set(filas[0])
    uno = next(f for f in filas if f["id"] == "amazon2023:0001")
    assert uno["texto"] == "Ótimo, ñandú" and uno["temas_llm"] == "calidad; precio u oferta"
    assert next(f for f in filas if f["id"] == "amazon2023:0002")["sentimiento_llm"] == ""
