"""amazon2023 source: Amazon Reviews 2023 (Electronics) reviews joined with product metadata.

Reads the files already downloaded in data/raw/amazon2023 (the download is partial, a documented
limitation), keeps the analysis window and only reviews with metadata, maps Amazon categories to an
Alkomprar-style taxonomy and draws a sample stratified by month and category.
"""

from __future__ import annotations

import hashlib
import html
import json
import logging
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from ..config import Config
from ..errores import DatosError
from ..registro import CANAL_RESENA, Registro, hash_corto

log = logging.getLogger(__name__)

ARCHIVO_RESENAS = "electronics_2022plus.jsonl"
ARCHIVO_METADATA = "meta_Electronics.jsonl"
MIN_CARACTERES = 20          # shorter reviews carry no analyzable opinion
PISO_CATEGORIA = 0.03       # floor per category: 3 % of the monthly sample, so small ones stay represented

# Amazon paths look like ["Electronics", <domain>, <detail>, ...]. Accessories are detected first
# (by domain or by a keyword in the detail levels) so "Laptop Accessories" is not counted as a computer.
DOMINIOS_ACCESORIO = ("accessories & supplies", "power accessories", "household batteries")
CLAVES_ACCESORIO = ("accessor", "cable", "adapter", "charger", "mount", "remote control", "case",
                    "cover", "sleeve", "bag", "earpad", "cord", "batter", "surge", "power",
                    "screen protector", "stylus", "replacement")
DOMINIOS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Cámaras y seguridad", ("camera & photo", "security & surveillance")),
    ("Celulares y wearables", ("wearable technology", "cell phone")),
    ("Audio", ("headphones", "portable audio", "home audio")),
    ("TV y video", ("television & video", "video projector")),
    ("Computadores y tablets", ("ebook reader",)),
)
CLAVES_COMPUTADOR = ("computers & tablets", "monitors", "laptops", "desktops", "tablets")


# About 10 % of the products have no category path (mostly Amazon and Apple devices): they are mapped
# by the product title. The keyword that appears first decides, because titles lead with the product
# type ("Fire HD 8 Tablet ... with case" is a tablet, "Case for Fire HD 8 Tablet" is an accessory).
CLAVES_TITULO: tuple[tuple[str, str], ...] = (
    ("Accesorios", "case|cover|sleeve|protection plan|charger|cable|adapter|mount|stand|screen protector|remote|"
                   "replacement|band|strap|dock|hub|keyboard|mouse|stylus|pencil|ink|cartridge|antenna|controller"),
    ("Computadores y tablets", "tablet|ipad|kindle|laptop|macbook|chromebook|notebook|monitor|desktop|imac"),
    ("TV y video", "tv|television|streaming|projector"),
    ("Audio", "echo|headphone|earbud|airpods|speaker|sound ?bar|headset|beats"),
    ("Celulares y wearables", "watch|iphone|phone|smartphone|fitness tracker"),
    ("Cámaras y seguridad", "camera|doorbell|security|blink"),
)


def categoria_por_titulo(titulo: str) -> str:
    """Taxonomy category from a product title, for products without an Amazon category path."""
    hallazgos = [(m.start(), categoria) for categoria, patron in CLAVES_TITULO
                 if (m := re.search(rf"\b(?:{patron})s?\b", titulo.lower()))]
    return min(hallazgos)[1] if hallazgos else "Otros"


def limpiar_texto(texto: str | None) -> str:
    """Drop HTML line breaks and the media placeholders Amazon leaves in the raw review text."""
    texto = re.sub(r"\[\[(?:VIDEOID|ASIN):[^\]]*\]\]|<br\s*/?>", " ", texto or "")
    return html.unescape(re.sub(r"\s+", " ", texto)).strip()


def mapear_categoria(ruta: list[str], titulo: str = "") -> str:
    """Map an Amazon category path to the Alkomprar-style taxonomy ('Otros' when nothing matches).

    Without a path, the product title decides.
    """
    niveles = [n.lower() for n in ruta]
    if niveles and niveles[0] == "electronics":
        niveles = niveles[1:]
    if not niveles:
        return categoria_por_titulo(titulo)
    dominio, detalle = niveles[0], " > ".join(niveles[1:])
    if dominio.startswith(DOMINIOS_ACCESORIO) or any(clave in detalle for clave in CLAVES_ACCESORIO):
        return "Accesorios"
    if "home theater" in detalle:
        return "TV y video"
    for categoria, dominios in DOMINIOS:
        if dominio.startswith(dominios):
            return categoria
    if dominio == "computers & accessories":
        # Storage, components, networking and peripherals are accessories in a retail catalog.
        return "Computadores y tablets" if any(c in detalle for c in CLAVES_COMPUTADOR) else "Accesorios"
    return "Otros"


