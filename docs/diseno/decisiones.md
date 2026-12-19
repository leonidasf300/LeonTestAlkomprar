# Decisiones del proyecto

Todas las decisiones están **cerradas** (2026-12-18). Arriba está el resumen; abajo, el historial de cada discusión con tus respuestas textuales. El diseño consolidado está en [arquitectura.md](arquitectura.md).

## Resumen

| # | Tema | Decisión |
|---|---|---|
| D1 | Datos | **Amazon Reviews 2023 Electronics**, julio–diciembre de 2022, muestra de ~3.000 reseñas. Alternativa B: MeLiSA |
| P3 | Ventana | Julio–diciembre **de 2022**. T1 = meses 1–3, T2 = meses 4–6 |
| P2 | Verificación | Sin tendencias plantadas: la verdad de referencia se calcula por SQL sobre los datos reales |
| D2 | Empresa | **AI Comprar SAS**, configurable |
| P6 | Scraping | Pospuesto, como fuente futura |
| P7 | Fuentes | Esquema común `Registro` con fuentes intercambiables (`DATA_SOURCE`) |
| D3 | Base de datos | **PostgreSQL + pgvector** en local; preparada para Supabase |
| P9 | Sentimiento | LLM + pysentimiento, comparados contra las estrellas |
| D4 | Chatbot | Flujo fijo: filtros → SQL + pgvector → respuesta citada |
| P11 | Interfaz | Streamlit: chat con citas + panel de tendencias |
| P12 | Modelos | `qwen2.5:7b` + `bge-m3`, en Ollama |
| P13 | Python | 3.12 |
| P14 | Ollama | Nativo en Windows para desarrollar; en `docker compose` para la entrega |
| — | Nube | Opcional, si sobra tiempo: Streamlit Cloud + Supabase + API de Claude. Vercel descartado |
| D5 | Prompt maestro | En español |

---

## ⚠️ Plazo

**Respuesta (P15):**
> Submit presentation, code, and tools via email reply, copying Santiago Gomez Rubio by Dec 22 at 4:00 PM.
> Present in person on Dec 23 at 2:00 PM, arriving 15 mins early.

| Día | Trabajo |
|---|---|
| **Jue 18** | Cerrar decisiones y escribir el prompt maestro |
| **Vie 19** | Fable 5.2 construye la prueba de concepto; instalar Ollama y Docker |
| **Sáb 20** | Evaluar contra los criterios e iterar con Opus |
| **Dom 21** | Análisis de resultados, Docker probado desde cero, README. Nube solo si sobra tiempo |
| **Lun 22** | Presentación y ensayo; **enviar antes de las 4:00 PM** |
| **Mar 23** | Sustentación presencial a las 2:00 PM (llegar 1:45 PM) |

## Entorno revisado (2026-12-18)

| Elemento | Estado |
|---|---|
| Equipo | ASUS Vivobook S16, AMD Ryzen 9 270 (8 núcleos / 16 hilos), 47 GB de RAM |
| GPU | AMD Radeon 780M integrada, sin NVIDIA: el LLM corre en CPU, quizá con Vulkan |
| Disco | C: 43 GB libres · D: 574 GB libres |
| Python | 3.14.6 instalado; el proyecto usará 3.12 |
| Ollama | No instalado |
| Docker | CLI 29.6.1 instalado, daemon apagado |

---

## Historial de decisiones

### P2. Tendencias plantadas → **reemplazada**
**Respuesta:** a

Con MeLiSA, la idea era plantar tendencias al asignar fechas. Al cambiar a Amazon 2023, con fechas reales (D1), **ya no hace falta**: la verdad de referencia se calcula por SQL sobre los datos (por ejemplo, el top de quejas del mes 5) y se verifica que el chatbot la reporte.

### P3. Ventana de tiempo → **julio a diciembre de 2022**
**Respuesta:** a (julio a diciembre)

El año se ajustó de 2026 a **2022** porque el dataset termina en septiembre de 2023 y es escaso desde abril de 2023.
- Temporada 1 (meses 1–3): julio a septiembre, con Prime Day en julio.
- Temporada 2 (meses 4–6): octubre a diciembre, con Prime Early Access, Black Friday y Navidad.

### P6. Scraping → **pospuesto**
**Respuesta:** luego lo miramos, por ahora hugging face

Propuesta para después: web abierta, YouTube por API y noticias por RSS. Sin login, sin evadir bloqueos y con autores anonimizados.

### P7. Esquema común con fuentes intercambiables → **sí**
**Respuesta:** si, asumo que es una buena opción.

Ver la sección 2 de [arquitectura.md](arquitectura.md).

### P9. Sentimiento y temas → **C) LLM + clasificador, comparados**
**Respuesta:** podemos usar varias estrategias y compararlas. sin embargo podemos empezar con C, y creo que la db debe venir marcada,

Amazon 2023 viene marcada con `rating` (1–5 estrellas): 1–2 negativo, 3 neutro, 4–5 positivo. Se mide la exactitud del LLM (qwen2.5) y de pysentimiento contra las estrellas.

