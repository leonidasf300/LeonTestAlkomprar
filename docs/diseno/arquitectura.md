# Arquitectura — AI Comprar SAS: percepción de clientes + chatbot

Documento de diseño consolidado a partir de [decisiones.md](decisiones.md). Es la base del prompt maestro.

**Alcance de la entrega (22 de diciembre):** todo corre en local con `docker compose`.
**Diseño preparado para la nube:** pasar a la nube es cuestión de configuración, no de reescribir código (sección 8). Solo se despliega si sobra tiempo.

---

## 1. Visión general

```
┌────────────── Ingesta (offline, en el PC) ──────────────┐
│ fuentes/<fuente>  →  Registro (esquema común)           │
│   amazon2023 (reseñas) · web_noticias (RSS, propio)     │
│   melisa (alternativa B) · scraping redes (futuro)      │
│        ↓ limpieza, ventana de fechas, muestreo,         │
│          mapeo de categorías                            │
│        ↓ enriquecimiento: sentimiento (LLM y            │
│          pysentimiento, comparados con las estrellas),  │
│          temas, promo                                   │
│        ↓ embeddings (bge-m3)                            │
└────────────────────────┬────────────────────────────────┘
                         ▼
        PostgreSQL + pgvector  (relacional + vectorial)
                         ▲
┌────────────────────────┴──── Consulta (app) ─────────────┐
│ pregunta → [LLM] extrae filtros (JSON)                   │
│          → [SQL] estadísticas fijas con esos filtros     │
│          → [pgvector] ejemplos similares con filtros     │
│          → [LLM] respuesta en español con citas          │
│ UI Streamlit: chat con citas + panel de tendencias       │
└──────────────────────────────────────────────────────────┘
```

## 2. Datos

| Aspecto | Decisión |
|---|---|
| Empresa | **AI Comprar SAS**, un retailer ficticio y configurable (`EMPRESA_NOMBRE`) |
| Fuente principal | Amazon Reviews 2023, categoría **Electronics**, solo reseñas con metadata de producto. Ver [datasets.md](../investigacion/datasets.md) |
| Ventana | **Julio a diciembre de 2022.** Mes 1 = julio … mes 6 = diciembre |
| Temporadas | T1 = meses 1–3 (Prime Day en julio) · T2 = meses 4–6 (Prime Early Access en octubre, Black Friday, Navidad) |
| Volumen | Muestra estratificada por mes y categoría de **~3.000 reseñas** para el enriquecimiento con LLM. El universo completo (~41.800) queda disponible para estadísticas sin LLM |
| Categorías | Las de Amazon se mapean a una taxonomía tipo Alkomprar: Computadores y tablets · Audio · TV y video · Celulares y wearables · Accesorios · Cámaras y seguridad · Otros |
| Interacción | `helpful_vote` funciona como proxy de interacción |
| Fuente 2: noticias | **Recolector propio por RSS de Google News** (`fuente=web_noticias`, `canal=noticia`): noticias sobre campañas, promociones y retail de tecnología en Colombia dentro de la misma ventana. Ver 2.1 |
| Alternativa B | MeLiSA (Mercado Libre, español, Colombia). No tiene fechas, así que habría que asignarlas y marcarlas `fecha_sintetica` |
| Futuro | Scraping respetuoso: sin login, sin evadir bloqueos, con autores anonimizados |

### Esquema común `Registro`
Toda fuente entrega exactamente esto. Lo que viene después no sabe de qué fuente salió el dato.

| Campo | Tipo | Nota |
|---|---|---|
| `id` | texto | Único por fuente, con la fuente como prefijo |
| `fuente` | texto | `amazon2023`, `melisa`, `scraping_…` |
| `fecha` | timestamp | — |
| `fecha_sintetica` | bool | `true` si la fecha fue asignada (MeLiSA) |
| `canal` | texto | `reseña_producto`, `red_social`, `noticia`… |
| `url` | texto, opcional | — |
| `autor_hash` | texto | Hash del autor; nunca se guarda el ID original |
| `titulo`, `texto` | texto | — |
| `idioma` | texto | `en`, `es` |
| `rating` | entero 1–5, opcional | Etiqueta real cuando existe |
| `interacciones` | entero, opcional | Por ejemplo, `helpful_vote` |
| `compra_verificada` | bool, opcional | — |
| `producto_id`, `producto_titulo`, `marca`, `precio` | opcionales | — |
| `categoria_origen` | texto | Categoría original de la fuente |
| `categoria` | texto | Taxonomía tipo Alkomprar |

