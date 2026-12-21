# CLAUDE.md — Project working rules

Project: technical test for an AI Analyst position. We build a customer-perception solution and a chatbot for **AI Comprar SAS** (a fictional company).

**Working language: English** for code, comments, commit messages, `docs/proceso/progreso.md` and any internal doc you create. Some reference docs are in Spanish; read them as they are. **Exception: the product speaks Spanish** — chatbot answers, UI text and the deliverables for the client (README, findings) are in Spanish.

## Governing documents
- Specification: [docs/diseno/arquitectura.md](docs/diseno/arquitectura.md)
- Decisions already made (not to be reopened): [docs/diseno/decisiones.md](docs/diseno/decisiones.md)
- Original assignment: [docs/contexto/prueba_tecnica/enunciado.md](docs/contexto/prueba_tecnica/enunciado.md)
- Alignment with the assignment and gaps: [docs/diseno/alineacion_enunciado.md](docs/diseno/alineacion_enunciado.md)
- Definition of done: [`docs/proceso/features.json`](docs/proceso/features.json) and [docs/diseno/criterios_aceptacion.md](docs/diseno/criterios_aceptacion.md)

## How to work
- **One feature at a time**, in [`docs/proceso/features.json`](docs/proceso/features.json) order. Build a thin end-to-end skeleton with little data first, then widen.
- **A feature moves to `"passes": true` only after an end-to-end test**, the way a user would run it, not just unit tests. Log in `docs/proceso/progreso.md` the command that verifies it and an excerpt of its output.
- **Do not edit or delete tests or criteria to make them pass.** If a criterion looks wrong, note it in `docs/proceso/progreso.md` and continue with the rest.
- **After each feature:** commit with a descriptive message and add a short entry to `docs/proceso/progreso.md` (what was done, how it was verified, what is next).
- **When starting or resuming:** read `docs/proceso/progreso.md`, `git log --oneline -20` and [`docs/proceso/features.json`](docs/proceso/features.json). Re-run the verification of what is already done before moving on.
- **Give brief progress updates** in the chat at the start and periodically: what you are doing and what is next.
- **Do not stop to ask for confirmation** between features. Design decisions are made. If something is undefined, pick the simplest option consistent with `arquitectura.md`, note it in `docs/proceso/progreso.md` and continue.
- **Split:** Fable builds the core (F01–F08, F10–F13 and F19) and stops there. Opus builds the rest (F09, F14–F18, F20–F25). Each one only marks its own features `true`. The project is done when every entry in [`docs/proceso/features.json`](docs/proceso/features.json) is `"passes": true`.

## Technical rules
- Python 3.12, with a `uv`-created venv in `.venv/`. Dependencies pinned in `pyproject.toml` or `requirements.txt`.
- Everything is configured through environment variables (`.env.example` in the repo; `.env` is never committed). Variables are listed in section 6 of `arquitectura.md`.
- Handle errors explicitly: Ollama down, database unavailable, invalid JSON from the LLM, empty data. Always with a clear message and no raw tracebacks in the UI.
- Modular, simple code: the only required abstractions are the LLM and embeddings providers, and the data sources. No abstractions for single uses.
- **LLM enrichment on CPU is slow:** Fable enriches a sample of 20 reviews per month (120) plus the news; Opus later enriches 100 per month (600) in the background and provides `scripts/completar_enriquecimiento.py`, resumable and idempotent, to enrich the full base overnight. **Nobody enriches the full base inside a build session.**
- Raw data is in `data/raw/amazon2023/` (already downloaded, outside git). Do not download it again.
- Chatbot answers are **always in Spanish** and cite date, source and excerpt.
- Delete any temporary files you create for debugging.

## Never
- No force push, no `git reset --hard`, no history deletion.
- Do not read or commit `.env` or credentials.
- No social-media scraping behind a login, and no evading blocks.
- Do not modify `docs/contexto/` or `docs/diseno/decisiones.md`.
