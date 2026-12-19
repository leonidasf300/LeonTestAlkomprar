"""Evaluation of the 6 assignment questions ("Earth ≈ 365 days").

Asks the chatbot each question with no human intervention, computes the ground truth with SQL
queries written here (independent of the chatbot's own statistics module) over whatever records are
enriched at the time, prints a PASS/FAIL table, saves docs/resultados/evaluacion_6_preguntas.md and
exits with code 0 only if all 6 pass.  Usage: python -m aicomprar.eval
"""

from __future__ import annotations

import logging
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import psycopg

from . import db
from .chatbot import Respuesta, responder
from .chatbot.filtros import normalizar
from .config import RAIZ, Config, get_config
from .errores import ErrorApp

log = logging.getLogger(__name__)
SALIDA = RAIZ / "docs" / "resultados" / "evaluacion_6_preguntas.md"
TOLERANCIA_PP = 5
MIN_RESENAS_CON_PROMO = 30   # fewer customer reviews mentioning promotions = scarce data
ENRIQUECIDAS = ("FROM registros r JOIN enriquecimiento e ON e.registro_id = r.id AND e.metodo = 'llm' "
                "AND e.error IS NULL")
RESENA = "r.canal = 'reseña_producto'"
Chequeo = tuple[bool, str]


@dataclass
class Resultado:
    numero: int
    pregunta: str
    chequeos: list[Chequeo] = field(default_factory=list)
    verdad: str = ""
    respuesta: Respuesta | None = None
    segundos: float = 0.0

    @property
    def pasa(self) -> bool:
        return bool(self.chequeos) and all(ok for ok, _ in self.chequeos)


# --- helpers ------------------------------------------------------------------------------
def es_espanol(texto: str) -> bool:
    """Stop-word heuristic: clearly more Spanish than English function words."""
    palabras = re.findall(r"[a-záéíóúñü]+", texto.lower())
    es = sum(p in {"el", "la", "los", "las", "de", "que", "en", "y", "con", "por", "para", "una", "se", "del",
                   "más", "fue", "son", "reseñas", "clientes", "según"} for p in palabras)
    en = sum(p in {"the", "and", "of", "to", "is", "was", "with", "for", "this", "that", "it", "customers",
                   "reviews", "were"} for p in palabras)
    return es >= 5 and es > 3 * en


def porcentajes_declarados(texto: str) -> dict[str, list[float]]:
    """Percentages the answer attaches to each sentiment, e.g. '65% positivo' or 'negativas (25 %)'."""
    plano = normalizar(texto)
    hallados: dict[str, list[float]] = {"positivo": [], "neutro": [], "negativo": []}
    raices = {"positiv": "positivo", "neutr": "neutro", "negativ": "negativo"}
    num = r"(\d+(?:[.,]\d+)?)\s*%"
    for m in re.finditer(num + r"(?:\s+\w+){0,4}?\s+(positiv|neutr|negativ)", plano):
        hallados[raices[m.group(2)]].append(float(m.group(1).replace(",", ".")))
    for m in re.finditer(r"(positiv|neutr|negativ)\w*(?:\s+\w+){0,4}?[\s:(]+" + num, plano):
        hallados[raices[m.group(1)]].append(float(m.group(2).replace(",", ".")))
    return hallados


def menciona(texto: str, nombre: str) -> bool:
    return normalizar(nombre) in normalizar(texto)


def citas_en_base(conn: psycopg.Connection, r: Respuesta) -> list[dict]:
    """The cited records as they are in the database (with their LLM sentiment)."""
    return db.consultar(conn, """
        SELECT r.id, r.fecha, r.mes, r.canal, r.fuente, e.sentimiento
        FROM registros r LEFT JOIN enriquecimiento e ON e.registro_id = r.id AND e.metodo = 'llm' AND e.error IS NULL
        WHERE r.id = ANY(%s)""", ([c.id for c in r.citas],))


def chequeos_comunes(r: Respuesta, citadas: list[dict]) -> list[Chequeo]:
    existentes = {c["id"] for c in citadas}
    faltantes = [c.id for c in r.citas if c.id not in existentes]
    return [(es_espanol(r.texto), "respuesta en español"),
            (len(r.citas) >= 2, f"al menos 2 citas (tiene {len(r.citas)})"),
            (not faltantes, "todas las citas existen en la base" + (f" (faltan {faltantes})" if faltantes else ""))]


