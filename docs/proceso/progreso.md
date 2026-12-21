# Build progress

Build log of the proof of concept. Each finished feature adds an entry: what was done, how it was verified (command and output excerpt) and what is next.

## Initial state (preparation)
- Spec, criteria and `features.json` are ready: 25 features, all `"passes": false`.
- **Environment:**
  - Python 3.12 available through `uv`.
  - Docker Desktop running.
  - Ollama installed (`%LOCALAPPDATA%\Programs\Ollama\ollama.exe`, server at `localhost:11434`), with `qwen2.5:7b` and `bge-m3` in `D:\ollama\models` (5.5 GB).
  - `pgvector/pgvector:pg16` image already pulled.
  - Measured CPU speed with `qwen2.5:7b`: ~87 tokens/s prompt processing and ~11 tokens/s generation. One review takes ~8–15 s (generation dominates), so 3,000 reviews take ~7–12 h. To shorten it: compact JSON with no explanations and a fixed instruction prompt, to reuse Ollama's prompt cache.
- **Data already downloaded** in `data/raw/amazon2023/`:
  - `electronics_2022plus.jsonl`: Electronics reviews from 2022-01 on, partial download;
  - `meta_Electronics.jsonl`: metadata, partial, the last line may be truncated (skip it);
  - `appliances_2022plus.jsonl` and `meta_appliances_window.jsonl`: not used as the main source.
- Next step: F01.

## F01 — Project base (done)
- `pyproject.toml` (pinned deps, `uv.lock`), Python 3.12 venv with `uv`, package `aicomprar/`, `.env.example` with every variable of arquitectura.md §6 plus the window and sample settings, `.gitignore` (the old one had a BOM that broke its first pattern).
- Settings live in `aicomprar/config.py`; defaults equal the local setup, so no `.env` is needed to develop.
- **Verified:** `uv run python -c "import aicomprar; ..."` → `aicomprar 0.1.0 | julio de 2022 a diciembre de 2022 (meses 1 a 6) | ('amazon2023', 'web_noticias')`.

## F02 — Database (done)
- `docker-compose.yml` with the `db` service (`pgvector/pgvector:pg16`) and `sql/schema.sql` mounted in `docker-entrypoint-initdb.d`; the schema is idempotent and `python -m aicomprar init-db` applies it anywhere (Supabase included).
- **Decision:** the db publishes host port **5433** (`DB_PORT`) because 5432 is often taken by a local Postgres. `enriquecimiento` has two columns beyond the spec: `error` (flags failed rows, excluded from statistics) and `creado_en`.
- **Verified:** `docker compose up -d db` then `docker compose exec -T db psql -U aicomprar -d aicomprar -c "\dt" -c "\dx vector" -c "\d embeddings"` → tables `embeddings`, `enriquecimiento`, `registros`; extension `vector 1.0.0`; `vector vector(1024)` with index `embeddings_vector_hnsw hnsw (vector vector_cosine_ops)`.

## F03 — Registro contract (done)
- `aicomprar/registro.py`: pydantic `Registro` (extra fields forbidden); `mes` and `temporada` are derived from `fecha` and the configured window, and a date outside the window is rejected.
- `tests/test_contrato_fuentes.py`: the same contract check runs for every registered source over small fixtures (no network, no data needed) and over the real local data of the active sources.
- **Verified:** `uv run pytest -q` → `15 passed`.

## F04 — amazon2023 source (done)
- Reads reviews + metadata from `data/raw/amazon2023`, keeps the window and only reviews with metadata, drops exact duplicates and reviews under 20 characters, hashes the author, maps Amazon paths to the 7-category taxonomy and samples by month and category (proportional, 3 % floor per category, deterministic by id hash).
- The 1 GB metadata file is scanned once and cached trimmed in `data/processed/amazon2023_meta_ventana.jsonl` (delete it to rebuild).
- **Note:** the local data now has 137,592 reviews in the window and 62,478 with metadata (more than the 41,792 in datasets.md, the metadata download went further). 10 % of them have no Amazon category and map to "Otros".
- **Verified:** `uv run python -m aicomprar ingestar` →
  ```
  amazon2023: 137592 reviews in the window, 62478 with metadata
  Fuente amazon2023: 3000 registros cargados
    por mes: 1 500 · 2 500 · 3 500 · 4 500 · 5 500 · 6 500
    por categoría: Accesorios 1753 · Audio 427 · Otros 389 · Cámaras y seguridad 161 · Computadores y tablets 90 · TV y video 90 · Celulares y wearables 90
  ```

## F05 — web_noticias collector (done)
- Google News RSS, 8 queries in `config/consultas_noticias.yaml` × 6 window months, 5 news kept per query and month. Stores RSS fields only (the outlet goes in `marca`), identifiable User-Agent, 2 s pause, cache per query and month in `data/raw/noticias/`, deduplication by link and title, items dated outside the window dropped.
- Network errors are logged and skipped. Google answered one request with **429**; the collector now stops requesting for the rest of the run when that happens and the next run fetches only what is missing.
- **Verified:** first run `uv run python -m aicomprar recolectar` → `Noticias recolectadas: 172 ... peticiones de red: 48 · respuestas desde caché: 0 · errores: 0` (1m55s). After replacing one noisy query, second run → `Noticias recolectadas: 170 dentro de la ventana ... peticiones de red: 0 · respuestas desde caché: 48 · errores: 0 · duplicadas descartadas: 13` (1.3 s), 21–30 per month.
- **Known limitation:** some results are off-topic (the RSS search is fuzzy); enrichment labels them with no promotion, so they do not affect the promotion statistics.

