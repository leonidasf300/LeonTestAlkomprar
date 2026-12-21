# Plan de trabajo

Objetivo: resolver la [prueba técnica](docs/contexto/prueba_tecnica/enunciado.md) con un prompt maestro, al estilo de los [prompts del Build Day](docs/contexto/build_day/build_day_prompts.md), que hace que **Claude Fable 5.2 construya la prueba de concepto completa en una sola ejecución continua**. Después se pule con Claude Opus.

Leyenda: ✅ hecho · 🟡 en curso · ⬜ pendiente · ☁️ opcional

## 1. Preparar la pista (antes de lanzar a Fable)

| # | Paso | Resultado |
|---|---|---|
| ✅ 1.1 | Organizar el repo, transcribir el enunciado y los prompts del Build Day | `docs/contexto/` |
| ✅ 1.2 | Investigar prompts de alto nivel y Fable 5.2 | [prompts_y_fable.md](docs/investigacion/prompts_y_fable.md) |
| ✅ 1.3 | Elegir y evaluar los datos (Amazon 2023 Electronics) | [datasets.md](docs/investigacion/datasets.md) |
| ✅ 1.4 | Cerrar decisiones y la arquitectura | [decisiones.md](docs/diseno/decisiones.md), [arquitectura.md](docs/diseno/arquitectura.md) |
| ✅ 1.5 | Revisar la alineación con el enunciado | [alineacion_enunciado.md](docs/diseno/alineacion_enunciado.md) |
| ✅ 1.6 | Entorno: Python 3.12 (uv), Ollama con modelos en D:, Docker Desktop, imagen de pgvector | Entorno listo |
| ✅ 1.7 | Criterios de aceptación + `features.json` (todo en `"passes": false`) | [criterios_aceptacion.md](docs/diseno/criterios_aceptacion.md), [features.json](docs/proceso/features.json) |
| ✅ 1.8 | `CLAUDE.md` con las reglas de trabajo, y permisos de Claude Code para trabajar sin interrupciones | [CLAUDE.md](CLAUDE.md), `.claude/settings.json` |
| ✅ 1.9 | Prompt maestro | [prompt_maestro.md](docs/proceso/prompt_maestro.md) |

## 2. Construcción: Fable el núcleo, Opus el resto

| # | Paso | Resultado |
|---|---|---|
| ✅ 2.1 | Fable (USD 22,64 reales, effort alto): lanzar el prompt maestro en la rama `poc-fable`. Construye F01–F08, F10–F13 y F19 | Núcleo: datos, enriquecimiento, búsqueda, chatbot en terminal y las 6 preguntas en PASA sobre 120 reseñas |
| ✅ 2.2 | Opus: F09, F14–F18 y F20–F25, partiendo de la entrega de Fable en `docs/proceso/progreso.md` | Prueba de concepto completa en local con Streamlit y Docker, 600 reseñas enriquecidas |
| ⬜ 2.3 | Opcional, si sobra presupuesto: Fable como revisor (~USD 5–10) sobre el código y las preguntas que fallen | Correcciones puntuales |

Fable no se detiene a pedir confirmación dentro de su alcance, y termina cuando sus funcionalidades están en `true` con evidencia. Opus continúa con las demás hasta que todas estén en `true`. Los pasos de la sección 3 vienen después.

## 3. Después de la construcción

| # | Paso | Resultado |
|---|---|---|
| ⬜ 3.0 | De noche, con Opus: lanzar `scripts/completar_enriquecimiento.py` para enriquecer las ~2.400 reseñas restantes (7–12 h), y a la mañana revisar el log y la evaluación regenerada | Base completa enriquecida |
| ⬜ 3.1 | Revisar la prueba de concepto contra `features.json` y los criterios | `docs/resultados/evaluacion.md` |
| ⬜ 3.2 | Iterar con Opus sobre las fallas y la calidad | Commits incrementales |
| ✅ 3.2b | Regenerar el costo total (Fable + Opus) con `python scripts/costo_sesion.py --salida docs/resultados/costo_construccion.md` para la presentación | Tokens y USD |
| 🟡 3.3 | Revisar los hallazgos (borrador listo), tendencias y oportunidades de mejora | `docs/resultados/hallazgos.md` |
| ✅ 3.4 | Probar `docker compose up` desde cero en un entorno limpio | Verificado (F20 y F25 en `docs/proceso/progreso.md`) |
| ⬜ 3.5 ☁️ | Despliegue en la nube, solo si sobra tiempo: Streamlit Cloud + Supabase + API de Claude | Sección 8 de [arquitectura.md](docs/diseno/arquitectura.md) |
| ⬜ 3.6 | Presentación de 15 min: proceso, demo, hallazgos, desafíos y plan B si falla la demo | `docs/sustentacion/` |
| ⬜ 3.7 | Enviar por correo: presentación, código y herramientas | — |