def distribucion(conn: psycopg.Connection, meses: list[int]) -> dict[str, float]:
    filas = db.consultar(conn, f"""
        SELECT e.sentimiento, 100.0 * count(*) / sum(count(*)) OVER () AS pct {ENRIQUECIDAS}
        WHERE {RESENA} AND r.mes = ANY(%s) GROUP BY e.sentimiento""", (meses,))
    return {"positivo": 0.0, "neutro": 0.0, "negativo": 0.0} | {f["sentimiento"]: float(f["pct"]) for f in filas}


def citas_en_meses(citadas: list[dict], meses: list[int], cfg: Config) -> Chequeo:
    fuera = [f"{c['id']} ({c['fecha']:%Y-%m-%d})" for c in citadas if c["mes"] not in meses]
    rango = f"{cfg.nombre_mes(meses[0])}" + (f" a {cfg.nombre_mes(meses[-1])}" if len(meses) > 1 else "")
    return (not fuera, f"todas las citas son de {rango}" + (f" (fuera: {fuera})" if fuera else ""))


# --- one check per question -----------------------------------------------------------------
def q1(conn, r, citadas, cfg) -> tuple[str, list[Chequeo]]:
    verdad = distribucion(conn, [1])
    dichos = porcentajes_declarados(r.texto)
    chequeos = [citas_en_meses(citadas, [1], cfg)]
    for s, pct in verdad.items():
        ok = any(abs(p - pct) <= TOLERANCIA_PP for p in dichos[s])
        chequeos.append((ok, f"{s}: SQL {pct:.1f}%, respuesta {dichos[s] or 'no lo dice'} (±{TOLERANCIA_PP} pp)"))
    return "sentimiento de julio: " + ", ".join(f"{s} {p:.1f}%" for s, p in verdad.items()), chequeos


def q2(conn, r, citadas, cfg) -> tuple[str, list[Chequeo]]:
    verdad = distribucion(conn, [1, 2, 3])
    predominante = max(verdad, key=verdad.get)
    dichos = {s: max(p) for s, p in porcentajes_declarados(r.texto).items() if p}
    raiz = normalizar(predominante)[:-1]
    ok = (max(dichos, key=dichos.get) == predominante if dichos else False) or bool(
        re.search(rf"(predomin|mayoria|mayoritari)[^.]{{0,80}}{raiz}", normalizar(r.texto)))
    return (f"sentimiento predominante de la temporada 1: {predominante} ({verdad[predominante]:.1f}%)",
            [citas_en_meses(citadas, [1, 2, 3], cfg), (ok, f"reporta que predomina el sentimiento {predominante}")])


def q3(conn, r, citadas, cfg) -> tuple[str, list[Chequeo]]:
    base = f"FROM registros r WHERE {RESENA} AND r.mes IN (3, 4)"
    por_resenas = [f["categoria"] for f in db.consultar(
        conn, f"SELECT r.categoria, count(*) AS n {base} GROUP BY 1 ORDER BY n DESC, 1 LIMIT 3")]
    por_votos = [f["categoria"] for f in db.consultar(
        conn, f"SELECT r.categoria, sum(r.interacciones) AS v {base} GROUP BY 1 ORDER BY v DESC, 1 LIMIT 3")]
    productos = [f["producto_titulo"] for f in db.consultar(conn, f"""
        SELECT r.producto_titulo, sum(r.interacciones) AS v, count(*) AS n {base} AND r.producto_titulo IS NOT NULL
        GROUP BY r.producto_id, r.producto_titulo ORDER BY v DESC, n DESC, 1 LIMIT 3""")]
    aciertos = {"categorías por reseñas": sum(menciona(r.texto, c) for c in por_resenas),
                "categorías por votos": sum(menciona(r.texto, c) for c in por_votos),
                "productos por votos": sum(menciona(r.texto, p[:25]) for p in productos)}
    return (f"top 3 por reseñas: {por_resenas}; top 3 por votos de utilidad: {por_votos}; "
            f"top 3 productos: {[p[:40] for p in productos]}",
            [(max(aciertos.values()) >= 2, f"nombra al menos 2 del top 3 (aciertos: {aciertos})")])


