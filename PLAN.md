# Plan de trabajo

Objetivo: resolver la [prueba técnica](docs/contexto/prueba_tecnica/enunciado.md) escribiendo un prompt de alto nivel, al estilo de los [prompts del Build Day](docs/contexto/build_day/build_day_prompts.md), construir la prueba de concepto con Claude Fable 5.2 y pulirla con Claude Opus.

**Entrega:** lunes 22 de diciembre, 4:00 PM, por correo. **Sustentación:** martes 23, 2:00 PM, presencial.

Leyenda: ✅ hecho · 🟡 en curso · ⬜ pendiente · ★ paso añadido al plan original · ☁️ opcional

## Fase A — Preparación (jueves 18)

| # | Paso | Resultado |
|---|---|---|
| ✅ 0 ★ | Organizar el repo, transcribir los prompts y el enunciado | `docs/contexto/` |
| ✅ 1 | Investigar prompts de alto nivel y Fable 5.2 | [prompts_y_fable.md](docs/investigacion/prompts_y_fable.md) |
| ✅ 2 ★ | Revisar el entorno | [decisiones.md](docs/diseno/decisiones.md) |
| ✅ 3 ★ | Elegir y evaluar los datos (Amazon 2023 Electronics) | [datasets.md](docs/investigacion/datasets.md) |

## Fase B — Diseño (jueves 18)

| # | Paso | Resultado |
|---|---|---|
| ✅ 4 | Discutir los detalles técnicos | [decisiones.md](docs/diseno/decisiones.md), [arquitectura.md](docs/diseno/arquitectura.md) |
| ⬜ 5 ★ | Definir criterios de aceptación verificables ("Earth ≈ 365") | `docs/diseno/criterios_aceptacion.md` |
| ⬜ 6 | Escribir el prompt maestro | `prompts/prompt_maestro.md` |

## Fase C — Construcción (viernes 19 – sábado 20)

| # | Paso | Resultado |
|---|---|---|
| ⬜ 7a ★ | Preparar el entorno: instalar Ollama (modelos en D:), arrancar Docker, crear el venv de Python 3.12 | Entorno listo |
| ⬜ 7 | Construir la prueba de concepto con Fable 5.2 | `src/`, `docker-compose.yml` |
| ⬜ 8 ★ | Evaluar contra los criterios del paso 5 | `docs/resultados/evaluacion.md` |
| ⬜ 9 | Iterar con Opus sobre las fallas | Commits incrementales |

## Fase D — Entrega (domingo 21 – lunes 22)

| # | Paso | Resultado |
|---|---|---|
| ⬜ 10 ★ | Análisis de resultados: hallazgos, tendencias por temporada y oportunidades | `docs/resultados/hallazgos.md` |
| ⬜ 11 ★ | Docker probado desde cero | `docker compose up` funciona |
| ⬜ 12 ★ | README final: instalación, configuración, ejecución y limitaciones | `README.md` |
| ⬜ 13 ☁️ | Despliegue en la nube, **solo si sobra tiempo**: Streamlit Cloud + Supabase + API de Claude | Sección 8 de [arquitectura.md](docs/diseno/arquitectura.md) |
| ⬜ 14 ★ | Presentación de 15 min: proceso, demo, hallazgos, desafíos y plan B si falla la demo | `docs/sustentacion/` |
| ⬜ 15 ★ | Enviar por correo antes del lunes 22 a las 4:00 PM | — |
