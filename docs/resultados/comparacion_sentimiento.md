# Comparación de métodos de sentimiento

Generado con `python -m aicomprar comparar-sentimiento`. Se regenera solo al relanzar el comando.

**Base:** 154 reseñas de Amazon (julio–diciembre de 2022) que tienen las tres etiquetas. La referencia son las estrellas de la reseña: 1–2 = negativo, 3 = neutro, 4–5 = positivo. Distribución de la referencia: 108 positivas, 14 neutras y 32 negativas.

| Método | Exactitud | F1 macro |
|---|---:|---:|
| LLM local (`qwen2.5:7b`, sin ver las estrellas) | 81,8 % | 63,9 % |
| pysentimiento (BERTweet en inglés) | 81,8 % | 63,5 % |

Acuerdo entre el LLM y pysentimiento: 86,4 %.

## Matriz de confusión — LLM

| Estrellas \ Predicción | positivo | neutro | negativo | Total |
|---|---:|---:|---:|---:|
| **positivo** | 92 | 9 | 7 | 108 |
| **neutro** | 2 | 3 | 9 | 14 |
| **negativo** | 0 | 1 | 31 | 32 |

## Matriz de confusión — pysentimiento

| Estrellas \ Predicción | positivo | neutro | negativo | Total |
|---|---:|---:|---:|---:|
| **positivo** | 94 | 9 | 5 | 108 |
| **neutro** | 2 | 3 | 9 | 14 |
| **negativo** | 1 | 2 | 29 | 32 |

## Cómo leerlo

- La exactitud se ve inflada por el desbalance: la mayoría de las reseñas son de 4–5 estrellas. El F1 macro pesa igual las tres clases y es la métrica más justa para comparar.
- El neutro es la clase difícil para todos: una reseña de 3 estrellas suele mezclar elogios y quejas, y las estrellas son una referencia ruidosa, no una verdad absoluta.
- El chatbot usa la etiqueta del LLM porque, además del sentimiento, extrae temas y promociones en la misma llamada; pysentimiento sirve como control independiente.
