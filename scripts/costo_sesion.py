"""Tokens y costo equivalente en dólares de las sesiones de Claude Code de este proyecto.

Lee las transcripciones locales de Claude Code (~/.claude/projects/<proyecto>/*.jsonl,
incluidas las de subagentes) y suma el uso de tokens por modelo. El costo se calcula a
precios de lista de la API de Anthropic: con una suscripción de Claude no es lo que se
paga, sino lo que habría costado la misma construcción por API.

Uso:
    python scripts/costo_sesion.py                        # todos los modelos
    python scripts/costo_sesion.py --modelo fable         # solo la construcción con Fable
    python scripts/costo_sesion.py --desde 2026-12-19T18:00 --salida docs/resultados/costo_construccion.md
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

# USD por millón de tokens, precios de lista de la API (fuente: documentación de Anthropic,
# revisada el 2026-12-19). Escritura en caché: 1,25x la entrada (TTL 5 min) y 2x (TTL 1 h).
PRECIOS = {
    "claude-fable-5-2": {"entrada": 8.00, "salida": 40.00, "lectura_cache": 0.20},
    "claude-opus-5-5": {"entrada": 4.00, "salida": 20.00, "lectura_cache": 0.20},
    "claude-sonnet-5-5": {"entrada": 2.00, "salida": 10.00, "lectura_cache": 0.10},
    "claude-haiku-5-5": {"entrada": 0.10, "salida": 0.50, "lectura_cache": 0.01},
}
CAMPOS = ("entrada", "escritura_5m", "escritura_1h", "lectura_cache", "salida")


def carpeta_por_defecto() -> Path:
    raiz = Path(__file__).resolve().parents[1]
    nombre = str(raiz).replace(":", "-").replace("\\", "-").replace("/", "-")
    return Path.home() / ".claude" / "projects" / nombre


def precio(modelo: str) -> dict | None:
    for clave, valores in PRECIOS.items():
        if modelo.startswith(clave):
            return valores
    return None


def costo(modelo: str, t: dict) -> float | None:
    p = precio(modelo)
    if p is None:
        return None
    return (
        t["entrada"] * p["entrada"]
        + t["escritura_5m"] * p["entrada"] * 1.25
        + t["escritura_1h"] * p["entrada"] * 2.0
        + t["lectura_cache"] * p["lectura_cache"]
        + t["salida"] * p["salida"]
    ) / 1_000_000


def leer_uso(carpeta: Path, filtro_modelo: str | None, desde: datetime | None) -> tuple[dict, dict]:
    # Una misma respuesta aparece en varias líneas (una por bloque); se cuenta una vez por id.
    por_mensaje: dict[str, tuple[str, dict]] = {}
    sesiones: dict[str, set] = defaultdict(set)
    for archivo in carpeta.rglob("*.jsonl"):
        with archivo.open(encoding="utf-8", errors="replace") as f:
            for linea in f:
                try:
                    o = json.loads(linea)
                except json.JSONDecodeError:
                    continue
                m = o.get("message")
                if not isinstance(m, dict) or not isinstance(m.get("usage"), dict):
                    continue
                modelo = m.get("model") or "desconocido"
                if modelo.startswith("<") or (filtro_modelo and filtro_modelo not in modelo):
                    continue
                if desde and o.get("timestamp"):
                    ts = datetime.fromisoformat(o["timestamp"].replace("Z", "+00:00"))
                    if ts < desde:
                        continue
                u = m["usage"]
                cc = u.get("cache_creation") or {}
                escritura_total = u.get("cache_creation_input_tokens") or 0
                e1h = cc.get("ephemeral_1h_input_tokens") or 0
                t = {
                    "entrada": u.get("input_tokens") or 0,
                    "escritura_1h": e1h,
                    "escritura_5m": cc.get("ephemeral_5m_input_tokens", escritura_total - e1h) or 0,
                    "lectura_cache": u.get("cache_read_input_tokens") or 0,
                    "salida": u.get("output_tokens") or 0,
                }
                clave = m.get("id") or o.get("requestId") or o.get("uuid")
                previo = por_mensaje.get(clave)
                if previo is None or t["salida"] >= previo[1]["salida"]:
                    por_mensaje[clave] = (modelo, t)
                sesiones[modelo].add(o.get("sessionId"))
    totales: dict[str, dict] = defaultdict(lambda: dict.fromkeys(CAMPOS, 0) | {"llamadas": 0})
    for modelo, t in por_mensaje.values():
        for c in CAMPOS:
            totales[modelo][c] += t[c]
        totales[modelo]["llamadas"] += 1
    return totales, sesiones


def a_markdown(totales: dict, sesiones: dict, filtro: str | None, desde: datetime | None) -> str:
    fmt = lambda n: f"{n:,}".replace(",", ".")
    filas = [
        "| Modelo | Sesiones | Llamadas | Entrada | Escritura caché | Lectura caché | Salida | Costo API (USD) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    total_usd = 0.0
    for modelo, t in sorted(totales.items()):
        usd = costo(modelo, t)
        total_usd += usd or 0
        filas.append(
            f"| {modelo} | {len(sesiones[modelo])} | {fmt(t['llamadas'])} | {fmt(t['entrada'])} "
            f"| {fmt(t['escritura_5m'] + t['escritura_1h'])} | {fmt(t['lectura_cache'])} | {fmt(t['salida'])} "
            f"| {'sin precio' if usd is None else f'{usd:,.2f}'} |"
        )
    filas.append(f"| **Total** | | | | | | | **{total_usd:,.2f}** |")
    alcance = []
    if filtro:
        alcance.append(f"modelo que contiene `{filtro}`")
    if desde:
        alcance.append(f"desde {desde.isoformat()}")
    encabezado = [
        "# Costo de construcción con Claude",
        "",
        f"Generado el {datetime.now().strftime('%Y-%m-%d %H:%M')} con `python scripts/costo_sesion.py`"
        + (f" ({', '.join(alcance)})." if alcance else "."),
        "",
        "Costo equivalente a precios de lista de la API de Anthropic (USD por millón de tokens: "
        "Fable 5.2 $8 entrada / $40 salida / $0,20 lectura de caché; Opus 5.5 $4 / $20 / $0,20; "
        "escritura de caché 1,25x la entrada con TTL de 5 min y 2x con TTL de 1 h). "
        "Con una suscripción de Claude este monto no se cobra: es la referencia de lo que costaría por API.",
        "",
        "Los modelos locales de Ollama (enriquecimiento, embeddings y chatbot) no tienen costo por token.",
        "",
    ]
    return "\n".join(encabezado + filas) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=carpeta_por_defecto(), help="carpeta de transcripciones")
    ap.add_argument("--modelo", help="solo modelos cuyo id contiene este texto (p. ej. fable)")
    ap.add_argument("--desde", help="solo uso a partir de esta fecha y hora ISO (hora local si no tiene zona)")
    ap.add_argument("--salida", type=Path, help="guardar el resultado en este archivo .md")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    if not args.dir.is_dir():
        print(f"No encuentro las transcripciones en {args.dir}. Usa --dir.", file=sys.stderr)
        return 1
    desde = None
    if args.desde:
        desde = datetime.fromisoformat(args.desde)
        if desde.tzinfo is None:
            desde = desde.astimezone()
        desde = desde.astimezone(timezone.utc)

    totales, sesiones = leer_uso(args.dir, args.modelo, desde)
    if not totales:
        print("No hay uso registrado con esos filtros.", file=sys.stderr)
        return 1
    md = a_markdown(totales, sesiones, args.modelo, desde)
    print(md)
    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(md, encoding="utf-8")
        print(f"Guardado en {args.salida}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
