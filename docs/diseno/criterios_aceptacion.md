# Acceptance criteria — "Earth ≈ 365"

The proof of concept is **done** when every entry in [`features.json`](../proceso/features.json) is `"passes": true`. Each one needs evidence logged in `docs/proceso/progreso.md`: the command that verifies it and an excerpt of its output.

## Main criterion: the 6 assignment questions

An evaluation script (`python -m <package>.eval` or similar) asks the chatbot these questions **with no human intervention**. The questions are asked in Spanish, exactly as written:

| # | Question (asked in Spanish) | English meaning | The answer passes if… |
|---|---|---|---|
| 1 | ¿Qué opinó la gente sobre la empresa AI Comprar SAS durante el Mes 1? | What did people think of AI Comprar SAS in Month 1? | All citations are dated July 2022, and the answer states the sentiment distribution computed by SQL for July (±5 percentage points) |
| 2 | ¿Cuál fue la percepción general de los usuarios durante la primera temporada? | What was the overall user perception in the first season? | Citations are between July and September 2022, and the answer reports the predominant sentiment of season 1 according to SQL |
| 3 | ¿Qué productos tuvieron mayor visibilidad o interés por parte de los usuarios durante los meses 3 y 4? | Which products had the most visibility or interest in months 3 and 4? | The answer names at least 2 of the top 3 categories or products by reviews and interactions (`helpful_vote`) in September and October 2022 according to SQL |
| 4 | ¿Qué descuentos o promociones generaron mayor interacción? | Which discounts or promotions generated the most interaction? | The answer names at least 1 of the top 3 most-mentioned events or promotions according to SQL, cites at least one **news item** from the collector, and acknowledges the limitation if data is scarce |
| 5 | ¿Cuáles fueron las principales quejas de los usuarios durante el mes 5? | What were the main user complaints in month 5? | The answer includes the #1 complaint topic of November 2022 according to SQL, and the citations are negative November reviews |
| 6 | ¿Qué productos o categorías recibieron mejores comentarios? | Which products or categories received the best comments? | The answer names the category with the highest % of positive sentiment (with a minimum of N reviews) according to SQL |

**In addition, all 6 answers:**
- are **in Spanish**;
- have **at least 2 citations**, and every citation (record `id`) **exists in the database**;
- the script prints a PASS/FAIL table per question and exits with code 0 only if all 6 pass.

The ground truth is computed with SQL queries independent of the chatbot, inside the same script, over whatever records are enriched at the time (120 in Fable's phase, 600 after Opus, the full base after the overnight run).

## Other criteria

| Area | Criterion |
|---|---|
| Data | `registros` holds ≥ 2,500 Amazon reviews (July–December 2022, ~500 per month) and ≥ 30 news items; all with date, source and content |
| Contract | Test: every source yields valid `Registro` objects (required fields, types, dates inside the window) |
| Sentiment | Accuracy table and confusion matrix of the LLM and pysentimiento against the stars, saved in `docs/resultados/` |
| Robustness | With Ollama down, the UI shows a clear message (no traceback); with invalid JSON from the LLM, it retries and then uses a default value recorded in the log |
| Enrichment samples | Fable's phase: ≥ 120 reviews enriched (20 per month) and all news. After Opus (F18): ≥ 600 reviews enriched (100 per month). All reviews loaded with embeddings |
| Overnight command | `scripts/completar_enriquecimiento.py` enriches pending records, completes embeddings and regenerates the 6-question evaluation, the sentiment table and the export; with `--limite N` it processes only N |
| Resumable | Interrupting enrichment and relaunching it continues where it left off, without duplicates |
| Docker | From a clean clone: `docker compose up` starts db, ollama and app; the documented ingest command loads the data; the app answers a question at `http://localhost:8501` |
| Cloud-ready | With `LLM_PROVIDER=anthropic` the code uses the Anthropic provider (mocked test; no real calls) |
| Deliverables | `entregables/base_procesada.csv` (or `.parquet`) with date, source, content and labels; complete README with the limitations section; draft of `docs/resultados/hallazgos.md` |
| Quality | `pytest` passes; no credentials in the repo; documented `.env.example` |
