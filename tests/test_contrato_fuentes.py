"""Contract test: every source must yield valid Registro objects (fields, types, dates in the window)."""

from pathlib import Path

import httpx
import pytest

from aicomprar.config import get_config
from aicomprar.fuentes import FUENTES
from aicomprar.fuentes.amazon2023 import FuenteAmazon2023, categoria_por_titulo, limpiar_texto, mapear_categoria
from aicomprar.fuentes.web_noticias import FuenteWebNoticias
from aicomprar.registro import CANALES, TAXONOMIA, Registro

FIXTURES = Path(__file__).parent / "fixtures"
cfg = get_config()


def _sin_red(monkeypatch):
    """Any request fails like a network outage, and pauses are skipped."""
    def falla(self, *a, **k):
        raise httpx.ConnectError("network disabled in tests")
    monkeypatch.setattr(httpx.Client, "get", falla)
    monkeypatch.setattr("aicomprar.fuentes.web_noticias.time.sleep", lambda s: None)


def _fuente_fixture(nombre: str):
    if nombre == "amazon2023":
        return FuenteAmazon2023(cfg, dir_crudo=FIXTURES / "amazon2023", usar_cache=False)
    if nombre == "web_noticias":
        return FuenteWebNoticias(cfg, dir_cache=FIXTURES / "noticias",
                                 archivo_consultas=FIXTURES / "noticias" / "consultas.yaml")
    raise AssertionError(f"source {nombre} has no contract fixture: add one")


def verificar_contrato(registros: list[Registro], nombre: str) -> None:
    assert registros, "the source yielded no records"
    assert len({r.id for r in registros}) == len(registros), "ids must be unique"
    for r in registros:
        assert isinstance(r, Registro)
        assert r.fuente == nombre and r.id.startswith(f"{nombre}:")
        assert cfg.ventana_inicio <= r.fecha < cfg.ventana_fin
        assert 1 <= r.mes <= cfg.ventana_meses and r.temporada == cfg.temporada_de(r.mes)
        assert r.canal in CANALES and r.categoria in TAXONOMIA
        assert r.texto.strip() and r.idioma in ("en", "es")
        assert len(r.autor_hash) == 16 and "USER" not in r.autor_hash
        assert r.rating is None or 1 <= r.rating <= 5
        Registro.model_validate(r.model_dump())  # round-trips through the schema


@pytest.mark.parametrize("nombre", sorted(FUENTES))
def test_contrato_con_fixtures(nombre, monkeypatch):
    _sin_red(monkeypatch)
    verificar_contrato(list(_fuente_fixture(nombre).registros()), nombre)


@pytest.mark.parametrize("nombre", cfg.data_sources)
def test_contrato_con_datos_reales(nombre, monkeypatch):
    """Active sources over the real local data (skipped on a clean clone without data/)."""
    _sin_red(monkeypatch)
    if nombre == "amazon2023":
        if not (cfg.dir_datos / "raw" / "amazon2023" / "electronics_2022plus.jsonl").exists():
            pytest.skip("data/raw/amazon2023 not downloaded")
        fuente = FuenteAmazon2023(cfg, muestra_por_mes=30)
    else:
        if not any((cfg.dir_datos / "raw" / "noticias").glob("*.xml")):
            pytest.skip("no news cache yet: run `python -m aicomprar recolectar`")
        fuente = FuenteWebNoticias(cfg)
    verificar_contrato(list(fuente.registros()), nombre)


def test_amazon_filtra_ventana_metadata_y_duplicados():
    registros = list(_fuente_fixture("amazon2023").registros())
    assert sorted(r.producto_id for r in registros) == ["P1", "P2", "P3"]
    por_producto = {r.producto_id: r for r in registros}
    assert (por_producto["P1"].mes, por_producto["P1"].temporada) == (1, 1)
    assert (por_producto["P3"].mes, por_producto["P3"].temporada) == (5, 2)
    assert por_producto["P1"].interacciones == 3 and por_producto["P1"].precio == 49.99
    assert por_producto["P3"].precio is None


@pytest.mark.parametrize("ruta, esperada", [
    (["Electronics", "Headphones, Earbuds & Accessories", "Headphones & Earbuds"], "Audio"),
    (["Electronics", "Computers & Accessories", "Laptop Accessories"], "Accesorios"),
    (["Electronics", "Computers & Accessories", "Computers & Tablets", "Laptops"], "Computadores y tablets"),
    (["Electronics", "Television & Video", "Televisions"], "TV y video"),
    (["Electronics", "Television & Video", "Accessories", "Remote Controls"], "Accesorios"),
    (["Electronics", "Camera & Photo", "Video Surveillance"], "Cámaras y seguridad"),
    (["Electronics", "Wearable Technology", "Smartwatches"], "Celulares y wearables"),
    (["Electronics", "Car & Vehicle Electronics", "Car Electronics"], "Otros"),
    ([], "Otros"),
])
def test_mapeo_de_categorias(ruta, esperada):
    assert mapear_categoria(ruta) == esperada


@pytest.mark.parametrize("titulo, esperada", [
    ('Fire HD 8 Tablet (8" HD Display, 16 GB) with Standing Case', "Computadores y tablets"),
    ("All-New Wall Mount for Echo Dot", "Accesorios"),
    ("Amazon Fire TV Stick 4K with Alexa Voice Remote", "TV y video"),
    ("Beats Studio3 Wireless Noise Cancelling Over-Ear Headphones", "Audio"),
    ("2-Year Protection Plan for Fire TV Cube", "Accesorios"),
    ("Apple iPhone SE 3rd Gen, 128GB", "Celulares y wearables"),
    ("Blink Mini compact indoor smart security camera", "Cámaras y seguridad"),
    ("Mystery gadget", "Otros"),
])
def test_categoria_por_titulo_cuando_no_hay_ruta(titulo, esperada):
    assert categoria_por_titulo(titulo) == esperada == mapear_categoria([], titulo)


def test_limpieza_del_texto_de_las_resenas():
    assert limpiar_texto("Great.<br /><br />[[VIDEOID:abc123]] Love  it &amp; more") == "Great. Love it & more"


def test_noticias_deduplica_y_sobrevive_sin_red(monkeypatch):
    _sin_red(monkeypatch)
    fuente = _fuente_fixture("web_noticias")
    registros = list(fuente.registros())
    assert len(registros) == 2  # duplicate title and out-of-window item dropped
    assert fuente.resumen.desde_cache == 1 and fuente.resumen.duplicadas == 1
    assert fuente.resumen.errores == cfg.ventana_meses - 1  # the other months failed without breaking
    assert all(r.canal == "noticia" and r.idioma == "es" and r.rating is None for r in registros)
    assert registros[0].marca == "Diario Ejemplo"
