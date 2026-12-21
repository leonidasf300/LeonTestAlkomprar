"""Command line: python -m aicomprar <comando>. Run with --help to list the commands."""

from __future__ import annotations

import argparse
import logging
import sys
from collections import Counter

from . import db
from .config import RAIZ, get_config
from .errores import ErrorApp
from .fuentes import crear_fuente
from .fuentes.web_noticias import FuenteWebNoticias

log = logging.getLogger("aicomprar")


def _configurar_logs(detalle: bool) -> None:
    """Console at INFO (or DEBUG) plus a persistent file in logs/aicomprar.log."""
    dir_logs = RAIZ / "logs"
    dir_logs.mkdir(exist_ok=True)
    formato = "%(asctime)s %(levelname)s %(name)s: %(message)s"
    logging.basicConfig(level=logging.DEBUG if detalle else logging.INFO, format=formato, datefmt="%H:%M:%S",
                        handlers=[logging.StreamHandler(sys.stderr),
                                  logging.FileHandler(dir_logs / "aicomprar.log", encoding="utf-8")])
    logging.getLogger("httpx").setLevel(logging.WARNING)


def _tabla(titulo: str, conteo: Counter) -> None:
    print(f"  {titulo}:")
    for clave, n in sorted(conteo.items(), key=lambda kv: (isinstance(kv[0], str), kv[0] if not isinstance(kv[0], str) else -kv[1])):
        print(f"    {clave!s:<28} {n:>6}")


# --- data commands -----------------------------------------------------------------
def cmd_init_db(args) -> int:
    with db.conectar() as conn:
        db.aplicar_esquema(conn)
    print("Esquema aplicado: tablas registros, enriquecimiento y embeddings.")
    return 0


def cmd_recolectar(args) -> int:
    """Collect news into the local cache and report; nothing is written to the database."""
    cfg = get_config()
    fuente = FuenteWebNoticias(cfg)
    registros = list(fuente.registros())
    r = fuente.resumen
    print(f"Noticias recolectadas: {r.noticias} dentro de la ventana ({cfg.descripcion_ventana()})")
    print(f"  peticiones de red: {r.peticiones} · respuestas desde caché: {r.desde_cache} · errores: {r.errores}"
          f" · duplicadas descartadas: {r.duplicadas}")
    _tabla("por mes", Counter(reg.mes for reg in registros))
    if not registros:
        print("No se obtuvo ninguna noticia. Revise la conexión o config/consultas_noticias.yaml.")
        return 1
    return 0


def cmd_ingestar(args) -> int:
    """Read every active source, report counts and upsert into Postgres (idempotent)."""
    cfg = get_config()
    nombres = args.fuentes.split(",") if args.fuentes else list(cfg.data_sources)
    with db.conectar() as conn:
        db.aplicar_esquema(conn)
        for nombre in nombres:
            opciones = {}
            if nombre == "amazon2023" and args.muestra_por_mes is not None:
                opciones["muestra_por_mes"] = args.muestra_por_mes
            registros = list(crear_fuente(nombre.strip(), cfg, **opciones).registros())
            guardados = db.guardar_registros(conn, registros)
            conn.commit()
            print(f"Fuente {nombre}: {guardados} registros cargados")
            if registros:
                _tabla("por mes", Counter(r.mes for r in registros))
                _tabla("por categoría", Counter(r.categoria for r in registros))
            else:
                print("  (la fuente no entregó registros)")
        total = db.consultar(conn, "SELECT fuente, count(*) AS n FROM registros GROUP BY fuente ORDER BY fuente")
    print("Total en la base: " + (" · ".join(f"{f['fuente']} {f['n']}" for f in total) or "0 registros"))
    return 0


# --- enrichment and embeddings -----------------------------------------------------
def cmd_enriquecer(args) -> int:
    from .enriquecimiento import enriquecer
    with db.conectar() as conn:
        r = enriquecer(conn, por_mes=args.por_mes or None, limite=args.limite,
                       fuentes=args.fuentes.split(",") if args.fuentes else None,
                       reintentar_fallidos=args.reintentar_fallidos)
    por_registro = f" ({r.segundos / r.procesados:.1f} s por registro)" if r.procesados else ""
    print(f"Enriquecidos en esta corrida: {r.procesados}{por_registro} · fallidos marcados: {r.fallidos} · "
          f"pendientes de la muestra: {r.pendientes}")
    return 0


def cmd_indexar(args) -> int:
    from .busqueda import indexar
    with db.conectar() as conn:
        n = indexar(conn, limite=args.limite, solo_enriquecidos=args.solo_enriquecidos)
    print(f"Embeddings generados en esta corrida: {n}")
    return 0


