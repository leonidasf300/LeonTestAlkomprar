# Scripts de exploración: Amazon Reviews 2023

Scripts usados el 2026-12-18 para evaluar el dataset (ver [datasets.md](../../docs/investigacion/datasets.md)). Son de exploración, no forman parte del producto: la ingesta definitiva se construye en el paso 7.

| Script | Uso |
|---|---|
| `filtra_amazon.py` | `curl -sL <URL reseñas>.jsonl \| python filtra_amazon.py salida.jsonl`. Lee por stdin, genera un histograma mensual (`salida.jsonl.hist.json`) y guarda las reseñas desde 2022-01 |
| `analiza.py` | `python analiza.py salida.jsonl`: rango de fechas, estrellas, largo de los textos y menciones de temas (entregas, ofertas…) entre julio y diciembre de 2022 |
| `meta.py` | `curl -sL <URL meta>.jsonl \| python meta.py reseñas.jsonl meta_salida.jsonl`: metadata de los productos reseñados en la ventana y top de categorías y marcas |
| `cobertura.py` | `python cobertura.py reseñas.jsonl meta.jsonl`: cuántas reseñas de la ventana tienen metadata, y sus categorías y marcas |

La URL base es `https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/resolve/main/raw/`. Las reseñas están en `review_categories/<Categoria>.jsonl` y la metadata en `meta_categories/meta_<Categoria>.jsonl`.
