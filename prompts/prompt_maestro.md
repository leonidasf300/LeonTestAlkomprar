# Prompt maestro — construcción de la prueba de concepto con Claude Fable 5.2

**Cómo lanzarlo:** en Claude Code, en `d:\DPythonProjects\AlkomprarTest` y en la rama `poc-fable` (ya creada), ejecuta `/model fable`, sube el effort a alto y escribe: *"Lee prompts/prompt_maestro.md y ejecútalo."*

> **Fable:** este archivo es tu encargo. Construyes **el núcleo** del sistema; Opus hace el resto después (ver "Tu alcance"). Tu tarea es todo lo que está entre las dos líneas horizontales de abajo. Trabaja en la rama `poc-fable`, que ya existe (compruébalo con `git branch --show-current`). Las notas al final del archivo son para las personas: ignóralas.

---

Construye una **solución completa de inteligencia de percepción de clientes** para *AI Comprar SAS*, un retailer de tecnología, y un **chatbot local que responde en español a las preguntas del área de Mercadeo con respuestas sustentadas en datos reales y citadas**.

El sistema debe hacer cuatro cosas:
- **Recolectar** reseñas reales de Amazon Reviews 2023 (Electronics, julio–diciembre de 2022, ya descargadas en `data/raw/amazon2023/`) y **noticias reales del sector**, con un recolector propio por RSS de Google News sobre campañas y promociones (Prime Day, Black Friday, Navidad).
- **Enriquecer** los registros con un LLM local (Ollama `qwen2.5:7b`): sentimiento, temas y promociones mencionadas. Compara ese sentimiento con un clasificador especializado y con las estrellas de la reseña, y muestra la exactitud de cada método.
- **Guardar** todo en PostgreSQL + pgvector, que cumple dos roles: base relacional para las estadísticas y base vectorial (embeddings `bge-m3`) para la búsqueda semántica.
- **Responder** con un flujo fijo y robusto, sin agente libre:
  1. el LLM extrae de la pregunta los filtros (mes, temporada, tema, intención);
  2. el código ejecuta consultas SQL de estadísticas y una búsqueda vectorial con esos filtros;
  3. el LLM redacta la respuesta usando solo esos datos y citando fecha, fuente y extracto.

  Así puede contestar "¿qué promociones generaron **mayor** interacción?" o "¿cuáles fueron las **principales** quejas del mes 5?", que un RAG simple no puede.

Dale a Mercadeo una interfaz en Streamlit con el chat, citas desplegables y un **panel de tendencias por mes y temporada**. Todo debe correr con `docker compose up` (db, ollama, app). Los proveedores de LLM y de embeddings, y la base, deben poder cambiarse por configuración, para que pasar a la nube (Supabase + API de Claude) sea cuestión de variables.

**Funciona si un script, sin intervención humana, hace al chatbot las 6 preguntas del enunciado, calcula la respuesta correcta con SQL por su cuenta, y las 6 pasan:** citas existentes, fechas correctas, en español y con la cifra o el tema correcto. Es el equivalente a "la Tierra da ≈ 365 días".

## Tu alcance en esta corrida: el núcleo
El sistema completo de arriba es el destino; **tú construyes el núcleo, que es lo más difícil de diseñar bien**, y Opus construye el resto sobre tu base. Tu presupuesto es ajustado, así que no gastes en lo que no es tuyo.

- **Tuyo:** F01–F08, F10–F13 y F19 de `features.json`: proyecto, base, contrato y fuentes (Amazon y noticias), carga idempotente, esqueleto de punta a punta, enriquecimiento, embeddings y búsqueda, el flujo del chatbot (filtros → SQL → búsqueda → respuesta citada) y el script de las 6 preguntas.
- **De Opus, no lo hagas:** F09 (comparación de sentimiento), F14–F18 (Streamlit, tendencias, robustez en la interfaz, proveedores alternos, corrida de 600 reseñas y script nocturno) y F20–F25 (Docker de la app, export, README, hallazgos, suite final y entrega). Diseña tu código para que eso encaje sin rehacerlo (por ejemplo, el flujo del chatbot como función que la interfaz pueda llamar), pero no lo construyas.
- **Datos para tus pruebas:** carga todas las reseñas de la ventana y las noticias, pero enriquece solo una muestra estratificada de **20 reseñas por mes (120) más las noticias**; tarda unos 20–30 min. La evaluación de las 6 preguntas (F19) corre sobre esa muestra.
- **Entrega:** en la terminal, un comando responde en español con citas reales y el script de las 6 preguntas termina con código 0 sobre la muestra.