def cmd_estado(args) -> int:
    """Counts per source and month: loaded, enriched (LLM), failed and embedded."""
    with db.conectar() as conn:
        filas = db.consultar(conn, """
            SELECT r.fuente, r.mes, count(*) AS registros, count(e.registro_id) AS enriquecidos,
                   count(e.error) AS fallidos, count(v.registro_id) AS con_embedding
            FROM registros r
            LEFT JOIN enriquecimiento e ON e.registro_id = r.id AND e.metodo = 'llm'
            LEFT JOIN embeddings v ON v.registro_id = r.id
            GROUP BY r.fuente, r.mes ORDER BY r.fuente, r.mes""")
    if not filas:
        print("La base está vacía. Ejecute: python -m aicomprar ingestar")
        return 0
    print(f"{'fuente':<14}{'mes':>4}{'registros':>11}{'enriquecidos':>14}{'fallidos':>10}{'embeddings':>12}")
    for f in filas:
        print(f"{f['fuente']:<14}{f['mes']:>4}{f['registros']:>11}{f['enriquecidos']:>14}{f['fallidos']:>10}"
              f"{f['con_embedding']:>12}")
    print(f"{'total':<18}" + "".join(f"{sum(f[c] for f in filas):>{a}}" for c, a in
                                     (("registros", 11), ("enriquecidos", 14), ("fallidos", 10), ("con_embedding", 12))))
    return 0


def cmd_consultas(args) -> int:
    """Usage log: questions per day and the latest questions asked in the chat."""
    with db.conectar() as conn:
        db.aplicar_esquema(conn)   # idempotent; creates `consultas` on older bases
        dias = db.consultar(conn, """
            SELECT creada_en::date AS dia, count(*) AS preguntas, count(DISTINCT sesion) AS sesiones,
                   count(error) AS errores, round(avg(duracion_s)::numeric, 1) AS seg_prom
            FROM consultas GROUP BY 1 ORDER BY 1 DESC LIMIT 14""")
        ultimas = db.consultar(conn, """
            SELECT to_char(creada_en AT TIME ZONE 'America/Bogota', 'YYYY-MM-DD HH24:MI') AS hora, sesion, modelo,
                   duracion_s, error IS NOT NULL AS fallo, pregunta
            FROM consultas ORDER BY creada_en DESC LIMIT %s""", (args.limite,))
    if not dias:
        print("Todavía no hay preguntas registradas.")
        return 0
    print(f"{'día':<12}{'preguntas':>10}{'sesiones':>10}{'errores':>9}{'seg. prom.':>12}")
    for d in dias:
        print(f"{d['dia']!s:<12}{d['preguntas']:>10}{d['sesiones']:>10}{d['errores']:>9}{d['seg_prom']!s:>12}")
    print(f"\nÚltimas {len(ultimas)} preguntas (hora de Colombia):")
    for u in ultimas:
        marca = " ✗" if u["fallo"] else ""
        print(f"  {u['hora']}  [{u['sesion'][:6]}] {u['modelo'] or '-'} {u['duracion_s'] or 0:.0f}s{marca}  {u['pregunta'][:90]}")
    return 0


# --- search and chatbot ------------------------------------------------------------
def cmd_buscar(args) -> int:
    from .busqueda import FiltrosBusqueda, buscar
    filtros = FiltrosBusqueda(meses=args.mes, temporada=args.temporada, sentimiento=args.sentimiento,
                              categoria=args.categoria, fuente=args.fuente)
    with db.conectar() as conn:
        filas = buscar(conn, args.consulta, filtros, args.k)
    if not filas:
        print("Sin resultados para esos filtros (¿faltan embeddings? ejecute: python -m aicomprar indexar).")
        return 0
    for f in filas:
        texto = " ".join(f"{f['titulo']}. {f['texto']}".split())[:110]
        print(f"{f['similitud']:.3f} · {f['fecha']:%Y-%m-%d} · mes {f['mes']} · {f['fuente']} · {f['categoria']} · "
              f"{f['sentimiento'] or 'sin enriquecer'} · {texto}")
    return 0


def cmd_preguntar(args) -> int:
    from .chatbot import responder
    r = responder(args.pregunta)
    f = r.filtros
    print(f"Filtros ({f.origen}): intención={f.intencion} · periodo={r.periodo}"
          + (f" · categoría={f.categoria}" if f.categoria else "") + (f" · temas={f.temas}" if f.temas else "")
          + (f" · sentimiento={f.sentimiento}" if f.sentimiento else "") + "\n")
    print(r.como_texto())
    return 0


def cmd_evaluar(args) -> int:
    from .eval import main as evaluar
    return evaluar()


def cmd_preparar(args) -> int:
    """One command for a fresh install (e.g. inside Docker): ingest, enrich and index."""
    import argparse as _ap
    print("== 1/3 Carga de las fuentes ==")
    cmd_ingestar(_ap.Namespace(fuentes=None, muestra_por_mes=args.muestra_por_mes))
    print("== 2/3 Enriquecimiento con el LLM (en CPU, unos 9 s por registro) ==")
    cmd_enriquecer(_ap.Namespace(por_mes=args.enriquecer_por_mes, limite=args.limite, fuentes=None,
                                 reintentar_fallidos=False))
    print("== 3/3 Embeddings ==")
    return cmd_indexar(_ap.Namespace(limite=None, solo_enriquecidos=False))


