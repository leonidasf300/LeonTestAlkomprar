# Costo de construcción con Claude

Generado el 2026-12-19 16:05 con `python scripts/costo_sesion.py`.

Costo equivalente a precios de lista de la API de Anthropic (USD por millón de tokens: Fable 5.2 $8 entrada / $40 salida / $0,20 lectura de caché; Opus 5.5 $4 / $20 / $0,20; escritura de caché 1,25x la entrada con TTL de 5 min y 2x con TTL de 1 h). Con una suscripción de Claude este monto no se cobra: es la referencia de lo que costaría por API.

Los modelos locales de Ollama (enriquecimiento, embeddings y chatbot) no tienen costo por token.

| Modelo | Sesiones | Llamadas | Entrada | Escritura caché | Lectura caché | Salida | Costo API (USD) |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-fable-5-2 | 1 | 47 | 96 | 1.456.330 | 5.790.665 | 172.859 | 22.64 |
| claude-haiku-5-5 | 1 | 9 | 18 | 130.973 | 103.093 | 10.542 | 0.02 |
| claude-opus-5-5 | 1 | 303 | 714 | 1.536.479 | 61.689.869 | 306.992 | 30.77 |
| **Total** | | | | | | | **53.43** |
