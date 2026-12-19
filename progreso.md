# Progreso de la construcción

Bitácora de la construcción de la prueba de concepto. Cada funcionalidad terminada añade una entrada: qué se hizo, cómo se verificó (comando y extracto de la salida) y qué sigue.

## Estado inicial (preparación)
- La especificación, los criterios y `features.json` están listos: las 25 funcionalidades en `"passes": false`.
- **Entorno:**
  - Python 3.12 disponible vía `uv`.
  - Docker Desktop corriendo.
  - Ollama instalado (`%LOCALAPPDATA%\Programs\Ollama\ollama.exe`, servidor en `localhost:11434`), con `qwen2.5:7b` y `bge-m3` en `D:\ollama\models` (5,5 GB).
  - Imagen `pgvector/pgvector:pg16` ya descargada.
  - Velocidad medida en CPU con `qwen2.5:7b`: unos 87 tokens/s al leer el prompt y unos 11 tokens/s al generar. Una reseña tarda unos 8–15 s (manda la generación), así que 3.000 reseñas toman unas 7–12 h: la corrida completa va en segundo plano. Para acortarla: JSON compacto sin explicaciones y prompt de instrucciones fijo, para aprovechar la caché de Ollama.
- **Datos ya descargados** en `data/raw/amazon2023/`:
  - `electronics_2022plus.jsonl`: reseñas de Electronics desde 2022-01, descarga parcial;
  - `meta_Electronics.jsonl`: metadata, parcial, con la última línea posiblemente truncada (ignórala);
  - `appliances_2022plus.jsonl` y `meta_appliances_window.jsonl`: no se usan como fuente principal.
- Siguiente paso: F01.