## F06 — Idempotent load (done)
- `db.guardar_registros` upserts by `id` (`ON CONFLICT (id) DO UPDATE`).
- **Verified:** `uv run python -m aicomprar ingestar` twice → both runs end with `Total en la base: amazon2023 3000 · web_noticias 170`.

## F07 — End-to-end skeleton (done)
- Thin path first, on ~100 reviews: 3,000 reviews loaded, **102 enriched** (17 per month, `enriquecer --por-mes 17 --fuentes amazon2023`, 8.6 s per record, 0 failed), their embeddings indexed (33 s), and one question answered in the terminal. Modules: `proveedores.py` (LLM and embeddings behind a minimal interface, Ollama implementation), `enriquecimiento.py`, `busqueda.py`, `chatbot/` (filters → SQL statistics → vector search → cited answer) and the CLI commands `enriquecer`, `indexar`, `buscar`, `preguntar`, `estado`.
- **Verified:** `uv run python -m aicomprar preguntar "¿Cuáles fueron las principales quejas de los usuarios durante el mes 5?"` (39 s) →
  ```
  Filtros (llm): intención=quejas · periodo=noviembre de 2022 (mes 5) · sentimiento=negativo

  Las principales quejas de los usuarios en noviembre de 2022 (mes 5) se centraron en el funcionamiento (3 reseñas), la calidad (1 reseña) y el diseño (1 reseña). Según las reseñas, los clientes reportaron problemas de durabilidad en accesorios [1], volumen insuficiente en auriculares [2] y zips defectuosos en mochilas [3].

  Citas:
  [1] 2022-11-30 · amazon2023 (reseña de cliente) · "Easy set up, but durability an issue.. I ordered this product July 5, 2022. ..." · id amazon2023:705b9193658adff0
  [2] 2022-11-17 · amazon2023 (reseña de cliente) · "More quiet than expected. The volume doesn’t go up high enough." · id amazon2023:f4c547ece26ff5f9
  [3] 2022-11-15 · amazon2023 (reseña de cliente) · "Unzips. This is a dull looking backpack and the zip gets undone as soon as you put anything in the bag." · id amazon2023:d9f68ee68c024ecc
  ```
  The 3 cited ids exist: `SELECT count(*) FROM registros WHERE id IN (...)` → `3`.

## F08 — LLM enrichment (done)
- `aicomprar/enriquecimiento.py`: fixed English instructions (prompt cache), compact JSON `{"s","t","p","r"}` constrained by a JSON Schema (Ollama structured output) and validated with pydantic; closed lists for topics (10) and promotions (9 + none). The star rating is **not** sent to the LLM, so the F09 comparison is fair.
- Invalid JSON: 2 retries, then the row is stored with default values (`neutro`, no topics) and an `error` text, logged at ERROR and excluded from statistics; `--reintentar-fallidos` reprocesses them. If Ollama is down the run stops with a clear message instead of flagging everything.
- **Sample:** `--por-mes N` takes N reviews per month, proportional by star bucket (1–2, 3, 4–5); the ranking is fixed, so `--por-mes 100` contains the 20 already done. `--por-mes 0` = all reviews. News are always included. `--limite` caps one run; `--fuentes` restricts sources. One commit per record.
- **Verified (real interruption):** `enriquecer --por-mes 20` started with `188 pending in the sample`; the process was killed after 6 records (`filas 108 · registros_distintos 108`); relaunching printed `182 pending in the sample` and continued (`filas 114 · registros_distintos 114 · fallidos 0`). Failed records: `uv run pytest -q tests/test_enriquecimiento.py` → `4 passed` (resumable without duplicates, invalid JSON → 3 attempts → flagged row + log line, proportional nested sample, Ollama down → clear message).
- Speed on this CPU: 8.6 s per review.

## Data quality pass after the first evaluation (amends F04)
- Reviewing the first 6-question run showed "Otros" in the top categories: 13 % of the sample had no Amazon category path, mostly Amazon and Apple devices (Fire tablets, Echo, iPad). Those products are now mapped by **product title** (`categoria_por_titulo`: the keyword that appears first decides). Review text is cleaned of `<br />` and `[[VIDEOID:...]]` placeholders.
- Re-ingested; because the sample is stratified by category, 94 reviews left the sample and 94 entered. The stale ones were deleted with a one-off statement (`DELETE FROM registros WHERE fuente='amazon2023' AND id <> ALL(<ids of the new sample>)`); none of them was enriched, since both samples follow the same id-hash order. `ingestar` never deletes on its own.
- **Verified:** `uv run python -m aicomprar ingestar --fuentes amazon2023` → 500 per month; `Accesorios 1835 · Audio 520 · Cámaras y seguridad 220 · Computadores y tablets 127 · TV y video 117 · Otros 91 · Celulares y wearables 90`. Contract and mapping tests pass.

