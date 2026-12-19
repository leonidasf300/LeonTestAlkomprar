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