class FuenteAmazon2023:
    nombre = "amazon2023"

    def __init__(self, cfg: Config, dir_crudo: Path | None = None, muestra_por_mes: int | None = None,
                 usar_cache: bool = True):
        self.cfg = cfg
        self.dir_crudo = dir_crudo or cfg.dir_datos / "raw" / "amazon2023"
        self.muestra_por_mes = cfg.muestra_por_mes if muestra_por_mes is None else muestra_por_mes
        self.cache_meta = cfg.dir_datos / "processed" / "amazon2023_meta_ventana.jsonl" if usar_cache else None

    # --- reading -------------------------------------------------------------------
    def _leer_resenas(self) -> list[dict]:
        ruta = self.dir_crudo / ARCHIVO_RESENAS
        if not ruta.exists():
            raise DatosError(f"No se encontró {ruta}. Descargue Amazon Reviews 2023 (Electronics) en esa carpeta.")
        ini = int(self.cfg.ventana_inicio.timestamp() * 1000)
        fin = int(self.cfg.ventana_fin.timestamp() * 1000)
        vistos: set[tuple] = set()
        resenas, invalidas = [], 0
        with ruta.open("rb") as f:
            for linea in f:
                try:
                    r = json.loads(linea)
                    ts = int(r["timestamp"])
                except (ValueError, KeyError, TypeError):
                    invalidas += 1
                    continue
                if not (ini <= ts < fin):
                    continue
                r["title"], r["text"] = limpiar_texto(r.get("title")), limpiar_texto(r.get("text"))
                if len(r["title"]) + len(r["text"]) < MIN_CARACTERES:
                    continue
                clave = (r.get("user_id"), r.get("asin"), ts)
                if clave in vistos:  # the dataset contains exact duplicates
                    continue
                vistos.add(clave)
                resenas.append(r)
        if invalidas:
            log.warning("amazon2023: %d review lines skipped (invalid JSON or no timestamp)", invalidas)
        return resenas

    def _leer_metadata(self, productos: set[str]) -> dict[str, dict]:
        """Metadata of the reviewed products. The 1 GB file is scanned once and cached trimmed."""
        if self.cache_meta and self.cache_meta.exists():
            with self.cache_meta.open(encoding="utf-8") as f:
                return {m["parent_asin"]: m for m in map(json.loads, f)}
        ruta = self.dir_crudo / ARCHIVO_METADATA
        if not ruta.exists():
            raise DatosError(f"No se encontró {ruta}. Descargue la metadata de Electronics en esa carpeta.")
        meta: dict[str, dict] = {}
        with ruta.open("rb") as f:
            for linea in f:
                try:
                    m = json.loads(linea)
                except ValueError:
                    continue  # the partial download leaves a truncated last line
                pid = m.get("parent_asin")
                if pid in productos:
                    meta[pid] = {"parent_asin": pid, "title": m.get("title"), "store": m.get("store"),
                                 "price": m.get("price"), "categories": m.get("categories") or [],
                                 "main_category": m.get("main_category")}
        if self.cache_meta:
            self.cache_meta.parent.mkdir(parents=True, exist_ok=True)
            with self.cache_meta.open("w", encoding="utf-8") as f:
                for m in meta.values():
                    f.write(json.dumps(m, ensure_ascii=False) + "\n")
        return meta

    # --- mapping -------------------------------------------------------------------
    def _a_registro(self, r: dict, m: dict) -> Registro:
        fecha = datetime.fromtimestamp(r["timestamp"] / 1000, timezone.utc)
        ruta = m.get("categories") or []
        try:
            precio = float(m["price"]) if m.get("price") not in (None, "", "None") else None
        except (TypeError, ValueError):
            precio = None
        return Registro(
            id=f"{self.nombre}:{hash_corto(str(r.get('user_id')), str(r.get('asin')), str(r['timestamp']))}",
            fuente=self.nombre,
            fecha=fecha,
            canal=CANAL_RESENA,
            url=f"https://www.amazon.com/dp/{r['parent_asin']}",
            autor_hash=hash_corto(self.nombre, str(r.get("user_id"))),
            titulo=r["title"],
            texto=r["text"] or r["title"],
            idioma="en",
            rating=int(r["rating"]) if r.get("rating") else None,
            interacciones=int(r.get("helpful_vote") or 0),
            compra_verificada=r.get("verified_purchase"),
            producto_id=r["parent_asin"],
            producto_titulo=(m.get("title") or "").strip() or None,
            marca=(m.get("store") or "").strip() or None,
            precio=precio,
            categoria_origen=" > ".join(ruta) or (m.get("main_category") or "Sin categoría"),
            categoria=mapear_categoria(ruta, m.get("title") or ""),
        )

    # --- sampling ------------------------------------------------------------------
    def _muestrear(self, registros: list[Registro]) -> list[Registro]:
        """Stratified by month and category: proportional quotas with a floor per category.

        Selection inside each stratum follows a hash of the id, so it is deterministic and a larger
        sample always contains the smaller one.
        """
        if self.muestra_por_mes <= 0:
            return registros
        por_mes: dict[int, dict[str, list[Registro]]] = defaultdict(lambda: defaultdict(list))
        for reg in registros:
            por_mes[reg.mes][reg.categoria].append(reg)
        muestra: list[Registro] = []
        for mes in sorted(por_mes):
            grupos = por_mes[mes]
            total = sum(len(g) for g in grupos.values())
            objetivo = min(self.muestra_por_mes, total)
            piso = max(1, round(objetivo * PISO_CATEGORIA))
            cuotas = {c: min(len(g), max(piso, round(objetivo * len(g) / total)))
                      for c, g in grupos.items()}
            while sum(cuotas.values()) > objetivo:  # floors may overshoot: trim the largest stratum
                cuotas[max(cuotas, key=cuotas.get)] -= 1
            while sum(cuotas.values()) < objetivo:  # rounding may undershoot: grow where data remains
                cuotas[max((c for c in cuotas if cuotas[c] < len(grupos[c])),
                           key=lambda c: len(grupos[c]) - cuotas[c])] += 1
            for categoria, grupo in grupos.items():
                grupo.sort(key=lambda reg: hashlib.md5(reg.id.encode()).hexdigest())
                muestra.extend(grupo[:cuotas[categoria]])
        return muestra

    def registros(self) -> Iterator[Registro]:
        resenas = self._leer_resenas()
        meta = self._leer_metadata({r["parent_asin"] for r in resenas})
        con_meta = [self._a_registro(r, meta[r["parent_asin"]]) for r in resenas if r.get("parent_asin") in meta]
        log.info("amazon2023: %d reviews in the window, %d with metadata", len(resenas), len(con_meta))
        yield from self._muestrear(con_meta)