Los campos derivados se calculan en la ingesta: `mes` (1–6) y `temporada` (1–2).

### 2.1 Recolector de noticias (recolección propia)

Cubre el componente "recolección de datos" del enunciado y aporta el contexto de **campañas y promociones** que las reseñas casi no tienen (pregunta 4).

| Aspecto | Decisión |
|---|---|
| Fuente | RSS de Google News: `https://news.google.com/rss/search?q=<consulta>+after:<desde>+before:<hasta>&hl=es-419&gl=CO&ceid=CO:es-419` |
| Consultas | Configurables en un archivo (por ejemplo `config/consultas_noticias.yaml`). Por defecto: Black Friday, Cyber Monday, Prime Day, Amor y Amistad, Navidad, descuentos en tecnología y retail de electrónica en Colombia (Alkomprar, Alkosto, Ktronix, Éxito, Falabella), **una consulta por mes de la ventana** para cubrir los 6 meses |
| Qué se guarda | Solo los campos del RSS: título, fecha, medio, enlace y descripción. **No se descarga el cuerpo del artículo** |
| Buenas prácticas | User-Agent identificable, pausa entre peticiones (≥ 2 s), caché local (`data/raw/noticias/`), deduplicación por enlace y título, y manejo de errores de red sin romper la ingesta |
| Volumen esperado | Decenas a pocos cientos de noticias (el RSS devuelve ~100 por consulta como máximo). Suficiente como contexto |
| Ventana | La misma del análisis (julio–diciembre de 2022), configurable. Con las fechas actuales recolecta noticias recientes, lo que demuestra que el sistema sirve con datos de hoy |
| Uso en el chatbot | Las noticias son **contexto del sector y de campañas**, no opiniones de clientes de AI Comprar SAS. El chatbot debe distinguirlas al citarlas ("según noticias del sector…") |
| Enriquecimiento | El mismo flujo: sentimiento, temas y promo o evento mencionado |

## 3. Enriquecimiento (por registro)

| Método | Qué produce |
|---|---|
| `llm` (Ollama `qwen2.5:7b`, salida JSON) | Sentimiento (`positivo`, `neutro`, `negativo`), temas (entrega, devolución, servicio al cliente, calidad, precio u oferta, funcionamiento…), si menciona una promoción o un evento (Prime Day, Black Friday…) y un resumen de una línea |
| `pysentimiento` | Sentimiento, como segunda opinión |
| `estrellas` | Etiqueta de referencia: 1–2 negativo, 3 neutro, 4–5 positivo |

- Se guarda **una fila por registro y por método**, para poder comparar.
- La comparación da exactitud y una matriz de confusión de cada método contra las estrellas. Es material para la sustentación.
- El texto en inglés lo procesan modelos multilingües. Las respuestas al usuario son en español.

## 4. Almacenamiento: PostgreSQL + pgvector

| Tabla | Contenido |
|---|---|
| `registros` | El esquema `Registro`, más `mes` y `temporada` |
| `enriquecimiento` | `registro_id`, `metodo`, `sentimiento`, `confianza`, `temas[]`, `promo`, `resumen` |
| `embeddings` | `registro_id`, `vector vector(1024)` (bge-m3), con índice HNSW |

- Postgres cumple dos roles: **base vectorial** (búsqueda semántica) y **base relacional** (estadísticas). No hace falta Chroma.
- Supabase es el mismo motor, así que la migración consiste en cambiar `DATABASE_URL`.

## 5. Chatbot: flujo fijo, sin agente

1. **Extracción de filtros (LLM, JSON):** `meses[]`, `temporada`, `temas[]`, `sentimiento`, `categoria` e intención (`opinion_general`, `ranking_productos`, `promociones`, `quejas`, `mejor_valorados`).
2. **Estadísticas (SQL fijo según la intención):**
   - distribución de sentimiento;
   - top temas de quejas;
   - top categorías y productos por volumen o interacción;
   - top promociones mencionadas.
3. **Ejemplos (pgvector):** los k más similares a la pregunta, con los mismos filtros.
4. **Respuesta (LLM):** en español, basada solo en los insumos de los pasos 2 y 3, con citas (fecha · fuente · extracto). Si no hay datos suficientes, lo dice.

