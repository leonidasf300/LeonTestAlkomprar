"""Sentiment comparison (F09): LLM vs pysentimiento, both measured against the review stars.

Stars are the reference label (1-2 negative, 3 neutral, 4-5 positive). Only reviews that already have
an LLM label take part, so the three methods are compared on exactly the same records. Rows are stored
in `enriquecimiento` with metodo='estrellas' and metodo='pysentimiento' (the chatbot reads only 'llm').
"""

from __future__ import annotations

import logging
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import psycopg

from .config import RAIZ
from .errores import ErrorApp
from .registro import CANAL_RESENA

log = logging.getLogger(__name__)

ETIQUETAS = ("positivo", "neutro", "negativo")
METODOS = ("llm", "pysentimiento")
INFORME = RAIZ / "docs" / "resultados" / "comparacion_sentimiento.md"
PYSENTIMIENTO_A_ES = {"POS": "positivo", "NEU": "neutro", "NEG": "negativo"}
MAX_CARACTERES = 1000  # the English model reads ~128 tokens; longer text only costs time
LOTE = 32


def sentimiento_estrellas(rating: int) -> str:
    return "negativo" if rating <= 2 else "neutro" if rating == 3 else "positivo"


SQL_PENDIENTES = f"""
SELECT r.id, r.titulo, r.texto, r.rating
FROM registros r
JOIN enriquecimiento l ON l.registro_id = r.id AND l.metodo = 'llm' AND l.error IS NULL
LEFT JOIN enriquecimiento p ON p.registro_id = r.id AND p.metodo = %(metodo)s
WHERE r.canal = '{CANAL_RESENA}' AND r.rating IS NOT NULL AND p.registro_id IS NULL
ORDER BY r.id
"""

SQL_GUARDAR = """
INSERT INTO enriquecimiento (registro_id, metodo, sentimiento, confianza, creado_en)
VALUES (%s, %s, %s, %s, now())
ON CONFLICT (registro_id, metodo) DO UPDATE SET sentimiento = EXCLUDED.sentimiento,
    confianza = EXCLUDED.confianza, error = NULL, creado_en = EXCLUDED.creado_en
"""

SQL_COMPARACION = f"""
SELECT r.id, r.mes, e.sentimiento AS estrellas, l.sentimiento AS llm, p.sentimiento AS pysentimiento
FROM registros r
JOIN enriquecimiento e ON e.registro_id = r.id AND e.metodo = 'estrellas'
JOIN enriquecimiento l ON l.registro_id = r.id AND l.metodo = 'llm' AND l.error IS NULL
JOIN enriquecimiento p ON p.registro_id = r.id AND p.metodo = 'pysentimiento'
WHERE r.canal = '{CANAL_RESENA}'
"""


def _texto(reg: dict) -> str:
    titulo = (reg.get("titulo") or "").strip()
    texto = (reg.get("texto") or "").strip()
    return (f"{titulo}. {texto}" if titulo else texto)[:MAX_CARACTERES]


def etiquetar_estrellas(conn: psycopg.Connection) -> int:
    pendientes = conn.execute(SQL_PENDIENTES, {"metodo": "estrellas"}).fetchall()
    with conn.cursor() as cur:
        cur.executemany(SQL_GUARDAR, [(r["id"], "estrellas", sentimiento_estrellas(r["rating"]), 1.0)
                                      for r in pendientes])
    conn.commit()
    return len(pendientes)


def _crear_analizador():
    try:
        from pysentimiento import create_analyzer
    except ImportError as e:
        raise ErrorApp("pysentimiento no está instalado. Instale el grupo de dependencias: "
                       "uv sync --group sentimiento") from e
    import transformers
    transformers.logging.set_verbosity_error()
    return create_analyzer(task="sentiment", lang="en")


def etiquetar_pysentimiento(conn: psycopg.Connection, analizador=None) -> int:
    """Label pending reviews in batches (resumable: each batch is committed)."""
    pendientes = conn.execute(SQL_PENDIENTES, {"metodo": "pysentimiento"}).fetchall()
    if not pendientes:
        return 0
    analizador = analizador or _crear_analizador()
    inicio = time.monotonic()
    for i in range(0, len(pendientes), LOTE):
        lote = pendientes[i:i + LOTE]
        salidas = analizador.predict([_texto(r) for r in lote])
        filas = [(r["id"], "pysentimiento", PYSENTIMIENTO_A_ES[s.output], float(max(s.probas.values())))
                 for r, s in zip(lote, salidas)]
        with conn.cursor() as cur:
            cur.executemany(SQL_GUARDAR, filas)
        conn.commit()
        log.info("pysentimiento: %d/%d", min(i + LOTE, len(pendientes)), len(pendientes))
    log.info("pysentimiento: %d reviews in %.0f s", len(pendientes), time.monotonic() - inicio)
    return len(pendientes)


