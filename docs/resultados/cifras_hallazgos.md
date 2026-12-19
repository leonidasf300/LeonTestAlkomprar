# Cifras de los hallazgos

Generado el 2026-12-19 15:53 con `uv run python scripts/cifras_hallazgos.py`. Cada tabla es una consulta del script; los meses 1 a 6 son julio a diciembre de 2022 y las temporadas 1 y 2 son julio–septiembre y octubre–diciembre.

## Base analizada

| resenas | noticias | resenas_enriquecidas | noticias_enriquecidas | desde | hasta |
|---|---|---|---|---|---|
| 3000 | 170 | 600 | 170 | 2022-07-01 | 2022-12-31 |

## 1. Volumen, estrellas y votos útiles por mes (todas las reseñas cargadas)

| mes | resenas | estrellas_prom | pct_1_2 | votos_utiles |
|---|---|---|---|---|
| 1 | 500 | 4.21 | 15.6 | 411 |
| 2 | 500 | 4.08 | 18.2 | 314 |
| 3 | 500 | 4.12 | 16.8 | 332 |
| 4 | 500 | 4.1 | 17.2 | 429 |
| 5 | 500 | 4.16 | 16.0 | 313 |
| 6 | 500 | 4.17 | 16.2 | 349 |

## 2. Sentimiento por temporada (reseñas analizadas con el LLM)

| temporada | sentimiento | n | pct |
|---|---|---|---|
| 1 | negativo | 76 | 25.3 |
| 1 | neutro | 14 | 4.7 |
| 1 | positivo | 210 | 70.0 |
| 2 | negativo | 71 | 23.7 |
| 2 | neutro | 18 | 6.0 |
| 2 | positivo | 211 | 70.3 |

## 3. Sentimiento por mes (reseñas analizadas con el LLM)

| mes | sentimiento | n | pct |
|---|---|---|---|
| 1 | negativo | 22 | 22.0 |
| 1 | neutro | 3 | 3.0 |
| 1 | positivo | 75 | 75.0 |
| 2 | negativo | 24 | 24.0 |
| 2 | neutro | 10 | 10.0 |
| 2 | positivo | 66 | 66.0 |
| 3 | negativo | 30 | 30.0 |
| 3 | neutro | 1 | 1.0 |
| 3 | positivo | 69 | 69.0 |
| 4 | negativo | 28 | 28.0 |
| 4 | neutro | 5 | 5.0 |
| 4 | positivo | 67 | 67.0 |
| 5 | negativo | 22 | 22.0 |
| 5 | neutro | 6 | 6.0 |
| 5 | positivo | 72 | 72.0 |
| 6 | negativo | 21 | 21.0 |
| 6 | neutro | 7 | 7.0 |
| 6 | positivo | 72 | 72.0 |

## 4. Temas de las reseñas negativas por temporada

| temporada | tema | n | resenas | pct_resenas |
|---|---|---|---|---|
| 1 | funcionamiento | 67 | 76 | 88.2 |
| 1 | precio u oferta | 25 | 76 | 32.9 |
| 1 | calidad | 22 | 76 | 28.9 |
| 1 | devolución | 6 | 76 | 7.9 |
| 1 | diseño | 6 | 76 | 7.9 |
| 1 | compatibilidad | 2 | 76 | 2.6 |
| 2 | funcionamiento | 61 | 71 | 85.9 |
| 2 | calidad | 24 | 71 | 33.8 |
| 2 | precio u oferta | 15 | 71 | 21.1 |
| 2 | servicio al cliente | 6 | 71 | 8.5 |
| 2 | diseño | 5 | 71 | 7.0 |
| 2 | facilidad de uso | 5 | 71 | 7.0 |

## 5. Temas de las reseñas positivas por temporada

| temporada | tema | n | resenas | pct_resenas |
|---|---|---|---|---|
| 1 | funcionamiento | 136 | 210 | 64.8 |
| 1 | calidad | 112 | 210 | 53.3 |
| 1 | facilidad de uso | 56 | 210 | 26.7 |
| 1 | diseño | 48 | 210 | 22.9 |
| 1 | precio u oferta | 45 | 210 | 21.4 |
| 1 | compatibilidad | 4 | 210 | 1.9 |
| 2 | funcionamiento | 142 | 211 | 67.3 |
| 2 | calidad | 110 | 211 | 52.1 |
| 2 | facilidad de uso | 58 | 211 | 27.5 |
| 2 | diseño | 49 | 211 | 23.2 |
| 2 | precio u oferta | 41 | 211 | 19.4 |
| 2 | compatibilidad | 5 | 211 | 2.4 |

## 6. Principales temas de queja por mes

