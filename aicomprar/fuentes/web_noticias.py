"""web_noticias source: our own Google News RSS collector (industry campaigns and promotions).

Only RSS fields are stored (title, date, outlet, link, description); article bodies are never
downloaded. Polite by design: identifiable User-Agent, >= 2 s between requests, local cache
(data/raw/noticias) so a second run makes no requests, and network errors never break the ingest.
"""

from __future__ import annotations

import html
import logging
import re
import time
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Iterator
from urllib.parse import quote_plus

import httpx
import yaml

from ..config import RAIZ, Config
from ..errores import DatosError
from ..registro import CANAL_NOTICIA, Registro, hash_corto

log = logging.getLogger(__name__)

URL_RSS = "https://news.google.com/rss/search?q={q}&hl=es-419&gl=CO&ceid=CO:es-419"
USER_AGENT = "AIComprarPOC/0.1 (prueba tecnica; recolector RSS de bajo volumen)"
PAUSA_MINIMA_S = 2.0
ARCHIVO_CONSULTAS = RAIZ / "config" / "consultas_noticias.yaml"


@dataclass
class ResumenRecoleccion:
    peticiones: int = 0
    desde_cache: int = 0
    errores: int = 0
    noticias: int = 0
    duplicadas: int = 0
    fuera_de_ventana: int = 0


def _slug(texto: str) -> str:
    plano = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", plano).strip("_")


def _limpiar_html(texto: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(texto or "")))).strip()


class FuenteWebNoticias:
    nombre = "web_noticias"

    def __init__(self, cfg: Config, dir_cache: Path | None = None, archivo_consultas: Path | None = None,
                 pausa_s: float = PAUSA_MINIMA_S):
        self.cfg = cfg
        self.dir_cache = dir_cache or cfg.dir_datos / "raw" / "noticias"
        self.pausa_s = max(pausa_s, PAUSA_MINIMA_S)
        self.resumen = ResumenRecoleccion()
        self._limitado = False  # set when the server answers 429: no more requests in this run
        ruta = archivo_consultas or ARCHIVO_CONSULTAS
        try:
            conf = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError) as e:
            raise DatosError(f"No se pudo leer el archivo de consultas de noticias {ruta}: {e}") from e
        self.consultas: list[str] = conf.get("consultas") or []
        self.max_por_consulta: int = int(conf.get("max_por_consulta", 8))
        if not self.consultas:
            raise DatosError(f"{ruta} no define ninguna consulta en la clave 'consultas'.")

    # --- collection ----------------------------------------------------------------
    def _descargar(self, consulta: str, mes: int, cliente: httpx.Client) -> str | None:
        """RSS XML for one query and window month: from cache when present, else one polite request."""
        desde, hasta = self.cfg.inicio_mes(mes), self.cfg.inicio_mes(mes + 1)
        archivo = self.dir_cache / f"{desde:%Y-%m}_{_slug(consulta)}.xml"
        if archivo.exists():
            self.resumen.desde_cache += 1
            return archivo.read_text(encoding="utf-8")
        if self._limitado:
            self.resumen.errores += 1
            return None
        q = quote_plus(f"{consulta} after:{desde:%Y-%m-%d} before:{hasta:%Y-%m-%d}")
        if self.resumen.peticiones:
            time.sleep(self.pausa_s)
        self.resumen.peticiones += 1
        try:
            resp = cliente.get(URL_RSS.format(q=q))
            resp.raise_for_status()
        except httpx.HTTPError as e:
            self.resumen.errores += 1
            if isinstance(e, httpx.HTTPStatusError) and e.response.status_code == 429:
                self._limitado = True
                log.warning("web_noticias: the server asked to slow down (429). No more requests in this "
                            "run; relaunch later to fetch what is missing (cached results are kept).")
            log.warning("web_noticias: request failed for %r (%s): %s", consulta, f"{desde:%Y-%m}", e)
            return None
        self.dir_cache.mkdir(parents=True, exist_ok=True)
        archivo.write_text(resp.text, encoding="utf-8")
        return resp.text

    def _parsear(self, xml: str, consulta: str) -> Iterator[Registro]:
        try:
            items = ET.fromstring(xml).iter("item")
        except ET.ParseError as e:
            self.resumen.errores += 1
            log.warning("web_noticias: invalid RSS for %r: %s", consulta, e)
            return
        for item in items:
            titulo = _limpiar_html(item.findtext("title") or "")
            enlace = (item.findtext("link") or "").strip()
            medio = _limpiar_html(item.findtext("source") or "") or "medio desconocido"
            try:
                fecha = parsedate_to_datetime(item.findtext("pubDate") or "")
            except (TypeError, ValueError):
                continue
            if not titulo or not enlace or self.cfg.mes_de(fecha) is None:
                self.resumen.fuera_de_ventana += 1  # Google's after:/before: operators are approximate
                continue
            descripcion = _limpiar_html(item.findtext("description") or "")
            yield Registro(
                id=f"{self.nombre}:{hash_corto(enlace)}",
                fuente=self.nombre,
                fecha=fecha,
                canal=CANAL_NOTICIA,
                url=enlace,
                autor_hash=hash_corto(self.nombre, medio),
                titulo=titulo,
                texto=descripcion or titulo,
                idioma="es",
                marca=medio,                      # the outlet, shown as the source of the citation
                categoria_origen=consulta,
                categoria="Otros",
            )

    def registros(self) -> Iterator[Registro]:
        """Collect (cache-aware) every query for every window month and yield deduplicated news."""
        self.resumen = ResumenRecoleccion()
        self._limitado = False
        enlaces: set[str] = set()
        titulos: set[str] = set()
        with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=20, follow_redirects=True) as cliente:
            for mes in range(1, self.cfg.ventana_meses + 1):
                for consulta in self.consultas:
                    xml = self._descargar(consulta, mes, cliente)
                    if xml is None:
                        continue
                    aceptadas = 0
                    for reg in self._parsear(xml, consulta):
                        if aceptadas >= self.max_por_consulta:
                            break
                        clave_titulo = _slug(reg.titulo)
                        if reg.url in enlaces or clave_titulo in titulos:
                            self.resumen.duplicadas += 1
                            continue
                        enlaces.add(reg.url)
                        titulos.add(clave_titulo)
                        aceptadas += 1
                        self.resumen.noticias += 1
                        yield reg
