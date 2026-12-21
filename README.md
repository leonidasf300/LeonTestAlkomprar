# AI Comprar SAS — Percepción de clientes y chatbot

Prueba técnica para el cargo de Analista de IA. La solución recolecta opiniones reales de clientes de un retailer de tecnología y noticias del sector, las analiza con un LLM local y ofrece al área de Mercadeo un **chatbot que responde en español con cifras y citas verificables** (fecha, fuente y extracto), además de un panel de tendencias por mes y temporada.

*AI Comprar SAS* es una empresa ficticia: los datos son reseñas reales de productos de electrónica en Amazon (julio–diciembre de 2022) y noticias reales de Colombia sobre campañas y promociones. Ver [Limitaciones](#limitaciones).

**Demo en línea:** https://aicomprar-percepcion.streamlit.app (misma base analizada; en la nube responde Claude Sonnet, ver [Despliegue en la nube](#despliegue-en-la-nube)). La solución principal corre en local con Ollama, como pide el enunciado.

**Presentación:** [docs/presentacion/index.html](docs/presentacion/index.html), un solo archivo que se abre en el navegador sin internet (flechas para avanzar, F pantalla completa, N notas del presentador).

## Qué hace

| Paso | Cómo | Dónde |
|---|---|---|
| **Recolectar** | Reseñas de Amazon Reviews 2023 (Electronics), con muestra estratificada de 500 por mes; noticias del sector con un recolector propio por RSS de Google News (caché, pausas, deduplicación) | `aicomprar/fuentes/` |
| **Enriquecer** | Un LLM local (`qwen2.5:7b` en Ollama) extrae sentimiento, temas, promoción mencionada y resumen, con JSON validado, reintentos y registro de fallos. El sentimiento se compara con pysentimiento y con las estrellas | `aicomprar/enriquecimiento.py`, `aicomprar/sentimiento.py` |
| **Guardar** | PostgreSQL + pgvector: base relacional para las estadísticas y base vectorial (`bge-m3`) para la búsqueda semántica | `sql/schema.sql`, `aicomprar/db.py` |
| **Responder** | Flujo fijo (no un agente libre): 1) el LLM extrae filtros e intención de la pregunta; 2) el código ejecuta consultas SQL fijas por intención y una búsqueda vectorial con esos filtros; 3) el LLM redacta solo con esos datos y el código garantiza las cifras clave y las citas | `aicomprar/chatbot/` |
| **Mostrar** | Streamlit: chat con citas desplegables, panel de tendencias, selector de modelo y modo voz opcional (dictar la pregunta y escuchar la respuesta) | `aicomprar/ui.py`, `aicomprar/voz.py` |
| **Medir el uso** | Cada pregunta del chat queda registrada (sin datos personales) con modelo, duración y resultado, con aviso opcional al celular | tabla `consultas`, `python -m aicomprar consultas`, `aicomprar/avisos.py` (ntfy) |
| **Evaluar** | Un script hace al chatbot las 6 preguntas del enunciado, calcula la respuesta correcta con SQL independiente y reporta PASA/FALLA | `aicomprar/eval.py` |

Gracias al paso 2, el chatbot responde preguntas de agregación ("¿cuáles fueron las **principales** quejas del mes 5?", "¿qué promociones generaron **mayor** interacción?"), que un RAG simple no puede responder bien.

## Requisitos de la prueba y dónde se cumplen