| mes | tema | n |
|---|---|---|
| 1 | funcionamiento | 17 |
| 1 | precio u oferta | 11 |
| 1 | calidad | 4 |
| 1 | diseño | 1 |
| 2 | funcionamiento | 21 |
| 2 | precio u oferta | 7 |
| 2 | calidad | 7 |
| 2 | devolución | 2 |
| 2 | diseño | 2 |
| 3 | funcionamiento | 29 |
| 3 | calidad | 11 |
| 3 | precio u oferta | 7 |
| 3 | devolución | 4 |
| 3 | diseño | 3 |
| 4 | funcionamiento | 23 |
| 4 | precio u oferta | 8 |
| 4 | calidad | 8 |
| 4 | devolución | 2 |
| 4 | diseño | 2 |
| 5 | funcionamiento | 22 |
| 5 | calidad | 7 |
| 5 | diseño | 3 |
| 5 | precio u oferta | 2 |
| 6 | funcionamiento | 16 |
| 6 | calidad | 9 |
| 6 | precio u oferta | 5 |

## 7. Categorías por temporada (entran al ranking con al menos 20 reseñas analizadas)

| temporada | categoria | resenas | interacciones | enriquecidas | pct_positivo | votos_por_resena | en_ranking |
|---|---|---|---|---|---|---|---|
| 1 | Accesorios | 909 | 541 | 188 | 74 | 0.6 | sí |
| 1 | Audio | 270 | 121 | 49 | 63 | 0.45 | sí |
| 1 | Cámaras y seguridad | 103 | 121 | 23 | 65 | 1.17 | sí |
| 1 | TV y video | 64 | 64 | 14 | 71 | 1.0 | no |
| 1 | Computadores y tablets | 64 | 156 | 12 | 42 | 2.44 | no |
| 1 | Celulares y wearables | 45 | 20 | 6 | 83 | 0.44 | no |
| 1 | Otros | 45 | 34 | 8 | 63 | 0.76 | no |
| 2 | Accesorios | 926 | 394 | 179 | 73 | 0.43 | sí |
| 2 | Audio | 250 | 225 | 57 | 67 | 0.9 | sí |
| 2 | Cámaras y seguridad | 117 | 122 | 25 | 76 | 1.04 | sí |
| 2 | Computadores y tablets | 63 | 159 | 16 | 44 | 2.52 | no |
| 2 | TV y video | 53 | 100 | 8 | 75 | 1.89 | no |
| 2 | Otros | 46 | 40 | 4 | 50 | 0.87 | no |
| 2 | Celulares y wearables | 45 | 51 | 11 | 73 | 1.13 | no |

## 8. Noticias por mes y cuántas mencionan una promoción o evento

| mes | noticias | con_promocion |
|---|---|---|
| 1 | 27 | 8 |
| 2 | 28 | 8 |
| 3 | 30 | 10 |
| 4 | 26 | 13 |
| 5 | 30 | 13 |
| 6 | 29 | 5 |

## 9. Promociones o eventos con nombre, por mes

| mes | promo | en_resenas | en_noticias |
|---|---|---|---|
| 1 | Prime Day | 0 | 4 |
| 1 | Día sin IVA | 0 | 2 |
| 1 | Prime Early Access | 0 | 1 |
| 2 | Día sin IVA | 0 | 3 |
| 2 | Amor y Amistad | 0 | 1 |
| 3 | Día sin IVA | 0 | 2 |
| 3 | Prime Day | 0 | 2 |
| 3 | Black Friday | 0 | 1 |
| 4 | Prime Day | 0 | 5 |
| 4 | Cyber Monday | 0 | 3 |
| 4 | Black Friday | 0 | 1 |
| 5 | Black Friday | 0 | 9 |
| 5 | Cyber Monday | 0 | 2 |
| 6 | Navidad | 0 | 2 |

## 10. Reseñas que mencionan una promoción o evento

| mes | resenas | votos_utiles |
|---|---|---|
| 6 | 1 | 0 |

## 11. Acuerdo de cada método con las estrellas (mismas reseñas)

| metodo | n | pct_acuerdo_estrellas |
|---|---|---|
| llm | 600 | 87.3 |
| pysentimiento | 600 | 84.3 |

## 12. Sentimiento del LLM frente a las estrellas

| segun_estrellas | segun_llm | n |
|---|---|---|
| negativo | negativo | 97 |
| negativo | neutro | 3 |
| neutro | negativo | 28 |
| neutro | neutro | 10 |
| neutro | positivo | 4 |
| positivo | negativo | 22 |
| positivo | neutro | 19 |
| positivo | positivo | 417 |