### P11. Interfaz → **Streamlit**
**Respuesta:** a

### P12. Modelos → **`qwen2.5:7b` + `bge-m3`**
**Respuesta:** a

Se mide la velocidad en CPU y, si alcanza, se sube a 14B.

### P13. Python → **3.12**
**Respuesta:** a

### P14. Ollama → **las dos**
**Respuesta:** c

Nativo en Windows para desarrollar; en `docker compose` (app + Ollama + Postgres) para la entrega.

---

### D1 (P1 + P5). ¿Qué datos usa la prueba de concepto? → **Amazon 2023 Electronics**

**Tu respuesta (P1):**
> Me gustan las de Hugging Face, melisa, amazon reviews multi y amazon reviews.
> Podemos empezar con melisa sin la capa sintetica, ¿que sentido tiene la capa sintetica?
> ¿podriamos revisar los productos de alkomprar y comparalos con melisa para hacer un approach que sirva a alkomprar?

**Tu respuesta (P5):**
> creo que no necesitaremos sinteticos, de momento.

**Comentario de Claude:** MeLiSA no tiene fechas, así que sin una capa de fechas asignadas no se pueden responder 4 de las 6 preguntas del enunciado. La propuesta era usar texto real de MeLiSA, asignarle solo fechas y mapear sus reseñas a la taxonomía de Alkomprar.

**Respuesta final:** empezar con Amazon 2023 en inglés, con datos reales y fechas. Alternativa B: MeLiSA.

**Evaluación:** ver [datasets.md](../investigacion/datasets.md). En resumen:
- Electronics se parece a Alkomprar; Appliances no, porque son casi todo repuestos.
- La descarga quedó parcial, pero alcanza: 41.792 reseñas con metadata entre julio y diciembre de 2022, unas 7.000 por mes.
- Las estrellas sirven de etiqueta y `helpful_vote` de interacción.
- Limitaciones: inglés, licencia no declarada y descarga parcial.

**Decisión:**
1. Amazon 2023 Electronics, julio–diciembre de 2022, solo reseñas con metadata. Muestra estratificada de ~3.000 para el LLM.
2. Mapeo de categorías de Amazon a una taxonomía tipo Alkomprar.
3. MeLiSA como alternativa B, para demostrar el cambio de fuente si alcanza el tiempo.
4. Un script reproducible de descarga y filtrado.

### D2 (P4). Nombre de la empresa → **AI Comprar SAS**

**Tu respuesta:**
> c esta es mi idea "AI comprar SAS", miremos opciones mezclando AI, alkomprar, Leon Serna (mi nombre).

Opciones que se consideraron: KomprAI SAS, AIkomprar SAS (riesgo de parecer suplantación), Serna Komprar SAS, LeoKompra SAS y AI Comprar SAS.

**Respuesta final:** AI Comprar SAS

### D3 (P8). Base de datos → **PostgreSQL + pgvector en local**

**Tu respuesta:**
> creo que b es más conocida para mi, pero escucho opiniones.
> Tengo la idea de supabase y vercel para escalar a la nube, pero si se vuelve complejo lo corremos en local.

**Comentario de Claude:**
- Supabase *es* PostgreSQL + pgvector, así que migrar consiste en cambiar `DATABASE_URL`.
- Vercel no corre Streamlit ni Ollama.
- La suscripción de Claude sirve para construir con Claude Code; la app usa los **créditos de la API Console** solo en la nube (`LLM_PROVIDER=anthropic`).
- Nube recomendada: Streamlit Community Cloud + Supabase + API de Claude.

**Respuesta final:** de momento todo en local.

El diseño queda preparado para la nube (sección 8 de [arquitectura.md](arquitectura.md)).

### D4 (P10). Tipo de chatbot → **flujo fijo**

**Tu respuesta:**
> creo que B es más robusta, ¿que opinas?

**Comentario de Claude:**
- Un agente libre es frágil con un modelo 7B.
- Un RAG simple no puede contar ni rankear.
- Propuesta: el LLM extrae filtros, el código ejecuta siempre SQL y pgvector, y el LLM redacta la respuesta con citas.

**Respuesta final:** ok, pero en las instrucciones hablaron de db vectorial, ¿estamos olvidando algo?

**Comentario de Claude:** no falta nada. **pgvector es la base vectorial**, y el enunciado la menciona como herramienta permitida, no obligatoria. Postgres + pgvector cumple los dos roles, vectorial y relacional, así que no hace falta Chroma.

### D5 (P16). Idioma del prompt maestro → **español**

**Tu respuesta:**
> ¿recomendación?

**Respuesta final:** ok, aunque pensaba que español gasta mas tokens que ingles, lo vi en un reporte.

**Comentario de Claude:** es cierto, el español gasta entre un 20 % y un 40 % más de tokens. En un prompt de unos 1.500 tokens es despreciable frente a una sesión de construcción. Donde sí importa es en las instrucciones internas del chatbot cuando usa la API de pago; esas pueden ir en inglés, pidiendo la respuesta en español.
