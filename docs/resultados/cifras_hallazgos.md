# Cifras de los hallazgos

Generado el 2026-12-19 21:56 con `uv run python scripts/cifras_hallazgos.py`. Cada tabla es una consulta del script; los meses 1 a 6 son julio a diciembre de 2022 y las temporadas 1 y 2 son julio–septiembre y octubre–diciembre.

## Base analizada

| resenas | noticias | resenas_enriquecidas | noticias_enriquecidas | desde | hasta |
|---|---|---|---|---|---|
| 3000 | 170 | 3000 | 170 | 2022-07-01 | 2022-12-31 |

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
| 1 | negativo | 368 | 24.5 |
| 1 | neutro | 96 | 6.4 |
| 1 | positivo | 1036 | 69.1 |
| 2 | negativo | 358 | 23.9 |
| 2 | neutro | 86 | 5.7 |
| 2 | positivo | 1056 | 70.4 |

## 3. Sentimiento por mes (reseñas analizadas con el LLM)

| mes | sentimiento | n | pct |
|---|---|---|---|
| 1 | negativo | 100 | 20.0 |
| 1 | neutro | 34 | 6.8 |
| 1 | positivo | 366 | 73.2 |
| 2 | negativo | 134 | 26.8 |
| 2 | neutro | 36 | 7.2 |
| 2 | positivo | 330 | 66.0 |
| 3 | negativo | 134 | 26.8 |
| 3 | neutro | 26 | 5.2 |
| 3 | positivo | 340 | 68.0 |
| 4 | negativo | 122 | 24.4 |
| 4 | neutro | 33 | 6.6 |
| 4 | positivo | 345 | 69.0 |
| 5 | negativo | 120 | 24.0 |
| 5 | neutro | 25 | 5.0 |
| 5 | positivo | 355 | 71.0 |
| 6 | negativo | 116 | 23.2 |
| 6 | neutro | 28 | 5.6 |
| 6 | positivo | 356 | 71.2 |

## 4. Temas de las reseñas negativas por temporada

| temporada | tema | n | resenas | pct_resenas |
|---|---|---|---|---|
| 1 | funcionamiento | 322 | 368 | 87.5 |
| 1 | calidad | 106 | 368 | 28.8 |
| 1 | precio u oferta | 100 | 368 | 27.2 |
| 1 | devolución | 32 | 368 | 8.7 |
| 1 | diseño | 32 | 368 | 8.7 |
| 1 | facilidad de uso | 18 | 368 | 4.9 |
| 2 | funcionamiento | 308 | 358 | 86.0 |
| 2 | calidad | 108 | 358 | 30.2 |
| 2 | precio u oferta | 89 | 358 | 24.9 |
| 2 | servicio al cliente | 28 | 358 | 7.8 |
| 2 | diseño | 26 | 358 | 7.3 |
| 2 | devolución | 22 | 358 | 6.1 |

## 5. Temas de las reseñas positivas por temporada

| temporada | tema | n | resenas | pct_resenas |
|---|---|---|---|---|
| 1 | funcionamiento | 740 | 1036 | 71.4 |
| 1 | calidad | 523 | 1036 | 50.5 |
| 1 | facilidad de uso | 241 | 1036 | 23.3 |
| 1 | diseño | 232 | 1036 | 22.4 |
| 1 | precio u oferta | 230 | 1036 | 22.2 |
| 1 | servicio al cliente | 14 | 1036 | 1.4 |
| 2 | funcionamiento | 777 | 1056 | 73.6 |
| 2 | calidad | 510 | 1056 | 48.3 |
| 2 | facilidad de uso | 277 | 1056 | 26.2 |
| 2 | diseño | 247 | 1056 | 23.4 |
| 2 | precio u oferta | 204 | 1056 | 19.3 |
| 2 | servicio al cliente | 16 | 1056 | 1.5 |

## 6. Principales temas de queja por mes

