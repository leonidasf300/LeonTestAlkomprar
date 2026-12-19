# Prompt maestro — construcción de la prueba de concepto con Claude Fable 5.2

**Cómo lanzarlo:** en Claude Code, en `d:\DPythonProjects\AlkomprarTest` y en la rama `poc-fable` (ya creada), ejecuta `/model fable`, sube el effort a alto y escribe: *"Lee prompts/prompt_maestro.md y ejecútalo."*

> **Fable:** este archivo es tu encargo. Tu tarea es todo lo que está entre las dos líneas horizontales de abajo. Trabaja en la rama `poc-fable`, que ya existe (compruébalo con `git branch --show-current`). Las notas al final del archivo son para las personas: ignóralas.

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

**Entrega de esta corrida: la prueba de concepto funcionando en local, de punta a punta.** Al terminar, con `docker compose up` (y también con el comando local documentado), la app abre en `http://localhost:8501`, responde en español con citas y muestra el panel de tendencias, sobre las 600 reseñas enriquecidas más las noticias. Completar el enriquecimiento del resto de la base después es solo agregar datos con un comando ya probado, sin tocar código. Nada de lo que entregues puede depender de ese paso para funcionar.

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
- **Enriquecimiento:** en esta CPU cada reseña tarda unos 8–15 s, así que las ~3.000 tardarían de 7 a 12 h. **Desarrolla con unas 100.** Después enriquece en segundo plano **solo una muestra de 100 reseñas por mes (600) más las noticias**, con un presupuesto de 2–3 h, mientras avanzas con la interfaz, Docker y la documentación. Todo lo demás (evaluación, hallazgos, export) se calcula sobre lo enriquecido. **No enriquezcas la base completa:** deja listo `scripts/completar_enriquecimiento.py`, que se lanzará de noche después de que termines. Debe enriquecer los pendientes de forma reanudable, generar los embeddings que falten, regenerar la evaluación de las 6 preguntas, la tabla de sentimiento y el export, y escribir su avance en `logs/`. Documenta en el README cómo lanzarlo.
- **Producto:** todo va en español, la interfaz y las respuestas. Las reseñas están en inglés, y las noticias en español.

## Cómo trabajar
- **Empieza con un esqueleto de punta a punta** (F07 en `features.json`): 100 reseñas → base → una pregunta respondida con citas en la terminal. Después amplía una funcionalidad a la vez, en el orden de `features.json`.
- **Una funcionalidad pasa a `"passes": true` solo después de probarla como un usuario**, con evidencia (comando y salida) en `progreso.md`, y con un commit por funcionalidad.
- **Ambición:** se evalúan la recolección, el chatbot, la calidad del código, Docker y el análisis. Quiero manejo de errores real, estados vacíos y mensajes claros. Pero **nada de sobreingeniería**: la complejidad mínima que cumpla la especificación.
- **Avances:** da una línea al empezar y avances breves periódicos en el chat.
- **No te detengas a pedir confirmación.** Si algo no está definido, elige lo más simple y coherente con la arquitectura, anótalo en `progreso.md` y sigue.
- **Terminas cuando todas las entradas de `features.json` están en `true`**, y la última (F25) es la verificación final de que la prueba de concepto funciona en local. Al final, genera el costo de la construcción con `python scripts/costo_sesion.py --modelo fable --salida docs/resultados/costo_construccion.md` (ya existe, no lo modifiques) y deja un resumen en `progreso.md`, con los comandos exactos para la demo: qué se construyó, la evidencia de la evaluación de las 6 preguntas, las limitaciones y lo que harías después.

---

## Notas para nosotros (no se pegan)
- Si Fable se detiene antes de terminar, escribe: *"continúa con la siguiente funcionalidad pendiente de features.json"*.
- Para ver el avance sin interrumpirlo: abre `progreso.md`, `features.json` y `git log --oneline`.
