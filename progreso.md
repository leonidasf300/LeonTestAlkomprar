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
