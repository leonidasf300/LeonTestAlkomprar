# Comparación de métodos de sentimiento

Generado con `python -m aicomprar comparar-sentimiento`. Se regenera solo al relanzar el comando.

**Base:** 3 reseñas de Amazon (julio–diciembre de 2022) que tienen las tres etiquetas. La referencia son las estrellas de la reseña: 1–2 = negativo, 3 = neutro, 4–5 = positivo. Distribución de la referencia: 1 positivas, 1 neutras y 1 negativas.

| Método | Exactitud | F1 macro |
|---|---:|---:|
| LLM local (`qwen2.5:7b`, sin ver las estrellas) | 66,7 % | 55,6 % |
| pysentimiento (BERTweet en inglés) | 100,0 % | 100,0 % |

Acuerdo entre el LLM y pysentimiento: 66,7 %.

## Matriz de confusión — LLM

| Estrellas \ Predicción | positivo | neutro | negativo | Total |
|---|---:|---:|---:|---:|
| **positivo** | 1 | 0 | 0 | 1 |
| **neutro** | 1 | 0 | 0 | 1 |
| **negativo** | 0 | 0 | 1 | 1 |

## Matriz de confusión — pysentimiento

| Estrellas \ Predicción | positivo | neutro | negativo | Total |
|---|---:|---:|---:|---:|
| **positivo** | 1 | 0 | 0 | 1 |
| **neutro** | 0 | 1 | 0 | 1 |
| **negativo** | 0 | 0 | 1 | 1 |

## Cómo leerlo

- La exactitud se ve inflada por el desbalance: la mayoría de las reseñas son de 4–5 estrellas. El F1 macro pesa igual las tres clases y es la métrica más justa para comparar.
- El neutro es la clase difícil para todos: una reseña de 3 estrellas suele mezclar elogios y quejas, y las estrellas son una referencia ruidosa, no una verdad absoluta.
- El chatbot usa la etiqueta del LLM porque, además del sentimiento, extrae temas y promociones en la misma llamada; pysentimiento sirve como control independiente.