@dataclass
class Metricas:
    n: int
    exactitud: float
    f1_macro: float
    matriz: dict[str, Counter] = field(default_factory=dict)  # reference label -> Counter(predicted)


def metricas(referencia: list[str], prediccion: list[str]) -> Metricas:
    matriz = {r: Counter() for r in ETIQUETAS}
    for r, p in zip(referencia, prediccion):
        matriz[r][p] += 1
    n = len(referencia)
    aciertos = sum(matriz[e][e] for e in ETIQUETAS)
    f1s = []
    for e in ETIQUETAS:
        vp = matriz[e][e]
        predichos = sum(matriz[r][e] for r in ETIQUETAS)
        reales = sum(matriz[e].values())
        precision = vp / predichos if predichos else 0.0
        recall = vp / reales if reales else 0.0
        f1s.append(2 * precision * recall / (precision + recall) if precision + recall else 0.0)
    return Metricas(n=n, exactitud=aciertos / n if n else 0.0, f1_macro=sum(f1s) / len(f1s), matriz=matriz)


def _pct(x: float) -> str:
    return f"{100 * x:.1f} %".replace(".", ",")


def _tabla_matriz(m: Metricas) -> list[str]:
    filas = ["| Estrellas \\ Predicción | positivo | neutro | negativo | Total |", "|---|---:|---:|---:|---:|"]
    for r in ETIQUETAS:
        fila = m.matriz[r]
        filas.append(f"| **{r}** | {fila['positivo']} | {fila['neutro']} | {fila['negativo']} | {sum(fila.values())} |")
    return filas


def informe(conn: psycopg.Connection, destino: Path | None = None) -> dict[str, Metricas]:
    destino = destino or INFORME   # read at call time, so tests can redirect it
    filas = conn.execute(SQL_COMPARACION).fetchall()
    if not filas:
        raise ErrorApp("No hay reseñas con los tres métodos. Ejecute primero el enriquecimiento con el LLM "
                       "y luego: python -m aicomprar comparar-sentimiento")
    ref = [f["estrellas"] for f in filas]
    res = {m: metricas(ref, [f[m] for f in filas]) for m in METODOS}
    acuerdo = sum(f["llm"] == f["pysentimiento"] for f in filas) / len(filas)
    dist = Counter(ref)

    lineas = [
        "# Comparación de métodos de sentimiento",
        "",
        "Generado con `python -m aicomprar comparar-sentimiento`. Se regenera solo al relanzar el comando.",
        "",
        f"**Base:** {len(filas)} reseñas de Amazon (julio–diciembre de 2022) que tienen las tres etiquetas. "
        "La referencia son las estrellas de la reseña: 1–2 = negativo, 3 = neutro, 4–5 = positivo. "
        f"Distribución de la referencia: {dist['positivo']} positivas, {dist['neutro']} neutras y "
        f"{dist['negativo']} negativas.",
        "",
        "| Método | Exactitud | F1 macro |",
        "|---|---:|---:|",
        f"| LLM local (`qwen2.5:7b`, sin ver las estrellas) | {_pct(res['llm'].exactitud)} | {_pct(res['llm'].f1_macro)} |",
        f"| pysentimiento (BERTweet en inglés) | {_pct(res['pysentimiento'].exactitud)} | {_pct(res['pysentimiento'].f1_macro)} |",
        "",
        f"Acuerdo entre el LLM y pysentimiento: {_pct(acuerdo)}.",
        "",
        "## Matriz de confusión — LLM",
        "",
        *_tabla_matriz(res["llm"]),
        "",
        "## Matriz de confusión — pysentimiento",
        "",
        *_tabla_matriz(res["pysentimiento"]),
        "",
        "## Cómo leerlo",
        "",
        "- La exactitud se ve inflada por el desbalance: la mayoría de las reseñas son de 4–5 estrellas. "
        "El F1 macro pesa igual las tres clases y es la métrica más justa para comparar.",
        "- El neutro es la clase difícil para todos: una reseña de 3 estrellas suele mezclar elogios y quejas, "
        "y las estrellas son una referencia ruidosa, no una verdad absoluta.",
        "- El chatbot usa la etiqueta del LLM porque, además del sentimiento, extrae temas y promociones en la "
        "misma llamada; pysentimiento sirve como control independiente.",
        "",
    ]
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(lineas), encoding="utf-8")
    return res


def comparar(conn: psycopg.Connection, analizador=None) -> tuple[int, int, dict[str, Metricas]]:
    n_estrellas = etiquetar_estrellas(conn)
    n_pys = etiquetar_pysentimiento(conn, analizador)
    return n_estrellas, n_pys, informe(conn)
