# Plan de trabajo

Objetivo: resolver la [prueba técnica](docs/prueba_tecnica/enunciado.md) escribiendo un prompt de alto nivel, al estilo de los [prompts del Build Day](docs/build_day/build_day_prompts.md), construir la prueba de concepto con Claude Fable 5.2 y pulirla con Claude Opus.

Leyenda: ✅ hecho · 🟡 en discusión · ⬜ pendiente · ★ paso añadido al plan original

## Fase A — Preparación

| # | Paso | Resultado |
|---|---|---|
| ✅ 0 ★ | Organizar el repo, transcribir los prompts y el enunciado | `docs/` |
| ✅ 1 | Investigar en internet prompts de alto nivel y documentación de Fable 5.2 (blogs de Anthropic, proyectos de ejemplo, guías de prompting para agentes) | `docs/investigacion.md` con fuentes enlazadas |
| ✅ 2 ★ | Revisar el entorno: Python, Ollama y qué modelo cabe en tu hardware, Docker | Sección "Entorno" en `docs/decisiones.md` |
| 🟡 3 ★ | Elegir las fuentes de datos: cuáles son legales y viables, cuánto volumen hay en 6 meses, qué ventana de fechas define "mes 1…6" y qué nombre de empresa usar | Sección "Fuentes" en `docs/decisiones.md` |

## Fase B — Diseño

| # | Paso | Resultado |
|---|---|---|
| ⬜ 4 | Discutir en el chat los detalles técnicos: arquitectura (recolección → limpieza → sentimiento y temas → índice vectorial → chatbot RAG), stack, interfaz, esquema de datos y manejo de errores | Decisiones registradas en `docs/decisiones.md` |
| ⬜ 5 ★ | Definir criterios de aceptación verificables, el equivalente a "Earth ≈ 365": las 6 preguntas respondidas con citas de fecha y fuente, más la lista de entregables | `docs/criterios_aceptacion.md` |
| ⬜ 6 | Escribir el prompt maestro con las conclusiones de los pasos 1–5 | `prompts/prompt_maestro.md` |

## Fase C — Construcción

| # | Paso | Resultado |
|---|---|---|
| ⬜ 7 | Construir la prueba de concepto con Fable 5.2 a partir del prompt maestro | Código en `src/`, datos en `data/` |
| ⬜ 8 ★ | Evaluar la PoC contra los criterios del paso 5 y anotar qué falla | `docs/evaluacion.md` |
| ⬜ 9 | Iterar con Opus sobre las fallas: calidad del código, modularidad, errores y tests | Commits incrementales |

## Fase D — Entrega

| # | Paso | Resultado |
|---|---|---|
| ⬜ 10 ★ | Análisis de resultados: hallazgos, tendencias por temporada y oportunidades de mejora | `docs/resultados.md` |
| ⬜ 11 ★ | Dockerfile (y docker-compose con Ollama) probado de cero en una máquina limpia | `Dockerfile` |
| ⬜ 12 ★ | README final: instalación, configuración, ejecución, dependencias y limitaciones | `README.md` |
| ⬜ 13 ★ | Preparar la sustentación de 15 min: proceso, demo en vivo, hallazgos, desafíos y un plan B si la demo falla | `docs/sustentacion.md` o slides |

## Estructura del repo

```
PLAN.md                  este plan
README.md                instrucciones del proyecto (paso 12)
docs/
  prueba_tecnica/        enunciado original (.xlsx) y transcripción
  build_day/             prompts de ejemplo del Build Day y sus fotos
prompts/                 prompt maestro y versiones (paso 6)
src/  data/              código y datos de la PoC (paso 7)
```