## F10 — Embeddings and filtered search (done)
- `aicomprar/busqueda.py`: `indexar` embeds every record without a vector (bge-m3 via Ollama, batches of 16, enriched first, resumable); `buscar(conn, consulta, FiltrosBusqueda, k)` orders by cosine distance in pgvector with filters for months, season, sentiment, category, source, channel, topics, promotion and product. `SET LOCAL hnsw.iterative_scan = 'relaxed_order'` keeps the HNSW index returning k rows under selective filters.
- **Verified:** all 3,170 records indexed (`estado` → `total 3170 · enriquecidos 290 · fallidos 0 · embeddings 3170`; ~3 records/s). Spanish queries find English reviews and respect the filters:
  ```
  $ uv run python -m aicomprar buscar "la batería dura muy poco" --temporada 2 --sentimiento negativo -k 3
  0.550 · 2022-10-24 · mes 4 · amazon2023 · Accesorios · negativo · The unit melted as soon as we put batteries in it ...
  0.549 · 2022-10-14 · mes 4 · amazon2023 · Accesorios · negativo · Not able to handle use. This product got hot really easy ...
  0.538 · 2022-10-23 · mes 4 · amazon2023 · Celulares y wearables · negativo · Stopped syncing. It started off great, but within a couple of months ...
  $ uv run python -m aicomprar buscar "descuentos de Black Friday en televisores" --fuente web_noticias --mes 5 -k 3
  0.674 · 2022-11-24 · mes 5 · web_noticias · Otros · positivo · Consejos para elegir el televisor ideal en la semana de Blue Friday - samsung.com ...
  ```
  `uv run pytest -q tests/test_busqueda.py` → `2 passed` (month, season, sentiment, category and source filters; idempotent indexing).

## F11 — Filter and intent extraction (done)
- `aicomprar/chatbot/filtros.py`: the LLM returns JSON (months, season, topics, sentiment, category, intent) constrained by a schema and validated with pydantic. The code then **validates it against the question**: explicit time expressions ("mes 5", "meses 3 y 4", "del mes 2 al 4", "primera temporada", month names) are parsed deterministically and win; topic, category and sentiment filters are kept only if a word of the question backs them (a 7B model over-fills them). Periods outside the window (other years, "mes 9", months not in the window) set `fuera_de_ventana`. If the LLM output is invalid after one retry, the rule-based extraction alone is used (`origen="reglas"`).
- **Verified:** `uv run pytest -q tests/test_filtros.py` → `16 passed`, including `test_las_6_preguntas_del_enunciado_con_el_llm_real` (real qwen2.5:7b, 45 s): Q1 → opinion_general [1]; Q2 → opinion_general [1,2,3]; Q3 → ranking_productos [3,4]; Q4 → promociones []; Q5 → quejas [5]; Q6 → mejor_valorados []; no invented topics or categories.

## F12 — Fixed SQL statistics per intent (done)
- `aicomprar/chatbot/estadisticas.py`: sentiment distribution, top topics by sentiment (complaints), top categories and products by volume and interaction, top promotions or events (reviews vs news), best-rated categories with a minimum of reviews (`MIN_RESENAS_RANKING`). One builder per intent returns the figures, the Spanish block for the LLM, the key facts the answer must contain and a deterministic summary sentence.
- **Decisions:** sentiment, topics and promotions use only LLM-enriched rows without error; volume and interaction use every loaded review; news never count as customer opinions (they only appear in promotion statistics, split from reviews). Named events lead the promotion ranking and generic "oferta o descuento" mentions are reported apart.
- **Verified:** `uv run pytest -q tests/test_estadisticas.py` → `6 passed` against a known dataset (failed and non-enriched rows excluded, ties and minimums checked).

## F13 — Cited answer in Spanish (done)
- `aicomprar/chatbot/respuesta.py` and `flujo.py`. `responder(pregunta)` returns a `Respuesta` (text, `citas`, filters, period, raw statistics, `suficiente`). The LLM gets the statistics block, numbered sources (customer review vs industry news, date, product, excerpt) and the key-figures sentence to open with. The code then normalizes grouped citations (`[1, 3]`, `[1-3]`), removes citation numbers that do not exist, appends the SQL key figures if the LLM left any out, guarantees at least 2 citations, and one news item for promotion questions.
- Examples per intent: complaints → negative reviews; best rated → positive reviews of the top 2 categories; product ranking → one review of each top product; promotions → reviews and news that mention a promotion; general opinion → 3 positive, 2 negative, 1 neutral.
- "No hay datos suficientes": period outside the window, no enriched reviews for the filter, or nothing to cite. The LLM is not called in those cases.
- **Verified:**
  ```
  $ uv run python -m aicomprar preguntar "¿Qué opinó la gente sobre la empresa en marzo de 2023?"
  No hay datos suficientes para responder: la pregunta se refiere a un periodo fuera de la ventana de análisis. La base cubre julio de 2022 a diciembre de 2022 (meses 1 a 6) y solo incluye los registros ya cargados y analizados.
  ```
  Citations show date and source (see F07 and the evaluation report: `[1] 2022-11-30 · amazon2023 (reseña de cliente) · "..." · id ...`, `[2] 2022-11-29 · web_noticias (noticia del sector, samsung.com) · "..."`). `uv run pytest -q tests/test_chatbot.py` → `10 passed`.