def q4(conn, r, citadas, cfg) -> tuple[str, list[Chequeo]]:
    top = [f["promo"] for f in db.consultar(conn, f"""
        SELECT e.promo, count(*) AS n {ENRIQUECIDAS} WHERE e.promo IS NOT NULL
        GROUP BY e.promo ORDER BY n DESC, e.promo LIMIT 3""")]
    con_promo = db.consultar(conn, f"SELECT count(*) AS n {ENRIQUECIDAS} WHERE {RESENA} AND e.promo IS NOT NULL")[0]["n"]
    nombradas = [p for p in top if menciona(r.texto, p)]
    noticias = [c["id"] for c in citadas if c["canal"] == "noticia"]
    chequeos = [(bool(nombradas), f"nombra al menos 1 del top 3 (nombra {nombradas})"),
                (bool(noticias), f"cita al menos una noticia del recolector (cita {len(noticias)})")]
    if con_promo < MIN_RESENAS_CON_PROMO:
        reconoce = bool(re.search(r"limitaci|pocos datos|escas|insuficient", normalizar(r.texto)))
        chequeos.append((reconoce, f"reconoce la limitación (solo {con_promo} reseñas mencionan promociones)"))
    return f"top 3 promociones o eventos más mencionados: {top}; reseñas con promoción: {con_promo}", chequeos


def q5(conn, r, citadas, cfg) -> tuple[str, list[Chequeo]]:
    temas = db.consultar(conn, f"""
        SELECT t.tema, count(*) AS n {ENRIQUECIDAS} CROSS JOIN LATERAL unnest(e.temas) AS t(tema)
        WHERE {RESENA} AND r.mes = 5 AND e.sentimiento = 'negativo' GROUP BY t.tema ORDER BY n DESC, t.tema""")
    primeros = [t["tema"] for t in temas if t["n"] == temas[0]["n"]] if temas else []   # ties share the first place
    malas = [c["id"] for c in citadas if not (c["mes"] == 5 and c["canal"] == "reseña_producto"
                                              and c["sentimiento"] == "negativo")]
    return (f"tema de queja n.º 1 de noviembre: {primeros} ({temas[0]['n'] if temas else 0} reseñas negativas)",
            [(any(menciona(r.texto, t) for t in primeros), f"incluye el tema de queja n.º 1 ({primeros})"),
             (not malas, "las citas son reseñas negativas de noviembre" + (f" (no cumplen: {malas})" if malas else ""))])


def q6(conn, r, citadas, cfg) -> tuple[str, list[Chequeo]]:
    cats = db.consultar(conn, f"""
        SELECT r.categoria, count(*) AS n, 100.0 * count(*) FILTER (WHERE e.sentimiento = 'positivo') / count(*) AS pct
        {ENRIQUECIDAS} WHERE {RESENA} GROUP BY r.categoria HAVING count(*) >= %s ORDER BY pct DESC""",
                         (cfg.min_resenas_ranking,))
    mejores = [c["categoria"] for c in cats if abs(c["pct"] - cats[0]["pct"]) < 1e-9] if cats else []
    return (f"categoría con mayor % positivo (mínimo {cfg.min_resenas_ranking} reseñas): {mejores} "
            f"({float(cats[0]['pct']):.1f}%)" if cats else "sin categorías con el mínimo de reseñas",
            [(any(menciona(r.texto, c) for c in mejores), f"nombra la categoría mejor valorada ({mejores})")])


def preguntas(cfg: Config) -> list[tuple[int, str, callable]]:
    return [
        (1, f"¿Qué opinó la gente sobre la empresa {cfg.empresa_nombre} durante el Mes 1?", q1),
        (2, "¿Cuál fue la percepción general de los usuarios durante la primera temporada?", q2),
        (3, "¿Qué productos tuvieron mayor visibilidad o interés por parte de los usuarios durante los meses 3 y 4?", q3),
        (4, "¿Qué descuentos o promociones generaron mayor interacción?", q4),
        (5, "¿Cuáles fueron las principales quejas de los usuarios durante el mes 5?", q5),
        (6, "¿Qué productos o categorías recibieron mejores comentarios?", q6),
    ]


