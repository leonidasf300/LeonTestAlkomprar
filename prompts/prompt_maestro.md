# Prompt maestro — construcción del núcleo con Claude Fable 5.2

**Cómo se lanza:** Opus lo lanza en modo no interactivo desde la rama `poc-fable`, con `claude -p "Read prompts/prompt_maestro.md and execute it." --model claude-fable-5-2 --effort high --max-budget-usd 30 --permission-mode auto`. A mano: `/model fable`, effort alto, y el mismo texto.

> **Fable:** this file is your assignment. You build **the core** of the system; Opus builds the rest afterwards (see "Your scope"). Your task is everything between the two horizontal rules below. Work on the `poc-fable` branch, which already exists (check with `git branch --show-current`). The notes at the end of the file are for humans: ignore them.

---

Build a **complete customer-perception intelligence solution** for *AI Comprar SAS*, a consumer-electronics retailer, and a **local chatbot that answers the Marketing team's questions in Spanish, grounded in real data and with citations**.

The system does four things:
- **Collect** real reviews from Amazon Reviews 2023 (Electronics, July–December 2022, already downloaded in `data/raw/amazon2023/`) and **real industry news**, with our own Google News RSS collector about campaigns and promotions (Prime Day, Black Friday, Christmas).
- **Enrich** the records with a local LLM (Ollama `qwen2.5:7b`): sentiment, topics and promotions mentioned. Compare that sentiment against a specialized classifier and against the review's stars, and report each method's accuracy.
- **Store** everything in PostgreSQL + pgvector, which plays two roles: relational base for statistics, and vector base (`bge-m3` embeddings) for semantic search.
- **Answer** through a fixed, robust flow, not a free-roaming agent:
  1. the LLM extracts filters from the question (month, season, topic, intent);
  2. the code runs SQL statistics queries and a vector search with those filters;
  3. the LLM writes the answer using only that data, citing date, source and excerpt.

  That is how it can answer "which promotions generated the **most** interaction?" or "what were the **main** complaints in month 5?", which plain RAG cannot.

Marketing gets a Streamlit UI with the chat, expandable citations and a **trends panel by month and season**. Everything runs with `docker compose up` (db, ollama, app). LLM and embeddings providers, and the database, are swappable by configuration, so moving to the cloud (Supabase + Claude API) is a matter of variables.

**It works when a script, with no human intervention, asks the chatbot the 6 assignment questions, computes the correct answer with SQL on its own, and all 6 pass:** existing citations, correct dates, in Spanish, with the right figure or topic. This is the "Earth ≈ 365 days" check.

## Your scope in this run: the core
The full system above is the destination; **you build the core, the hardest part to design well**, and Opus builds the rest on top of it. Your budget is tight, so do not spend on what is not yours.

- **Yours:** F01–F08, F10–F13 and F19 in `features.json`: project, database, contract and sources (Amazon and news), idempotent load, end-to-end skeleton, enrichment, embeddings and search, the chatbot flow (filters → SQL → search → cited answer) and the 6-question script.
- **Opus's, do not build:** F09 (sentiment comparison), F14–F18 (Streamlit, trends, UI robustness, alternate providers, 600-review run and overnight script) and F20–F25 (app Docker, export, README, findings, final suite and delivery). Design your code so those fit without rework (e.g. the chatbot flow as a function the UI can call), but do not build them.
- **Data for your tests:** load all reviews in the window and the news, but enrich only a stratified sample of **20 reviews per month (120) plus the news**; it takes about 20–30 min. The 6-question evaluation (F19) runs on that sample.
- **Delivery:** in the terminal, a command answers in Spanish with real citations, and the 6-question script exits with code 0 on the sample.

## Already decided (read before starting)
- [CLAUDE.md](../CLAUDE.md): working rules.
- [docs/diseno/arquitectura.md](../docs/diseno/arquitectura.md): the specification (in Spanish).
- [docs/diseno/criterios_aceptacion.md](../docs/diseno/criterios_aceptacion.md) and [features.json](../features.json): the definition of done.
- [docs/diseno/alineacion_enunciado.md](../docs/diseno/alineacion_enunciado.md) and [docs/contexto/prueba_tecnica/enunciado.md](../docs/contexto/prueba_tecnica/enunciado.md): what this is all for (in Spanish).
- [docs/investigacion/datasets.md](../docs/investigacion/datasets.md): what the data looks like. The scripts in [scripts/exploracion/](../scripts/exploracion/) show how to read it.

The decisions in [docs/diseno/decisiones.md](../docs/diseno/decisiones.md) are not reopened.

## What you cannot see from the repo
- **Machine:** Windows 11, 8-core Ryzen 9, 47 GB RAM, **no NVIDIA GPU**, so the LLM runs on CPU and is slow. Docker Desktop and `uv` are installed; Python 3.12 is available through `uv`.
- **Ollama:** installed and running at `localhost:11434`, models stored in `D:\ollama\models`; `qwen2.5:7b` and `bge-m3` are already pulled.
- **Data:** already downloaded. **Do not download it again.** The Electronics download is partial; that is a known limitation for the README.
- **Enrichment:** on this CPU each review takes about 8–15 s (~11 tokens/s generation), so all ~3,000 would take 7–12 h. You enrich only the 120-review sample plus the news. Make enrichment resumable and idempotent, with per-month sample and limit options, because Opus will reuse it for the 600-review sample and the full overnight run. Keep the LLM output JSON compact and the instruction prompt fixed, so Ollama can reuse its prompt cache.
- **Language:** work in English (code, comments, commits, `progreso.md`). The product speaks Spanish: chatbot answers and UI text. Reviews are in English; news is in Spanish.

## How to work
- **Start with an end-to-end skeleton** (F07 in `features.json`): ~100 reviews → database → one question answered with citations in the terminal. Then widen one feature at a time, in `features.json` order, skipping Opus's.
- **A feature becomes `"passes": true` only after you test it like a user**, with evidence (command and output) in `progreso.md`, and one commit per feature.
- **Bar:** the reviewers grade collection, the chatbot, code quality, Docker and the analysis. I want real error handling, empty states and clear messages. But **no overengineering**: the least complexity that meets the spec.
- **Updates:** one line when you start and brief periodic updates.
- **Do not stop to ask for confirmation.** If something is undefined, choose the simplest option consistent with the architecture, note it in `progreso.md` and continue.
- **You are done when F01–F08, F10–F13 and F19 are `true`.** Do not continue with Opus's features. At the end, generate the cost report with `python scripts/costo_sesion.py --modelo fable --salida docs/resultados/costo_construccion.md` (it already exists; do not modify it) and leave in `progreso.md` a **handoff for Opus**: what you built, the commands to test it, the output of the 6-question evaluation, the decisions you made, and what Opus needs to know to continue (where the UI hooks in, how to run enrichment with another sample).

---

## Notas para nosotros
- Presupuesto objetivo de Fable: ~USD 20, corte duro en USD 30 (`--max-budget-usd`).
- Si Fable se detiene antes de terminar, se retoma con `--resume <session-id>` y el texto: *"Continue with the next pending feature in your scope in features.json."*
- Para ver el avance sin interrumpirlo: `progreso.md`, `features.json` y `git log --oneline`.