## Lo que ya está decidido (léelo antes de empezar)
- [CLAUDE.md](../CLAUDE.md): reglas de trabajo.
- [docs/diseno/arquitectura.md](../docs/diseno/arquitectura.md): la especificación.
- [docs/diseno/criterios_aceptacion.md](../docs/diseno/criterios_aceptacion.md) y [features.json](../features.json): la definición de terminado.
- [docs/diseno/alineacion_enunciado.md](../docs/diseno/alineacion_enunciado.md) y [docs/contexto/prueba_tecnica/enunciado.md](../docs/contexto/prueba_tecnica/enunciado.md): para qué sirve todo esto.
- [docs/investigacion/datasets.md](../docs/investigacion/datasets.md): cómo son los datos. Los scripts de [scripts/exploracion/](../scripts/exploracion/) muestran cómo leerlos.

Las decisiones de [docs/diseno/decisiones.md](../docs/diseno/decisiones.md) no se reabren.

## Lo que no puedes ver desde el repo
- **Equipo:** Windows 11, Ryzen 9 de 8 núcleos, 47 GB de RAM, **sin GPU NVIDIA**, así que el LLM corre en CPU y es lento. Docker Desktop y `uv` están instalados, y Python 3.12 está disponible vía `uv`.
- **Ollama:** está instalado y sus modelos viven en `D:\ollama\models`. Si `qwen2.5:7b` o `bge-m3` no aparecen en `ollama list`, descárgalos con `ollama pull`.
- **Datos:** ya están descargados. **No los vuelvas a bajar.** La descarga de Electronics es parcial, y eso es una limitación conocida que va en el README.
- **Enriquecimiento:** en esta CPU cada reseña tarda unos 8–15 s, así que las ~3.000 tardarían de 7 a 12 h. Tú enriqueces solo la muestra de 120 reseñas más las noticias. Haz el enriquecimiento reanudable e idempotente y con opciones de muestra por mes y de límite, porque Opus lo usará después para la muestra de 600 y para la corrida nocturna completa.
- **Producto:** todo va en español, la interfaz y las respuestas. Las reseñas están en inglés, y las noticias en español.

## Cómo trabajar
- **Empieza con un esqueleto de punta a punta** (F07 en `features.json`): unas 100 reseñas → base → una pregunta respondida con citas en la terminal. Después amplía una funcionalidad a la vez, en el orden de `features.json`, saltando las que son de Opus.
- **Una funcionalidad pasa a `"passes": true` solo después de probarla como un usuario**, con evidencia (comando y salida) en `progreso.md`, y con un commit por funcionalidad.
- **Ambición:** se evalúan la recolección, el chatbot, la calidad del código, Docker y el análisis. Quiero manejo de errores real, estados vacíos y mensajes claros. Pero **nada de sobreingeniería**: la complejidad mínima que cumpla la especificación.
- **Avances:** da una línea al empezar y avances breves periódicos en el chat.
- **No te detengas a pedir confirmación.** Si algo no está definido, elige lo más simple y coherente con la arquitectura, anótalo en `progreso.md` y sigue.
- **Terminas cuando F01–F08, F10–F13 y F19 están en `true`.** No sigas con las de Opus. Al final, genera el costo con `python scripts/costo_sesion.py --modelo fable --salida docs/resultados/costo_construccion.md` (ya existe, no lo modifiques) y deja en `progreso.md` una **entrega para Opus**: qué construiste, los comandos para probarlo, la salida de la evaluación de las 6 preguntas, las decisiones que tomaste y lo que Opus debe saber para continuar (dónde engancha la interfaz, cómo lanzar el enriquecimiento con otra muestra).

---

## Notas para nosotros (no se pegan)
- Presupuesto objetivo de Fable: ~USD 20. Revisa `/cost` de vez en cuando; si se acerca, detenlo: hay un commit por funcionalidad y Opus retoma desde ahí.
- Si Fable se detiene antes de terminar, escribe: *"continúa con la siguiente funcionalidad pendiente de features.json"*.
- Para ver el avance sin interrumpirlo: abre `progreso.md`, `features.json` y `git log --oneline`.
