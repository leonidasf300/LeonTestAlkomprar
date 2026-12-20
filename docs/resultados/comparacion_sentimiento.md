# Comparación de métodos de sentimiento

Generado con `python -m aicomprar comparar-sentimiento`. Se regenera solo al relanzar el comando.

**Base:** 3000 reseñas de Amazon (julio–diciembre de 2022) que tienen las tres etiquetas. La referencia son las estrellas de la reseña: 1–2 = negativo, 3 = neutro, 4–5 = positivo. Distribución de la referencia: 2291 positivas, 209 neutras y 500 negativas.

| Método | Exactitud | F1 macro |
|---|---:|---:|
| LLM local (`qwen2.5:7b`, sin ver las estrellas) | 87,0 % | 66,2 % |
| pysentimiento (BERTweet en inglés) | 84,0 % | 62,9 % |

Acuerdo entre el LLM y pysentimiento: 86,6 %.

## Matriz de confusión — LLM

| Estrellas \ Predicción | positivo | neutro | negativo | Total |
|---|---:|---:|---:|---:|
| **positivo** | 2073 | 127 | 91 | 2291 |
| **neutro** | 18 | 47 | 144 | 209 |
| **negativo** | 1 | 8 | 491 | 500 |

## Matriz de confusión — pysentimiento

| Estrellas \ Predicción | positivo | neutro | negativo | Total |
|---|---:|---:|---:|---:|
| **positivo** | 2055 | 157 | 79 | 2291 |
| **neutro** | 58 | 47 | 104 | 209 |
| **negativo** | 18 | 63 | 419 | 500 |

## Cómo leerlo

- La exactitud se ve inflada por el desbalance: la mayoría de las reseñas son de 4–5 estrellas. El F1 macro pesa igual las tres clases y es la métrica más justa para comparar.
- El neutro es la clase difícil para todos: una reseña de 3 estrellas suele mezclar elogios y quejas, y las estrellas son una referencia ruidosa, no una verdad absoluta.
- El chatbot usa la etiqueta del LLM porque, además del sentimiento, extrae temas y promociones en la misma llamada; pysentimiento sirve como control independiente.
