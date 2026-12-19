# Costo de construcción con Claude

Generado el 2026-12-19 14:28 con `python scripts/costo_sesion.py` (modelo que contiene `fable`).

Costo equivalente a precios de lista de la API de Anthropic (USD por millón de tokens: Fable 5.2 $8 entrada / $40 salida / $0,20 lectura de caché; Opus 5.5 $4 / $20 / $0,20; escritura de caché 1,25x la entrada con TTL de 5 min y 2x con TTL de 1 h). Con una suscripción de Claude este monto no se cobra: es la referencia de lo que costaría por API.

Los modelos locales de Ollama (enriquecimiento, embeddings y chatbot) no tienen costo por token.

| Modelo | Sesiones | Llamadas | Entrada | Escritura caché | Lectura caché | Salida | Costo API (USD) |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-fable-5-2 | 1 | 46 | 94 | 1.451.284 | 5.552.024 | 171.557 | 22.49 |
| **Total** | | | | | | | **22.49** |