| Requisito del enunciado | Estado | Dónde |
|---|---|---|
| Código fuente en Python | ✅ | `aicomprar/`, `scripts/`, `tests/` (87 pruebas) |
| Base de información con fecha, fuente y contenido | ✅ | [entregables/base_procesada.csv](entregables/base_procesada.csv): 3.170 registros con sus etiquetas |
| Chatbot funcional local | ✅ | `uv run streamlit run aicomprar/ui.py`, con Ollama en el equipo; además, demo en línea |
| Docker (contenerización) | ✅ | [Dockerfile](Dockerfile) y [docker-compose.yml](docker-compose.yml): base de datos, Ollama y app |
| README con instalación, configuración, ejecución, requisitos, dependencias y limitaciones | ✅ | Este documento |
| Resultados: hallazgos, tendencias y oportunidades | ✅ | [docs/resultados/hallazgos.md](docs/resultados/hallazgos.md) |
| Las 6 preguntas de ejemplo | ✅ 6 de 6 | Evaluación automática sobre la base completa: [evaluacion_6_preguntas.md](docs/resultados/evaluacion_6_preguntas.md) |
| Dos temporadas (meses 1–3 y 4–6) | ✅ | Julio–septiembre y octubre–diciembre de 2022 (Prime Day, Black Friday, Navidad) |
| Recolección y procesamiento de datos | ✅ | Recolector propio de noticias por RSS, ingesta del dataset de reseñas y enriquecimiento con el LLM |
| Fuentes: redes sociales y anuncios | ⚠️ No incluidas | Requieren API con permisos o scraping con inicio de sesión, contrario a "respetar las condiciones de acceso". Se usaron fuentes web públicas; el diseño admite el canal `red_social` (ver [Limitaciones](#limitaciones)) |
| Percepción de la empresa en los últimos 6 meses | ⚠️ Sustituto | Empresa ficticia y reseñas reales de 2022; la empresa y la ventana se cambian por configuración (`EMPRESA_NOMBRE`, `VENTANA_INICIO`) |
| Uso de un LLM local (Ollama) | ✅ | `qwen2.5:7b` y `bge-m3` |
| Buenas prácticas: modularidad, manejo de errores | ✅ | Proveedores y fuentes intercambiables; errores claros en español, sin trazas en la interfaz |

## Arquitectura

```
 Amazon Reviews 2023 ─┐                         ┌─> SQL: estadísticas por intención ─┐
 (archivos locales)   ├─> ingesta ─> Postgres ──┤                                    ├─> LLM redacta ─> respuesta
 Google News RSS ─────┘   (Registro común)  + pgvector   └─> búsqueda vectorial filtrada ─────┘   con citas
                               │
                     enriquecimiento con LLM (sentimiento, temas, promoción)
```

- **Contrato común:** toda fuente entrega objetos `Registro` (`aicomprar/registro.py`) con fecha, fuente, canal, texto y metadatos; agregar una fuente nueva (por ejemplo, scraping de la web de la empresa) no cambia el resto del sistema.
- **Proveedores intercambiables:** `LLM_PROVIDER=ollama|anthropic`, `EMBEDDINGS_PROVIDER=ollama|hf` y `DATABASE_URL` como única configuración de la base. Pasar a la nube (Supabase + API de Claude) es cuestión de variables. Detalle en [docs/diseno/arquitectura.md](docs/diseno/arquitectura.md).

## Requisitos

- Python 3.12 y [uv](https://docs.astral.sh/uv/).
- Docker (Docker Desktop en Windows).
- [Ollama](https://ollama.com) con los modelos `qwen2.5:7b` (4,7 GB) y `bge-m3` (1,2 GB), si se ejecuta fuera de Docker.
- Unos 16 GB de RAM. No hace falta GPU: todo corre en CPU, aunque el LLM es lento (unos 8 s por reseña al enriquecer y de 40 a 110 s por respuesta del chatbot).

### Dependencias

Las dependencias de Python están fijadas en [pyproject.toml](pyproject.toml) y en `uv.lock`; `uv sync` las instala todas en `.venv/`.

| Paquete | Para qué |
|---|---|
| `streamlit` 1.68 | Interfaz: chat, panel de tendencias y componente de voz |
| `psycopg[binary]` 3.2 | Conexión a PostgreSQL + pgvector |
| `httpx` 0.28 | Llamadas a Ollama, a Hugging Face y al RSS de noticias |
| `pydantic` 2.10 | Validación del JSON que devuelve el LLM |
| `pyyaml` 6.0 | Consultas del recolector de noticias |
| `python-dotenv` 1.0 | Configuración desde `.env` |
| `anthropic` 2.23 | Proveedor opcional de LLM en la nube (`LLM_PROVIDER=anthropic`) |
| `pysentimiento` 0.7 (grupo `sentimiento`) | Comparación de métodos de sentimiento; instala PyTorch (CPU) y no va en la imagen de Docker |
| `pytest` 8.3 (grupo `dev`) | Pruebas |

Servicios externos al código: PostgreSQL 16 con pgvector (imagen `pgvector/pgvector:pg16`) y Ollama. El modo voz usa la Web Speech API del navegador (Chrome o Edge): el dictado necesita internet y la lectura usa las voces del equipo; no requiere paquetes adicionales.

La nube usa un archivo aparte, [nube/requirements.txt](nube/requirements.txt), con los mismos paquetes salvo pysentimiento y PyTorch.

### Datos de entrada

Los datos crudos no están en el repositorio. Se descargan de Hugging Face ([McAuley-Lab/Amazon-Reviews-2023](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023)) a `data/raw/amazon2023/`:

```bash
BASE=https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/resolve/main/raw
mkdir -p data/raw/amazon2023
curl -sL $BASE/review_categories/Electronics.jsonl | python scripts/exploracion/filtra_amazon.py data/raw/amazon2023/electronics_2022plus.jsonl
curl -sL $BASE/meta_categories/meta_Electronics.jsonl -o data/raw/amazon2023/meta_Electronics.jsonl
```

Los dos archivos son muy grandes: `filtra_amazon.py` guarda solo las reseñas desde 2022, y en ambos casos basta con una descarga parcial (se puede cortar con Ctrl+C; ver [Limitaciones](#limitaciones)). La primera ingesta guarda en caché la metadata de los productos de la ventana (`data/processed/`). Las noticias se recolectan solas al ingerir (`config/consultas_noticias.yaml`) y quedan en caché en `data/raw/noticias/`.

## Configuración

Copie `.env.example` a `.env` y ajuste lo necesario; todos los valores tienen un valor por defecto para la ejecución local.

| Variable | Por defecto | Uso |
|---|---|---|
| `EMPRESA_NOMBRE` | `AI Comprar SAS` | Nombre que usan la interfaz y las respuestas |
| `DATA_SOURCES` | `amazon2023,web_noticias` | Fuentes activas |
| `VENTANA_INICIO` / `VENTANA_MESES` | `2022-07-01` / `6` | Inicio y duración de la ventana de análisis (las temporadas son mitades de la ventana) |
| `DATABASE_URL` | `postgresql://aicomprar:aicomprar@localhost:5433/aicomprar` | Postgres local o Supabase |
| `LLM_PROVIDER` / `LLM_MODEL` | `ollama` / `qwen2.5:7b` | `anthropic` usa la API de Claude (`ANTHROPIC_API_KEY`) |
| `EMBEDDINGS_PROVIDER` / `EMBEDDINGS_MODEL` | `ollama` / `bge-m3` | `hf` usa `bge-m3` en Hugging Face (`HF_TOKEN`) |
| `OLLAMA_HOST` | `http://localhost:11434` | Servidor de Ollama |
| `MUESTRA_POR_MES` | `500` | Reseñas por mes que se cargan |
| `MIN_RESENAS_RANKING` | `20` | Mínimo de reseñas analizadas para que una categoría entre al ranking de mejor valoradas |
| `PRESENTACION_URL` | página de GitHub Pages del repositorio | Enlace del botón “Ver presentación” en la barra lateral; vacío lo oculta |
| `NTFY_TOPIC` / `NTFY_URL` | vacío / `https://ntfy.sh` | Aviso al celular con cada pregunta del chat (app [ntfy](https://ntfy.sh), suscrita a ese tema). Vacío lo apaga. Use un nombre aleatorio: quien lo conozca puede leer los avisos |

## Ejecución local

```bash
docker compose up -d db                       # Postgres + pgvector en el puerto 5433
uv sync                                       # dependencias (incluye pysentimiento para la comparación)
ollama pull qwen2.5:7b && ollama pull bge-m3

uv run python -m aicomprar ingestar           # 3.000 reseñas (500 por mes) y las noticias; idempotente
uv run python -m aicomprar enriquecer --por-mes 100   # muestra de 600 reseñas + noticias (~1,5 h en CPU); --por-mes 0 = todas (~7 h)
uv run python -m aicomprar indexar            # embeddings faltantes
uv run python -m aicomprar estado             # conteos por fuente y mes

uv run streamlit run aicomprar/ui.py          # interfaz en http://localhost:8501
```

Otros comandos útiles:

```bash
uv run python -m aicomprar preguntar "¿Cuáles fueron las principales quejas de los usuarios durante el mes 5?"
uv run python -m aicomprar buscar "la batería dura muy poco" --temporada 2 --sentimiento negativo
uv run python -m aicomprar comparar-sentimiento   # LLM vs pysentimiento contra las estrellas
uv run python -m aicomprar exportar               # entregables/base_procesada.csv
uv run python -m aicomprar consultas              # uso del chat: preguntas por día y las últimas preguntas
uv run python scripts/completar_enriquecimiento.py  # corrida nocturna: enriquece toda la base y regenera los resultados
```

Todos los pasos son reanudables: si se interrumpen, al relanzarlos continúan donde quedaron sin duplicar.

En la barra lateral de la interfaz:
- **Modelo del chat:** cambia entre los modelos de Ollama instalados (`ollama pull <modelo>` para agregar otros) y Claude Sonnet si `ANTHROPIC_API_KEY` está definida en `.env`; el proveedor se elige según el modelo. Cambia solo quién responde en la sesión: el análisis guardado y los embeddings no cambian. Cada respuesta indica qué modelo la escribió. Con la pregunta del mes 5, Claude responde en unos 14 s y qwen2.5 en CPU en cerca de un minuto.
- **Modo voz:** muestra un botón para dictar la pregunta y lee las respuestas en voz alta, con botón para detener.

## Ejecución con Docker

```bash
docker compose up -d --build
docker compose exec app python -m aicomprar preparar --muestra-por-mes 5 --enriquecer-por-mes 5   # demo rápida
# o la base completa de la demo: --muestra-por-mes 500 --enriquecer-por-mes 100 (unas 2 h en CPU)
```

La app queda en http://localhost:8501. El servicio `ollama-init` descarga los modelos la primera vez (unos 6 GB) en el volumen `ollama_models`. Para reutilizar una carpeta de modelos que ya existe, defina `OLLAMA_MODELS_DIR` (por ejemplo `OLLAMA_MODELS_DIR=D:/ollama/models`); los modelos que ya están no se vuelven a descargar, así que la carpeta solo se lee. La imagen de la app no incluye PyTorch: la comparación de sentimiento es un análisis que se ejecuta en el host.

## Despliegue en la nube

El enunciado no exige nube; se publicó una demo para que se pueda probar sin instalar nada. Es el mismo código, configurado con variables:

| Pieza | Local | Nube |
|---|---|---|
| Interfaz | Streamlit en el equipo | Streamlit Community Cloud, archivo principal `nube/streamlit_app.py` |
| Base | Postgres + pgvector en Docker | Supabase (Postgres + pgvector) |
| LLM del chat | Ollama `qwen2.5:7b` (40–110 s por respuesta) | Claude Sonnet 5.5 (`LLM_PROVIDER=anthropic`, unos 15 s) |
| Embeddings | Ollama `bge-m3` | `bge-m3` en Hugging Face (`EMBEDDINGS_PROVIDER=hf`); mismos vectores |

El análisis de las reseñas (sentimiento, temas, promociones) se hizo en local con Ollama y se copió tal cual: `uv run python scripts/copiar_a_nube.py` copia registros, enriquecimiento y embeddings, verifica los conteos y nunca toca el registro de uso. Ollama no puede correr en el plan gratuito de Streamlit (alrededor de 1 GB de RAM), por eso en la nube responde Claude.

Pasos: crear el proyecto en Supabase y activar la extensión `vector`; correr el script de copia con `DATABASE_URL_NUBE` (o con `secretos_nube.toml`, ignorado por git); crear la app en Streamlit Community Cloud (rama `main`, archivo `nube/streamlit_app.py`, Python 3.12) y pegar en *Secrets* las variables `LLM_PROVIDER`, `LLM_MODEL`, `ANTHROPIC_API_KEY`, `EMBEDDINGS_PROVIDER`, `HF_TOKEN` y `DATABASE_URL`. El gasto de la API de Claude se limita con un workspace propio con tope mensual en la consola de Anthropic.

## Evaluación

```bash
uv run python -m aicomprar.eval   # código de salida 0 = las 6 preguntas pasan
uv run pytest -q                  # pruebas (agregue -m "not ollama" para omitir la que usa el LLM real)
```

El script hace al chatbot las 6 preguntas del enunciado, calcula la verdad con consultas SQL propias y verifica, para cada respuesta: que esté en español, que tenga al menos 2 citas que existan en la base, que las fechas de las citas correspondan al periodo, y que incluya la cifra, el tema o la categoría correctos. Criterios en [docs/diseno/criterios_aceptacion.md](docs/diseno/criterios_aceptacion.md); resultado en [docs/resultados/evaluacion_6_preguntas.md](docs/resultados/evaluacion_6_preguntas.md).

## Entregables

| Entregable | Dónde |
|---|---|
| Código | `aicomprar/`, `scripts/`, `sql/`, `tests/` |
| Base procesada (fecha, fuente, contenido y etiquetas) | [entregables/base_procesada.csv](entregables/base_procesada.csv) |
| Chatbot local | `uv run streamlit run aicomprar/ui.py` o `docker compose up` |
| Demo en línea | https://aicomprar-percepcion.streamlit.app |
| Dockerfile y compose | [Dockerfile](Dockerfile), [docker-compose.yml](docker-compose.yml) |
| Resumen de hallazgos | [docs/resultados/hallazgos.md](docs/resultados/hallazgos.md) · PDF: [entregables/hallazgos.pdf](entregables/hallazgos.pdf) |
| Presentación de la sustentación | [docs/presentacion/index.html](docs/presentacion/index.html) |
| Evaluación de las 6 preguntas | [docs/resultados/evaluacion_6_preguntas.md](docs/resultados/evaluacion_6_preguntas.md) |
| Comparación de métodos de sentimiento | [docs/resultados/comparacion_sentimiento.md](docs/resultados/comparacion_sentimiento.md) |

## Limitaciones

- **Empresa ficticia y datos de otro mercado.** *AI Comprar SAS* no existe; las reseñas son de clientes de Amazon en Estados Unidos sobre productos de electrónica, usadas como sustituto de las opiniones de clientes de un retailer colombiano. Las conclusiones ilustran el método, no describen a una empresa real.
- **Reseñas en inglés.** El dataset está en inglés; el LLM las analiza en inglés y responde en español. Los extractos citados aparecen en el idioma original.
- **Año 2022.** El dataset llega hasta 2023 y su cobertura cae después de abril de 2023, así que la ventana es julio–diciembre de 2022: el mes 1 es julio (Prime Day) y la temporada 2 incluye Black Friday y Navidad.
- **Descarga parcial.** Se procesó una parte del archivo de reseñas de Electronics (unos 2,7 millones de 43,9 millones) y de la metadata; la muestra de 500 reseñas por mes sale de esa parte. Es suficiente para el análisis, pero no es el universo completo.
- **Análisis con IA en CPU.** El LLM local tarda unos 9 s por reseña: las 3.000 reseñas y 170 noticias se analizaron en dos tandas (600 durante la construcción y el resto con `scripts/completar_enriquecimiento.py`, unas 5,5 h de noche). En una instalación nueva, `enriquecer --por-mes 100` deja lista una muestra de 600 en ~1,5 h.
- **Sin redes sociales.** No se recolectan datos de redes sociales: el acceso a perfiles requiere APIs con permisos o scraping con inicio de sesión, que no corresponde a una prueba técnica. El contrato `Registro` ya admite el canal `red_social` para incorporarlas.
- **Noticias como contexto.** Las noticias del sector (Google News RSS, solo título, medio, fecha y enlace) muestran qué campañas hubo; no son opiniones de clientes ni tienen métricas de interacción. Algunos resultados del RSS no son pertinentes; no reciben etiqueta de promoción y no afectan los rankings.
- **Interacción.** La única métrica de interacción del dataset son los votos de utilidad (`helpful_vote`) de las reseñas; muy pocas reseñas mencionan promociones, así que la pregunta sobre promociones se apoya sobre todo en las noticias y la respuesta lo advierte.
- **Precisión del LLM local.** Un modelo de 7B puede interpretar de más o mezclar temas en la redacción. Por eso las cifras clave salen de SQL y el código las garantiza en la respuesta; la evaluación comprueba cifras, temas y citas, pero no detecta afirmaciones adicionales erróneas en la prosa.
- **Demo en línea.** En la nube responde Claude Sonnet y no el LLM local; las cifras salen de la misma base y del mismo SQL, pero la redacción puede variar. La evaluación de las 6 preguntas se hizo con el modelo local. El dictado por voz envía el audio al servicio de reconocimiento del navegador.
- **Licencia y cita del dataset.** Amazon Reviews 2023 se publica para investigación. Cita: Hou, Y., Li, J., He, Z., Yan, A., Chen, X., & McAuley, J. (2024). *Bridging Language and Items for Retrieval and Recommendation*. arXiv:2403.03952.

## Estructura

```
aicomprar/            paquete principal
  fuentes/            amazon2023 y web_noticias (contrato Registro)
  chatbot/            filtros → estadísticas SQL → búsqueda → respuesta citada
  ui.py               interfaz Streamlit
  voz.py              modo voz (dictado y lectura en el navegador)
  avisos.py           aviso por ntfy con cada pregunta del chat
  eval.py             evaluación de las 6 preguntas
config/               consultas del recolector de noticias
sql/schema.sql        esquema (Postgres + pgvector)
scripts/              corrida nocturna, copia a la nube, cifras de hallazgos, costo y exploración
nube/                 punto de entrada y dependencias para Streamlit Community Cloud
tests/                pruebas (pytest)
docs/
  contexto/           enunciado de la prueba (solo local, no se publica)
  diseno/             arquitectura, decisiones y criterios de aceptación
  investigacion/      datasets evaluados
  resultados/         evaluación, comparación de sentimiento, hallazgos y costo
  presentacion/       diapositivas de la sustentación (HTML autocontenido)
  proceso/            lista de funcionalidades, bitácora y prompt maestro de la construcción
entregables/          base procesada
data/                 datos crudos y procesados (no se suben a git)
```

## Cómo se construyó

El diseño se discutió y se cerró en [docs/diseno/](docs/diseno/). La construcción se hizo con Claude Code en dos fases, con una lista de funcionalidades verificables ([features.json](docs/proceso/features.json)) y una bitácora con la evidencia de cada una ([progreso.md](docs/proceso/progreso.md)):

1. **Claude Fable 5.2** construyó el núcleo (datos, enriquecimiento, búsqueda, chatbot y evaluación) a partir de un [prompt maestro](docs/proceso/prompt_maestro.md).
2. **Claude Opus 5.5** construyó el resto (interfaz, tendencias, proveedores de nube, Docker, export, documentación), luego la voz, el selector de modelo, el registro de uso y el despliegue en la nube, y verificó el conjunto.

El costo de construcción está en [docs/resultados/costo_construccion.md](docs/resultados/costo_construccion.md). Plan de trabajo en [PLAN.md](PLAN.md).