## F19 — Evaluation of the 6 assignment questions (done)
- `aicomprar/eval.py` (`python -m aicomprar.eval` or `python -m aicomprar evaluar`): asks the 6 questions through `responder`, computes the ground truth with its own SQL (it does not import the chatbot's statistics module), checks every criterion of `criterios_aceptacion.md`, prints a PASS/FAIL table, writes `docs/resultados/evaluacion_6_preguntas.md` (checks, truth, answer, citations, and whether the code had to add the key figures) and exits 0 only if all 6 pass.
- **Interpretations noted:** ties share first place (Q5 topic, Q6 category); Q3 passes with 2 of the top 3 in any of three rankings (categories by reviews, categories by votes, products by votes); Q4 "scarce" = fewer than 30 enriched reviews mention a promotion; a percentage counts when it is stated next to its sentiment word and at least one such figure is within ±5 pp.
- **Verified (final code, 120 reviews + 170 news enriched):** `uv run python -m aicomprar.eval; echo exit=$?` →
  ```
  1  PASA      ¿Qué opinó la gente sobre la empresa AI Comprar SAS durante el Mes 1?
  2  PASA      ¿Cuál fue la percepción general de los usuarios durante la primera temporada?
  3  PASA      ¿Qué productos tuvieron mayor visibilidad o interés por parte de los usuarios durante los meses 3 y 4?
  4  PASA      ¿Qué descuentos o promociones generaron mayor interacción?
  5  PASA      ¿Cuáles fueron las principales quejas de los usuarios durante el mes 5?
  6  PASA      ¿Qué productos o categorías recibieron mejores comentarios?
  6 de 6 preguntas pasan. Informe: docs\resultados\evaluacion_6_preguntas.md
  exit=0
  ```
  It was run three times during the build (twice on earlier versions of the answer step): 6 of 6 each time, about 5 minutes per run. In the final run the LLM stated every key figure itself (0 of 6 answers needed the code to add them). Full suite: `uv run pytest -q` → `62 passed` (51 s, includes one real-LLM test).

---

# Handoff for Opus

**State:** F01–F08, F10–F13 and F19 are `true`. Branch `poc-fable`, one commit per feature, nothing pushed. Not started: F09, F14–F18, F20–F25. The README was not touched.

## What exists
| Piece | Where |
|---|---|
| Settings (env vars, window helpers) | `aicomprar/config.py`, `.env.example` |
| `Registro` contract, taxonomy | `aicomprar/registro.py` |
| Sources (registry `FUENTES`) | `aicomprar/fuentes/amazon2023.py`, `web_noticias.py`, `config/consultas_noticias.yaml` |
| DB access, upsert, schema | `aicomprar/db.py`, `sql/schema.sql`, `docker-compose.yml` (only `db`, host port 5433) |
| LLM and embeddings providers | `aicomprar/proveedores.py` |
| Enrichment (LLM) | `aicomprar/enriquecimiento.py` |
| Indexing and filtered vector search | `aicomprar/busqueda.py` |
| Chatbot flow | `aicomprar/chatbot/` (`filtros.py` → `estadisticas.py` → `busqueda` → `respuesta.py`, orchestrated in `flujo.py`) |
| 6-question evaluation | `aicomprar/eval.py` → `docs/resultados/evaluacion_6_preguntas.md` |
| CLI | `aicomprar/cli.py` |
| Tests (62) | `tests/` (DB tests use a throwaway schema; fakes for LLM and embeddings in `conftest.py`) |

**Database now:** 3,000 reviews (500 per month) and 170 news, all 3,170 with embeddings; 120 reviews (20 per month) and the 170 news enriched with the LLM, 0 failures.

## Commands
```
docker compose up -d db
uv sync
uv run python -m aicomprar ingestar                 # both sources, idempotent (news come from the cache)
uv run python -m aicomprar enriquecer --por-mes 20  # resumable; news always included
uv run python -m aicomprar indexar                  # embeddings that are missing
uv run python -m aicomprar estado                   # counts per source and month
uv run python -m aicomprar preguntar "¿Cuáles fueron las principales quejas de los usuarios durante el mes 5?"
uv run python -m aicomprar buscar "la batería dura muy poco" --temporada 2 --sentimiento negativo
uv run python -m aicomprar.eval                     # exit code 0 = 6 of 6
uv run pytest -q                                    # add -m "not ollama" to skip the real-LLM test
```

## What you need to continue
- **UI (F14–F16):** `from aicomprar.chatbot import responder`; `responder(pregunta)` returns `Respuesta` with `texto` (markdown), `citas` (each `Cita`: `numero, id, fecha, fuente, tipo, extracto, url, medio, producto, categoria, rating, sentimiento`), `filtros`, `periodo`, `estadisticas` (raw figures per intent) and `suficiente`. Every expected failure is an `aicomprar.errores.ErrorApp` subclass (`BaseDatosError`, `ProveedorError`) whose `str()` is a Spanish message ready to show. One answer takes 30–60 s on this CPU, so show a spinner. The company name comes from `EMPRESA_NOMBRE`.
- **Trends panel (F15):** reuse the functions in `aicomprar/chatbot/estadisticas.py` (`distribucion_sentimiento`, `temas_por_sentimiento`, `top_categorias`, `top_promociones`, `categorias_mejor_valoradas`) with `FiltrosBusqueda(meses=[m])` or `FiltrosBusqueda(temporada=t)`.
- **Sentiment comparison (F09):** `enriquecimiento` has one row per `(registro_id, metodo)`; the LLM uses `metodo='llm'`. Add rows with `metodo='pysentimiento'` and `'estrellas'`. The chatbot reads only `llm` (`JOIN_ENRIQUECIMIENTO` in `busqueda.py`). The LLM never sees the star rating.
- **Providers (F17):** implement the `LLM` / `Embeddings` protocols and register them in `PROVEEDORES_LLM` / `PROVEEDORES_EMBEDDINGS` in `proveedores.py`. `generar(..., esquema=<JSON Schema>)` must return JSON text when a schema is given.
- **600-review sample (F18):** `uv run python -m aicomprar enriquecer --por-mes 100` enriches only the 480 missing reviews (the sample is nested), about 70 minutes at 8.6 s per review. Full base: `--por-mes 0` (about 7 h). `--limite N` caps a run; `enriquecer(conn, por_mes=..., limite=...)` returns counts for the overnight script. `eval.evaluar()` returns the results; `eval.main()` returns the exit code.
- **Docker (F20):** inside compose use `DATABASE_URL=postgresql://aicomprar:aicomprar@db:5432/aicomprar` and `OLLAMA_HOST=http://ollama:11434`. The ingest needs `data/` mounted (`DATA_DIR` overrides the path); the first run scans the 1 GB metadata file once (about a minute) and caches it in `data/processed/`.

## Decisions I made (all noted above in each feature)
1. Host port 5433 for Postgres; extra columns `error` and `creado_en` in `enriquecimiento`.
2. Statistics universe: sentiment, topics and promotions over enriched reviews; volume and interaction over all loaded reviews; news only in promotion statistics.
3. Closed lists for topics and promotions (in `enriquecimiento.py`), in Spanish; "oferta o descuento" is the generic bucket.
4. The enrichment sample is proportional by month and star bucket and nested by id hash.
5. LLM filters are validated against the question; `fuera_de_ventana` is decided only by rules.
6. The code guarantees the key SQL figures in every answer and builds the citation list itself; the LLM writes the prose.
7. News outlet is stored in `marca`; news category is "Otros".

## Caveats to keep in mind
- **Small sample:** with 20 reviews per month the figures are coarse (Q6's best category is "TV y video" with 5 of 5 positive, exactly the minimum). After enriching 600, raise `MIN_RESENAS_RANKING` (20 is reasonable) and re-run the evaluation.
- **What the evaluation does not catch:** it checks that the right figure, topic or category is present and that citations exist with the right dates; it does not detect a wrong extra claim in the LLM prose. Reading the reports I saw the 7B model over-interpret once (Q4: it inferred customer interest from news mentions) and quote English review text despite the instruction.
- **Promotions:** only 1 of 120 enriched reviews mentions a promotion, so Q4 rests on news mentions and the answer says so. News have no interaction metric.
- **News noise:** a few RSS results are off-topic (sports, entertainment); they get no promotion label and do not affect the rankings, but they are in the base and in the export.
- **`ingestar` does not delete:** changing the sample size or the category rules leaves old rows; see the data quality pass above.
- **Not verified by me:** anything in Docker beyond the `db` service, and running from a clean clone.

## Build cost
`python scripts/costo_sesion.py --modelo fable --salida docs/resultados/costo_construccion.md` → see `docs/resultados/costo_construccion.md` (generated just before the last commit, so it leaves out the final wrap-up calls).

---

# Opus phase

## F09 — Sentiment comparison (done)
- `aicomprar/sentimiento.py` + `python -m aicomprar comparar-sentimiento`. Stores `metodo='estrellas'` (1–2 neg, 3 neu, 4–5 pos) and `metodo='pysentimiento'` (English BERTweet, `create_analyzer(task="sentiment", lang="en")`) for every review that already has an LLM label, so the three methods are compared on the same records. Idempotent and resumable (batches of 32, committed one by one). Writes `docs/resultados/comparacion_sentimiento.md` (accuracy, macro F1, confusion matrices, agreement, how to read it) in Spanish.
- pysentimiento lives in the `sentimiento` dependency group (default locally, skipped in the Docker image because of torch).
- **Verified (154 reviews with LLM labels at the time):**
  ```
  $ uv run python -m aicomprar comparar-sentimiento
  Etiquetas nuevas: estrellas 154 · pysentimiento 154
  llm            exactitud  81.8 %  F1 macro  63.9 %  (n=154)
  pysentimiento  exactitud  81.8 %  F1 macro  63.5 %  (n=154)
  ```
  `uv run pytest -q tests/test_sentimiento.py` → `3 passed`. Re-run after the 600-review enrichment (F18) to refresh the report.

## F14–F16 — Streamlit UI, trends panel and error handling (done)
- `aicomprar/ui.py` (run with `uv run streamlit run aicomprar/ui.py`, http://localhost:8501). Two tabs:
  - **Chat:** the 6 assignment questions as example buttons, `st.chat_input`, spinner while `responder` runs, the answer in markdown, the analysed period, and an expander "Fuentes citadas (n)" with date, type, product or outlet, stars, sentiment, excerpt, category, link and record id. "No hay datos suficientes" answers are shown as a warning.
  - **Tendencias:** KPIs (loaded reviews, AI-analysed reviews, news, window), sentiment % by month, complaint topics by month (top 5 topics), named events and promotions by month (reviews + news, with the caveat that news are context), and categories per season (reviews, interactions, analysed, % positive). Queries in `aicomprar/tendencias.py`, cached 2 min (`st.cache_data`), refresh button in the sidebar.
- **Errors (F16):** every call goes through `ejecutar()`: `ErrorApp` subclasses are shown as their Spanish message, anything else is logged and shown as a generic message. `.streamlit/config.toml` sets `showErrorDetails = "none"`, so Streamlit never shows a traceback. Empty base and no enriched rows show guidance instead of empty charts.
- Company name comes from `EMPRESA_NOMBRE` (title, page title and question 1).
- **Verified:**
  - Server: `curl localhost:8501/_stcore/health` → `ok`; `GET /` → 200.
  - Real end-to-end question through the UI (AppTest, no fakes, real Ollama and Postgres, 54 s on a busy CPU): "¿Cuáles fueron las principales quejas de los usuarios durante el mes 5?" → "El principal tema de queja en noviembre de 2022 (mes 5) fue funcionamiento (9 de 9 reseñas negativas), seguido de calidad (4 reseñas) y diseño (2 reseñas)…", caption "Periodo analizado: noviembre de 2022 (mes 5)", expander "📎 Fuentes citadas (3)" with dated Amazon reviews, stars, sentiment, links and ids; no errors or exceptions.
  - `uv run pytest -q tests/test_ui.py` → `4 passed`: app renders both tabs, 6 example buttons, the trends subheaders and KPIs; database down → "No se pudo conectar a la base de datos…" with no traceback; Ollama unreachable → "No se pudo conectar con Ollama…" with no traceback (simulated with `OLLAMA_HOST=http://localhost:1`, the same connection-refused failure as a stopped Ollama, so the running enrichment was not interrupted); chat renders answer, period and citations.
  - Full suite: `uv run pytest -q -m "not ollama"` → `68 passed`.
- No browser screenshot: the Chrome extension was not connected; AppTest drives the real script instead.

## F17 — Swappable providers (done)
- `aicomprar/proveedores.py`: `AnthropicLLM` (`LLM_PROVIDER=anthropic`) and `HuggingFaceEmbeddings` (`EMBEDDINGS_PROVIDER=hf`), registered next to the Ollama ones. `DATABASE_URL` remains the only database setting (Supabase works by changing it).
  - Anthropic: official SDK, `claude-opus-5-5` unless `LLM_MODEL` names a Claude model; JSON schemas become structured outputs (`output_config.format`, objects closed with `additionalProperties: false`); `effort: low`; no sampling parameters (current Claude models reject them); `max_tokens` gets a 4,096-token margin for adaptive thinking; server-side refusal fallback enabled (`fallbacks="default"`); refusals and API errors become `ProveedorError` with Spanish messages.
  - Hugging Face: `bge-m3` (same model as local, so stored vectors stay valid) through the HF Inference endpoint, `HF_TOKEN` and `HF_EMBEDDINGS_URL` (added to `.env.example`).
- **Verified:** `uv run pytest -q tests/test_proveedores.py` → `7 passed` with a fake Anthropic client and a mocked HTTP call (no real calls): selection by configuration, request shape, JSON validated through `generar_json`, clear errors for a missing key, a refusal, an invalid HF token and an unknown provider. Full suite → `75 passed`.

## F21 — Export of the processed base (done)
- `aicomprar/exportar.py` + `python -m aicomprar exportar` → `entregables/base_procesada.csv` (UTF-8 with BOM so Excel shows accents): one row per record with id, source, channel, date, month, season, url, title, text, language, rating, interactions, verified purchase, product, brand, price, category, and the labels `sentimiento_llm`, `temas_llm`, `promo_llm`, `resumen_llm`, `error_llm`, `sentimiento_pysentimiento`, `sentimiento_estrellas` (empty when a record is not enriched yet).
- **Verified:** `uv run python -m aicomprar exportar` → `Exportados 3170 registros a entregables\base_procesada.csv`; reading it back: `csv rows 3170 db rows 3170 cols 25`. `uv run pytest -q tests/test_exportar.py` → `1 passed` (columns, accents, joined topics, empty labels for non-enriched rows). The overnight script regenerates it.

## F18 — Full load, 600-review enrichment and overnight script (done)
- `scripts/completar_enriquecimiento.py`: enrichment (all pending by default, `--por-mes N`, `--limite N`) → missing embeddings → sentiment comparison → 6-question evaluation (`--sin-evaluacion` skips it) → export. Logs to console and `logs/completar_enriquecimiento_<date>.log`; database or provider errors end with a clear message and "relaunch continues where it left off".
- **Verified, run twice with `--limite 5 --sin-evaluacion` while the 600-review run was also writing:** first run `Enriquecidos: 5 · fallidos: 0`, comparison refreshed (`exactitud LLM 84.7 %, pysentimiento 82.2 % (n=242)`), `Export: 3170 registros`; second run `Enriquecidos: 5 · pendientes: 2748`. LLM rows vs distinct records after each step: 406/406 → 417/417 → 425/425, so no duplicates.

## F20 — Docker: app image and full compose (done)
- `Dockerfile`: `python:3.12-slim` + `uv` (frozen lock, `--no-default-groups`, so no torch), Streamlit on 8501 with a healthcheck. `.dockerignore` keeps data, logs, docs, tests and `.env` out of the image.
- `docker-compose.yml`: `db` (pgvector, schema applied on first start), `ollama` (models in the `ollama_models` volume or in `OLLAMA_MODELS_DIR`), `ollama-init` (one-shot: pulls only the models that are missing) and `app` (depends on a healthy db and a finished `ollama-init`; `./data` mounted for the raw files and the news cache; ports `DB_PORT`/`APP_PORT`).
- New CLI command for a fresh install: `python -m aicomprar preparar --muestra-por-mes N --enriquecer-por-mes N [--limite N]` (ingest → enrich → index).
- **Verified from scratch** in a separate compose project so the working database was not touched (`docker compose -p aicomprar-limpio down -v`, then `DB_PORT=5434 APP_PORT=8502 OLLAMA_MODELS_DIR=D:/ollama/models docker compose -p aicomprar-limpio up -d`): stack up in 17 s (db healthy, ollama healthy, ollama-init done, app healthy); `docker compose exec app python -m aicomprar preparar --muestra-por-mes 5 --enriquecer-por-mes 5 --limite 40` → 30 reviews + 170 news loaded, 40 enriched (9.7 s each, 0 failed), 200 embeddings, 7 min; `curl localhost:8502/_stcore/health` → `ok`, `GET /` → 200; the UI script driven inside the container (AppTest) answered "¿Qué descuentos o promociones generaron mayor interacción?" with no errors and "📎 Fuentes citadas (2)"; the CLI gave the same answer: Prime Day first, Black Friday and Cyber Monday next, the limitation that 0 of 30 analysed reviews mention a promotion, and two dated news citations. Test stack removed afterwards.
- **Incident and fix:** the first `ollama-init` ran `ollama pull` on the shared host models folder; the Linux container rewrote the two manifests as symlinks, which the Windows Ollama cannot read, and the running 600-review enrichment stopped with "Ollama respondió con el error 500" (311 reviews were already saved; nothing lost). Fixed by replacing both symlinks with copies of the manifest blobs they pointed to (`ollama list` and both models answer again) and by changing `ollama-init` to `ollama show <model> || ollama pull <model>`, so an existing models folder is only read. Checked with the folder mounted read-only: both models found, nothing pulled, no symlinks left. The enrichment was relaunched and resumes from where it stopped.

- **600-review run finished:** `logs/enriquecer_600.log` → `Enriched 289/289 (8.2 s per record, 0 failed)`, exit 0. `uv run python -m aicomprar estado` → 3,000 reviews (500 per month) with 100 enriched per month (600), 170 news all enriched, 3,170 embeddings, 0 failed. Meets the data criterion (≥2,500 reviews, ≥30 news, ≥600 enriched).
- `MIN_RESENAS_RANKING` default raised from 5 to 20 (Fable's suggestion once 600 were enriched): with 5, season 1 was "won" by Celulares y wearables on 6 analysed reviews; with 20 the ranking is Accesorios (season 1, 74 % on 188) and Cámaras y seguridad (season 2, 76 % on 25). `.env.example` could not be edited (the `Read(./.env.*)` deny rule also blocks it), so it may still show the old value: the user should update `MIN_RESENAS_RANKING=20` there by hand.
- **Final regeneration:** `uv run python scripts/completar_enriquecimiento.py --por-mes 100` → 0 pending, comparison on 600 reviews (LLM 87.3 % accuracy / 66.8 % macro F1; pysentimiento 84.3 % / 65.5 %), `6 de 6 preguntas pasan`, `Export: 3170 registros`, figures written. The script now also runs `scripts/cifras_hallazgos.py` as its last step.

## F22 — README in Spanish (done)
- Sections: what it does, architecture, requirements, data download (HF URLs + `filtra_amazon.py`), configuration table, local and Docker execution, evaluation, deliverables, limitations (fictional company, English dataset, 2022, partial download, sample analysed with AI, no social media, news as context, interaction metric, 7B precision, dataset license and citation Hou et al. 2024), structure, and how it was built.

## F23 — Findings draft (done)
- `scripts/cifras_hallazgos.py` runs every query the findings quote and writes `docs/resultados/cifras_hallazgos.md` (12 tables). `docs/resultados/hallazgos.md` (Spanish, for Marketing) cites each figure as [Tn] pointing to that annex: perception by season and month, complaint and praise topics, categories, promotions, method comparison, 7 opportunities for Marketing, and limitations.
- **Verified:** `uv run python scripts/cifras_hallazgos.py` → `Cifras escritas en …cifras_hallazgos.md`; every number in `hallazgos.md` was checked against those tables (derived ones too: Accesorios 1,835/3,000 = 61 %; votes per review Computadores 2.44–2.52 vs Accesorios 0.43–0.60).

## F24 — Green suite and clean repo (done)
- **Verified:** `uv run pytest -q` (including the test marked `ollama`, real model) → `77 passed in 71.08s`. `git status --short --ignored` shows only `.venv`, `data/`, `logs/` and caches as ignored, no temporary files; no credentials tracked (`.env` is ignored and never read). The Streamlit dev server used for checks was stopped.
- **Verified (F22):** the README commands are the ones run in F20 (clean compose project from scratch) and F25 (final state); `python -m aicomprar.eval`, `scripts/exploracion/filtra_amazon.py` (stdin + output path) and every CLI command it names exist.

## F25 — Final check of the local delivery (done)
- Small UI fix found here: the "Ventana" KPI used English month abbreviations ("Dec 2022"); now Spanish ("jul 2022 – dic 2022"). `tests/test_ui.py` → `4 passed`.
- **Verified with the final repo state:**
  - `OLLAMA_MODELS_DIR=D:/ollama/models docker compose up -d --build` → stack up in 18 s (db healthy with the final base, ollama healthy, ollama-init done without pulling, app healthy); `curl localhost:8501/_stcore/health` → `ok`; no symlinks created in the models folder.
  - UI script driven inside the app container (AppTest, real Ollama container and Postgres): 0 exceptions, 0 errors; trends tab with KPIs `Reseñas cargadas 3.000 · Reseñas analizadas con IA 600 · Noticias del sector 170` and the four charts; "¿Cuál fue la percepción general de los usuarios durante la primera temporada?" answered in 110 s with "📎 Fuentes citadas (3)" (dated reviews with stars and sentiment).
  - `docker compose exec app python -m aicomprar.eval` → `6 de 6 preguntas pasan`, exit 0 (`logs/eval_docker.log`).
  - `python scripts/costo_sesion.py --salida docs/resultados/costo_construccion.md` → generated.

# Final summary
All 25 features in `features.json` are `"passes": true`.

**State of the proof of concept:** 3,000 Amazon reviews (Jul–Dec 2022, 500 per month) + 170 Colombian news; 600 reviews (100 per month) and all news enriched with `qwen2.5:7b`; 3,170 embeddings (`bge-m3`); 6/6 assignment questions pass locally and in Docker; 77 tests pass; LLM sentiment 87.3 % vs stars (pysentimiento 84.3 %).

**Demo commands:**
```
# local
docker compose up -d db
uv run streamlit run aicomprar/ui.py              # http://localhost:8501
uv run python -m aicomprar preguntar "¿Cuáles fueron las principales quejas de los usuarios durante el mes 5?"
uv run python -m aicomprar.eval                   # 6/6, exit 0 (~5 min on CPU)
uv run python -m aicomprar estado

# Docker (whole stack)
OLLAMA_MODELS_DIR=D:/ollama/models docker compose up -d --build
docker compose exec app python -m aicomprar preparar --muestra-por-mes 5 --enriquecer-por-mes 5   # only on an empty base

# overnight: enrich the remaining ~2,400 reviews and regenerate every result (~6 h)
uv run python scripts/completar_enriquecimiento.py
```

**Deliverables:** `README.md`, `entregables/base_procesada.csv`, `docs/resultados/hallazgos.md` (+ `cifras_hallazgos.md`), `evaluacion_6_preguntas.md`, `comparacion_sentimiento.md`, `costo_construccion.md`, `Dockerfile`, `docker-compose.yml`.

**Open points for the user:**
- `.env.example` may still say `MIN_RESENAS_RANKING=5`; the code default is now 20 (the deny rule on `.env.*` blocks editing it).
- Optional: overnight run of the full base; cloud deployment (PLAN 3.5); presentation (PLAN 3.6).
- Answers take 40–110 s on CPU; for the live demo, warm the model with one question first.

## Full-base enrichment (overnight run, done)

- `uv run python scripts/completar_enriquecimiento.py` (log `logs/completar_noche.out`) finished with exit 0 and `Pendientes por enriquecer: 0`: 3,000 reviews and 170 news enriched, comparison n=3,000 (LLM 87.0 % / F1 66.2 %, pysentimiento 84.0 % / 62.9 %), evaluation `6 de 6 preguntas pasan`, export of 3,170 rows, figures regenerated.
- `docs/resultados/hallazgos.md` rewritten on the full base. Changes vs the 600 sample: price complaints fall less (27.2 % → 24.9 %, not by half); every category now passes the ranking threshold (season 1: TV y video 75 %; season 2: Cámaras y seguridad 76 %); Computadores y tablets is below average (64 % / 60 %) rather than the worst; Celulares y wearables is the weakest in season 1 (49 %); 9 of 3,000 reviews mention a promotion.

## Model switch across providers and repo tidy-up
- The chat selector now mixes providers: installed Ollama chat models plus `claude-sonnet-5-5` when `ANTHROPIC_API_KEY` is set. The provider follows the model name (`proveedores.proveedor_de`), so a local session can switch between qwen and Claude; in the cloud only Claude is listed because Ollama does not answer.
- Verified with AppTest on the real local app (local DB, Ollama embeddings): the mes 5 question with claude-sonnet-5-5 took 13.8 s, with qwen2.5:7b 61.9 s, with 0 exceptions and the right model in the caption. Suite: 89 passed.
- Process files moved out of the root: `features.json`, `progreso.md` and the master prompt now live in `docs/proceso/`; links updated (CLAUDE.md, PLAN.md, README, criterios). `PLAN.md` stays at the root because `decisiones.md` links to it.

## Presentation for the in-person review
- `docs/presentacion/index.html`: one self-contained HTML file (no external assets, works offline), 13 slides in Spanish with speaker notes (N), fullscreen (F) and arrow-key navigation. Figures come from hallazgos.md, comparacion_sentimiento.md and costo_construccion.md. The build slide includes the user's time: about 14 h active, measured from message timestamps in the Claude Code sessions (2026-12-18 to 2026-12-21), plus about 6 h outside them, valued at an assumed USD 25/h.
- Sidebar button "Ver presentación" points to `PRESENTACION_URL` (default: the repo's GitHub Pages URL, live once the repo is public and Pages is enabled from `main` /docs).
- Checked every slide in Chrome at 1523x784. Suite: 89 passed.

## Push notices for each question (ntfy)
- `aicomprar/avisos.py`: when `NTFY_TOPIC` is set, each chat question sends a notice (question, model, seconds; no personal data) to ntfy.sh in a background thread. A failure is logged and never reaches the chat. Off when the variable is empty, so local runs stay silent.
- Tests: no topic -> nothing sent; with a topic -> right JSON; network error swallowed; the app sends one notice per question. An autouse fixture blocks real notices in every test. Suite: 93 passed, 0 skipped.
- Real check: a notice published to a random topic was read back from `https://ntfy.sh/<topic>/json?poll=1` with title, question, model and time.