| mes | tema | n |
|---|---|---|
| 1 | funcionamiento | 85 |
| 1 | precio u oferta | 32 |
| 1 | calidad | 22 |
| 1 | diseño | 10 |
| 1 | devolución | 10 |
| 2 | funcionamiento | 114 |
| 2 | calidad | 43 |
| 2 | precio u oferta | 37 |
| 2 | devolución | 13 |
| 2 | diseño | 10 |
| 3 | funcionamiento | 123 |
| 3 | calidad | 41 |
| 3 | precio u oferta | 31 |
| 3 | diseño | 12 |
| 3 | devolución | 9 |
| 4 | funcionamiento | 103 |
| 4 | calidad | 43 |
| 4 | precio u oferta | 33 |
| 4 | diseño | 7 |
| 4 | devolución | 5 |
| 5 | funcionamiento | 107 |
| 5 | calidad | 33 |
| 5 | precio u oferta | 29 |
| 5 | diseño | 11 |
| 5 | devolución | 4 |
| 6 | funcionamiento | 98 |
| 6 | calidad | 32 |
| 6 | precio u oferta | 27 |
| 6 | devolución | 13 |
| 6 | diseño | 8 |

## 7. Categorías por temporada (entran al ranking con al menos 20 reseñas analizadas)

| temporada | categoria | resenas | interacciones | enriquecidas | pct_positivo | votos_por_resena | en_ranking |
|---|---|---|---|---|---|---|---|
| 1 | Accesorios | 909 | 541 | 909 | 72 | 0.6 | sí |
| 1 | Audio | 270 | 121 | 270 | 68 | 0.45 | sí |
| 1 | Cámaras y seguridad | 103 | 121 | 103 | 59 | 1.17 | sí |
| 1 | TV y video | 64 | 64 | 64 | 75 | 1.0 | sí |
| 1 | Computadores y tablets | 64 | 156 | 64 | 64 | 2.44 | sí |
| 1 | Celulares y wearables | 45 | 20 | 45 | 49 | 0.44 | sí |
| 1 | Otros | 45 | 34 | 45 | 64 | 0.76 | sí |
| 2 | Accesorios | 926 | 394 | 926 | 72 | 0.43 | sí |
| 2 | Audio | 250 | 225 | 250 | 70 | 0.9 | sí |
| 2 | Cámaras y seguridad | 117 | 122 | 117 | 76 | 1.04 | sí |
| 2 | Computadores y tablets | 63 | 159 | 63 | 60 | 2.52 | sí |
| 2 | TV y video | 53 | 100 | 53 | 70 | 1.89 | sí |
| 2 | Otros | 46 | 40 | 46 | 54 | 0.87 | sí |
| 2 | Celulares y wearables | 45 | 51 | 45 | 58 | 1.13 | sí |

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
| 1 | Prime Day | 2 | 4 |
| 1 | Día sin IVA | 0 | 2 |
| 1 | Prime Early Access | 0 | 1 |
| 2 | Día sin IVA | 0 | 3 |
| 2 | Prime Day | 2 | 0 |
| 2 | Amor y Amistad | 0 | 1 |
| 3 | Día sin IVA | 0 | 2 |
| 3 | Prime Day | 0 | 2 |
| 3 | Regreso a clases | 2 | 0 |
| 3 | Black Friday | 0 | 1 |
| 4 | Prime Day | 0 | 5 |
| 4 | Cyber Monday | 0 | 3 |
| 4 | Black Friday | 0 | 1 |
| 5 | Black Friday | 0 | 9 |
| 5 | Cyber Monday | 0 | 2 |
| 6 | Navidad | 1 | 2 |

## 10. Reseñas que mencionan una promoción o evento

| mes | resenas | votos_utiles |
|---|---|---|
| 1 | 2 | 0 |
| 2 | 3 | 0 |
| 3 | 2 | 0 |
| 6 | 2 | 3 |

## 11. Acuerdo de cada método con las estrellas (mismas reseñas)

| metodo | n | pct_acuerdo_estrellas |
|---|---|---|
| llm | 3000 | 87.0 |
| pysentimiento | 3000 | 84.0 |

## 12. Sentimiento del LLM frente a las estrellas

| segun_estrellas | segun_llm | n |
|---|---|---|
| negativo | negativo | 491 |
| negativo | neutro | 8 |
| negativo | positivo | 1 |
| neutro | negativo | 144 |
| neutro | neutro | 47 |
| neutro | positivo | 18 |
| positivo | negativo | 91 |
| positivo | neutro | 127 |
| positivo | positivo | 2073 |