def cmd_comparar_sentimiento(args) -> int:
    from .sentimiento import INFORME, comparar
    with db.conectar() as conn:
        n_est, n_pys, res = comparar(conn)
    print(f"Etiquetas nuevas: estrellas {n_est} · pysentimiento {n_pys}")
    for metodo, m in res.items():
        print(f"{metodo:14s} exactitud {100 * m.exactitud:5.1f} %  F1 macro {100 * m.f1_macro:5.1f} %  (n={m.n})")
    print(f"Informe: {INFORME.relative_to(INFORME.parents[2])}")
    return 0


def cmd_exportar(args) -> int:
    from .exportar import DESTINO, exportar
    with db.conectar() as conn:
        n = exportar(conn)
    print(f"Exportados {n} registros a {DESTINO.relative_to(DESTINO.parents[1])}")
    return 0


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="aicomprar", description="Percepción de clientes y chatbot de AI Comprar SAS")
    parser.add_argument("-v", "--detalle", action="store_true", help="logs detallados (DEBUG)")
    sub = parser.add_subparsers(dest="comando", required=True)

    sub.add_parser("init-db", help="aplica el esquema SQL (idempotente)").set_defaults(func=cmd_init_db)
    sub.add_parser("recolectar", help="recolecta noticias por RSS (con caché) y reporta").set_defaults(func=cmd_recolectar)
    p = sub.add_parser("ingestar", help="lee las fuentes activas y carga la base (idempotente)")
    p.add_argument("--fuentes", help="lista separada por comas; por defecto DATA_SOURCES")
    p.add_argument("--muestra-por-mes", type=int, help="reseñas por mes de la muestra estratificada (0 = todas)")
    p.set_defaults(func=cmd_ingestar)

    p = sub.add_parser("enriquecer", help="enriquece con el LLM los pendientes de la muestra (reanudable)")
    p.add_argument("--por-mes", type=int, default=20, help="reseñas por mes de la muestra (0 = todas); las noticias van completas")
    p.add_argument("--limite", type=int, help="máximo de registros a procesar en esta corrida")
    p.add_argument("--fuentes", help="solo estas fuentes (separadas por comas)")
    p.add_argument("--reintentar-fallidos", action="store_true", help="reprocesa los registros marcados con error")
    p.set_defaults(func=cmd_enriquecer)

    p = sub.add_parser("indexar", help="genera los embeddings que falten (reanudable)")
    p.add_argument("--limite", type=int, help="máximo de registros en esta corrida")
    p.add_argument("--solo-enriquecidos", action="store_true", help="solo registros ya enriquecidos")
    p.set_defaults(func=cmd_indexar)

    p = sub.add_parser("buscar", help="búsqueda semántica con filtros")
    p.add_argument("consulta")
    p.add_argument("--mes", type=int, action="append", help="mes de la ventana (repetible)")
    p.add_argument("--temporada", type=int, choices=(1, 2))
    p.add_argument("--sentimiento", choices=("positivo", "neutro", "negativo"))
    p.add_argument("--categoria")
    p.add_argument("--fuente")
    p.add_argument("-k", type=int, default=5)
    p.set_defaults(func=cmd_buscar)

    p = sub.add_parser("preguntar", help="responde una pregunta en español con citas")
    p.add_argument("pregunta")
    p.set_defaults(func=cmd_preguntar)

    sub.add_parser("evaluar", help="evalúa las 6 preguntas del enunciado contra SQL").set_defaults(func=cmd_evaluar)
    p = sub.add_parser("preparar", help="instalación nueva: ingestar + enriquecer + indexar en un solo paso")
    p.add_argument("--muestra-por-mes", type=int, default=500, help="reseñas por mes a cargar (por defecto 500)")
    p.add_argument("--enriquecer-por-mes", type=int, default=20, help="reseñas por mes a enriquecer (por defecto 20)")
    p.add_argument("--limite", type=int, help="máximo de registros a enriquecer (reseñas y noticias)")
    p.set_defaults(func=cmd_preparar)
    sub.add_parser("comparar-sentimiento", help="LLM vs pysentimiento contra las estrellas (informe en docs/resultados)"
                   ).set_defaults(func=cmd_comparar_sentimiento)
    sub.add_parser("exportar", help="exporta la base procesada a entregables/base_procesada.csv"
                   ).set_defaults(func=cmd_exportar)
    sub.add_parser("estado", help="conteos de registros, enriquecidos y embeddings").set_defaults(func=cmd_estado)
    p = sub.add_parser("consultas", help="uso del chat: preguntas por día y las últimas preguntas")
    p.add_argument("--limite", type=int, default=20, help="cuántas preguntas recientes mostrar")
    p.set_defaults(func=cmd_consultas)
    return parser


def main(argv: list[str] | None = None) -> int:
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252
    args = construir_parser().parse_args(argv)
    _configurar_logs(args.detalle)
    try:
        return args.func(args)
    except ErrorApp as e:
        log.error("%s", e)
        print(f"Error: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nInterrumpido. Puede relanzar el comando: continúa donde quedó.", file=sys.stderr)
        return 130