# --- run and report ---------------------------------------------------------------------------
def evaluar(cfg: Config | None = None) -> list[Resultado]:
    cfg = cfg or get_config()
    resultados = []
    with db.conectar() as conn:
        for numero, pregunta, chequear in preguntas(cfg):
            res = Resultado(numero, pregunta)
            inicio = time.monotonic()
            try:
                res.respuesta = responder(pregunta, conn=conn, cfg=cfg)
                citadas = citas_en_base(conn, res.respuesta)
                res.verdad, especificos = chequear(conn, res.respuesta, citadas, cfg)
                res.chequeos = chequeos_comunes(res.respuesta, citadas) + especificos
            except ErrorApp as e:
                res.chequeos = [(False, f"error del sistema: {e}")]
            res.segundos = time.monotonic() - inicio
            print(f"  P{numero}: {'PASA' if res.pasa else 'FALLA'} ({res.segundos:.0f} s)", flush=True)
            resultados.append(res)
        resultados_base = db.consultar(conn, f"""
            SELECT count(*) FILTER (WHERE {RESENA}) AS resenas, count(*) FILTER (WHERE NOT {RESENA}) AS noticias
            {ENRIQUECIDAS}""")[0]
    informe(resultados, resultados_base, cfg)
    return resultados


def informe(resultados: list[Resultado], base: dict, cfg: Config) -> None:
    aprobadas = sum(r.pasa for r in resultados)
    lineas = [
        "# Evaluación de las 6 preguntas del enunciado", "",
        f"Generado por `python -m aicomprar.eval` el {datetime.now():%Y-%m-%d %H:%M}. Modelo: `{cfg.llm_model}`. "
        f"Base enriquecida al momento: {base['resenas']} reseñas y {base['noticias']} noticias. "
        "La verdad de referencia se calcula con SQL independiente del chatbot.", "",
        f"**Resultado: {aprobadas} de {len(resultados)} preguntas pasan.**", "",
        "| # | Pregunta | Resultado | Tiempo | Verdad según SQL |", "|---|---|---|---|---|",
    ]
    lineas += [f"| {r.numero} | {r.pregunta} | {'✅ PASA' if r.pasa else '❌ FALLA'} | {r.segundos:.0f} s | {r.verdad} |"
               for r in resultados]
    for r in resultados:
        lineas += ["", f"## Pregunta {r.numero}: {'PASA' if r.pasa else 'FALLA'}", "", f"**{r.pregunta}**", ""]
        lineas += [f"- {'✅' if ok else '❌'} {detalle}" for ok, detalle in r.chequeos]
        if r.respuesta:
            agregadas = "sí" if "Cifras clave (SQL)" in r.respuesta.texto else "no"
            lineas += ["", f"Periodo detectado: {r.respuesta.periodo} · intención: `{r.respuesta.filtros.intencion}` · "
                       f"filtros por: {r.respuesta.filtros.origen} · cifras clave añadidas por el código: {agregadas}",
                       "", "Respuesta del chatbot:", ""]
            lineas += [f"> {linea}" for linea in r.respuesta.texto.splitlines()]
            lineas += ["", "Citas:", ""] + [f"- {c.como_texto()}" for c in r.respuesta.citas]
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text("\n".join(lineas) + "\n", encoding="utf-8")

    print(f"\n{'#':<3}{'Resultado':<10}Pregunta")
    for r in resultados:
        print(f"{r.numero:<3}{'PASA' if r.pasa else 'FALLA':<10}{r.pregunta}")
        for ok, detalle in r.chequeos:
            if not ok:
                print(f"{'':<13}✗ {detalle}")
    print(f"\n{aprobadas} de {len(resultados)} preguntas pasan. Informe: {SALIDA.relative_to(RAIZ)}")


def main() -> int:
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8", errors="replace")
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    print("Evaluando las 6 preguntas del enunciado (en CPU tarda varios minutos)...")
    try:
        resultados = evaluar()
    except ErrorApp as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    return 0 if all(r.pasa for r in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