¿Por qué no un agente ni un RAG simple?
- Un agente con un modelo 7B local es frágil.
- Un RAG simple no puede contar ni rankear.

El flujo fijo es robusto y responde las 6 preguntas del enunciado.

## 6. Configuración (todo por variables de entorno, `.env`)

| Variable | Local | Nube |
|---|---|---|
| `DATA_SOURCES` | `amazon2023,web_noticias` (lista; cada fuente se puede activar o desactivar) | Igual |
| `EMPRESA_NOMBRE` | `AI Comprar SAS` | Igual |
| `LLM_PROVIDER` | `ollama` | `anthropic` |
| `LLM_MODEL` | `qwen2.5:7b` | Un modelo Claude |
| `EMBEDDINGS_PROVIDER` | `ollama` (`bge-m3`) | `hf` (`bge-m3` en Hugging Face) |
| `DATABASE_URL` | Postgres del compose | Supabase |
| `OLLAMA_HOST` | `http://localhost:11434` o `host.docker.internal` | — |
| `ANTHROPIC_API_KEY` | — | Secreto |

Los proveedores de LLM y de embeddings se implementan detrás de una interfaz mínima con dos implementaciones cada uno. **Esa es la única abstracción que hace falta para la nube.**

## 7. Ejecución local (entrega)

`docker compose` levanta tres servicios:

| Servicio | Qué es |
|---|---|
| `db` | `pgvector/pgvector` (Postgres 16) |
| `ollama` | Ollama, solo CPU. Descarga `qwen2.5:7b` y `bge-m3` al iniciar |
| `app` | Python 3.12 + Streamlit |

- **Ingesta:** un comando reproducible que descarga, filtra, muestrea, enriquece, genera embeddings y carga la base. Es idempotente.
- **Desarrollo:** Ollama corre nativo en Windows (más rápido, quizá con aceleración en la iGPU). La app apunta a él con `OLLAMA_HOST`.
- **Datos crudos** en `data/`, fuera de git.

## 8. Despliegue en la nube (opcional, si sobra tiempo)

```
usuario ─▶ Streamlit Community Cloud ──▶ API de Claude
                 │
                 ├──▶ embedding de la pregunta (bge-m3 en Hugging Face)
                 └──▶ Supabase (Postgres + pgvector)
PC local (offline): ingesta → enriquecimiento → embeddings → carga a Supabase
```

| Opción de hosting | A favor | En contra |
|---|---|---|
| **Streamlit Community Cloud** ← recomendada | Gratis, el mismo código, despliega con cada push | Memoria limitada |
| Render, Railway o Fly.io | Despliegan **la misma imagen Docker** de la entrega | ~USD 5–7 al mes |
| Hugging Face Spaces | Gratis; puede servir también `bge-m3` | Se duerme por inactividad |
| Vercel | — | **Descartado**: no corre Streamlit ni Ollama; exigiría rehacer la interfaz |

**Pasos:**
1. Crear el proyecto en Supabase y aplicar el mismo esquema.
2. Cargar los datos procesados desde el PC.
3. Conectar el repo al hosting.
4. Configurar los secretos: `DATABASE_URL`, `ANTHROPIC_API_KEY`, `LLM_PROVIDER=anthropic` y `EMBEDDINGS_PROVIDER=hf`.

**Embedding de la pregunta:** debe salir del mismo modelo que los documentos. Lo más simple es `bge-m3` en un endpoint de Hugging Face; las otras opciones obligan a recalcular todos los vectores.

**Cuidados:**
- La API de Claude se paga por pregunta: conviene limitar el contexto y usar un modelo pequeño para extraer filtros.
- El plan gratis de Supabase pausa los proyectos inactivos.
- Una app pública necesita contraseña o un límite de preguntas.

## 9. Verificación ("Earth ≈ 365")

- **Script de evaluación** con las 6 preguntas del enunciado. Cada respuesta debe:
  - citar registros que existan en la base, dentro del filtro de fechas correcto;
  - coincidir con la verdad calculada por SQL; por ejemplo, el tema de queja n.º 1 del mes 5 debe aparecer en la respuesta.
- **Tabla de exactitud** del sentimiento (LLM vs pysentimiento vs estrellas).
- **Test de contrato:** cada fuente entrega `Registro` válidos.
- **Prueba de punta a punta:** `docker compose up` desde cero, ingesta y luego una pregunta respondida.
