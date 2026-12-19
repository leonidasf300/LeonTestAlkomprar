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
| ✅ 1.7 | Criterios de aceptación + `features.json` (todo en `"passes": false`) | [criterios_aceptacion.md](docs/diseno/criterios_aceptacion.md), [features.json](features.json) |
| ✅ 1.8 | `CLAUDE.md` con las reglas de trabajo, y permisos de Claude Code para trabajar sin interrupciones | [CLAUDE.md](CLAUDE.md), `.claude/settings.json` |
| ✅ 1.9 | Prompt maestro | [prompt_maestro.md](prompts/prompt_maestro.md) |

## 2. Construcción con Fable 5.2 (una sola ejecución)

| # | Paso | Resultado |
|---|---|---|
| ⬜ 2.1 | Lanzar el prompt maestro en la rama `poc-fable` con `/model fable` | — |

Alcance de esta ejecución: **la prueba de concepto completa y funcionando en local, de punta a punta**, sin pausas intermedias para pedir confirmación. Termina cuando **todas** las entradas de `features.json` están en `"passes": true`, con evidencia (comando y salida). Esto incluye ingesta, enriquecimiento de una muestra (600 reseñas; el resto queda para el paso 3.0), base de datos, chatbot, interfaz, evaluación, Docker, README y export de la base. Los pasos de la sección 3 los hacen otras personas después y **no** son motivo para detenerse antes.

## 3. Después de Fable

| # | Paso | Resultado |
|---|---|---|
| ⬜ 3.0 | De noche, con Opus: lanzar `scripts/completar_enriquecimiento.py` para enriquecer las ~2.400 reseñas restantes (7–12 h), y a la mañana revisar el log y la evaluación regenerada | Base completa enriquecida |
| ⬜ 3.1 | Revisar la prueba de concepto contra `features.json` y los criterios | `docs/resultados/evaluacion.md` |
| ⬜ 3.2 | Iterar con Opus sobre las fallas y la calidad | Commits incrementales |
| ⬜ 3.2b | Regenerar el costo total (Fable + Opus) con `python scripts/costo_sesion.py --salida docs/resultados/costo_construccion.md` para la presentación | Tokens y USD |
| ⬜ 3.3 | Revisar los hallazgos, tendencias y oportunidades de mejora | `docs/resultados/hallazgos.md` |
| ⬜ 3.4 | Probar `docker compose up` desde cero en un entorno limpio | — |
| ⬜ 3.5 ☁️ | Despliegue en la nube, solo si sobra tiempo: Streamlit Cloud + Supabase + API de Claude | Sección 8 de [arquitectura.md](docs/diseno/arquitectura.md) |
| ⬜ 3.6 | Presentación de 15 min: proceso, demo, hallazgos, desafíos y plan B si falla la demo | `docs/sustentacion/` |
| ⬜ 3.7 | Enviar por correo: presentación, código y herramientas | — |
