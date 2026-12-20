# Hallazgos: percepción de clientes, julio–diciembre de 2022

**Para:** área de Mercadeo de AI Comprar SAS · **Estado:** borrador

**Base:** 3.000 reseñas de clientes de productos de electrónica (500 por mes) y 170 noticias del sector en Colombia. Todas se analizaron con un modelo de lenguaje para extraer sentimiento, temas y promociones. La temporada 1 va de julio a septiembre y la temporada 2 de octubre a diciembre (Black Friday y Navidad).

Cada cifra sale de una consulta reproducible: la referencia **[Tn]** indica la tabla correspondiente en [cifras_hallazgos.md](cifras_hallazgos.md), que se regenera con `uv run python scripts/cifras_hallazgos.py`. Las reseñas provienen de Amazon (Estados Unidos) y se usan como sustituto de las opiniones de clientes de la empresa; ver las limitaciones al final.

## Resumen

1. **La percepción es estable y mayoritariamente positiva:** cerca del 70% de reseñas positivas en ambas temporadas (69,1% y 70,4%), y las negativas bajan levemente de 24,5% a 23,9% [T2].
2. **El problema principal no es el precio, sino que el producto falle:** "funcionamiento" aparece en el 86–88% de las reseñas negativas [T4].
3. **En la temporada de ofertas cambia el tipo de queja:** el precio pesa menos (del 27,2% al 24,9% de las reseñas negativas), la calidad pesa más (del 28,8% al 30,2%) y el servicio al cliente entra entre las quejas principales (7,8%) [T4].
4. **Computadores y tablets es la categoría que más se consulta y está por debajo del promedio:** 2,4–2,5 votos útiles por reseña (entre cuatro y seis veces más que Accesorios), con 60–64% de reseñas positivas frente a cerca del 70% general [T7].
5. **Las promociones se ven en las noticias, no en las opiniones:** solo 9 de las 3.000 reseñas mencionan una promoción [T10]. Black Friday domina las noticias de noviembre [T9]. Con estos datos no se puede medir qué promoción generó más interacción.

## 1. Percepción por temporada y mes

| | Temporada 1 (jul–sep) | Temporada 2 (oct–dic) |
|---|---:|---:|
| Reseñas positivas | 69,1% | 70,4% |
| Reseñas negativas | 24,5% | 23,9% |
| Reseñas neutras | 6,4% | 5,7% |

Fuente: [T2], 1.500 reseñas analizadas por temporada.

- **Mejor mes:** julio (mes 1) tiene la mayor proporción de reseñas positivas (73,2%), la menor de negativas (20,0%) y el promedio de estrellas más alto (4,21) [T1, T3]. Coincide con Prime Day.
- **Punto bajo:** agosto y septiembre (meses 2 y 3) tienen la mayor proporción de reseñas negativas (26,8% cada uno) [T3]. Agosto tiene además el promedio de estrellas más bajo (4,08) y la mayor proporción de calificaciones de 1–2 estrellas (18,2%) [T1].
- **Recuperación gradual hasta fin de año:** las negativas bajan mes a mes desde septiembre (24,4% en octubre, 24,0% en noviembre y 23,2% en diciembre), y noviembre y diciembre vuelven al 71% de positivas [T3].
- Las variaciones son moderadas: las calificaciones de 1–2 estrellas se mueven entre 15,6% y 18,2% en todo el semestre [T1].

## 2. De qué se quejan y qué valoran los clientes

**Quejas** (% de las reseñas negativas que mencionan cada tema) [T4]:

| Tema | Temporada 1 | Temporada 2 |
|---|---:|---:|
| Funcionamiento (fallas, dejó de servir, batería) | 87,5% | 86,0% |
| Calidad | 28,8% | 30,2% |
| Precio u oferta | 27,2% | 24,9% |
| Servicio al cliente | — | 7,8% |
| Diseño | 8,7% | 7,3% |
| Devolución | 8,7% | 6,1% |

- El funcionamiento es la primera queja en **todos** los meses [T6]. En noviembre (mes 5, una de las preguntas del enunciado) le siguen la calidad y el precio [T6].
- En la temporada de ofertas el precio deja de ser un motivo de queja tan frecuente, pero suben las quejas por calidad. Además, el servicio al cliente entra entre los seis temas principales, posiblemente por el mayor volumen de compras y regalos de fin de año.

**Elogios** (% de las reseñas positivas) [T5]: funcionamiento (71–74%), calidad (48–50%) y facilidad de uso (23–26%). El precio aparece en solo una de cada cinco reseñas positivas (19–22%), así que los clientes satisfechos valoran que el producto funcione bien más que su precio.

## 3. Categorías

Ranking de categorías por temporada (todas superan el mínimo de 20 reseñas analizadas) [T7]:

| Temporada | Mejor valorada | % positivas | Le siguen | Peor valorada |
|---|---|---:|---|---|
| 1 | TV y video (64 reseñas) | 75% | Accesorios 72%, Audio 68% | Celulares y wearables 49% |
| 2 | Cámaras y seguridad (117 reseñas) | 76% | Accesorios 72%, Audio 70%, TV y video 70% | Otros 54% |

- **Accesorios** concentra el volumen, con el 61% de las reseñas (909 y 926 por temporada), y mantiene una valoración alta y estable (72%) [T7].
- **Cámaras y seguridad** es el mayor salto del semestre: pasa de 59% a 76% de positivas y queda primera en la temporada 2 [T7].
- **Audio** mejora en la temporada 2: pasa de 68% a 70% de positivas y casi duplica sus votos útiles, de 121 a 225 (de 0,45 a 0,90 por reseña) [T7]. Encaja con la temporada de regalos. **TV y video** también gana interés (de 1,0 a 1,9 votos por reseña).
- **Computadores y tablets** tiene el mayor interés, con 2,44 y 2,52 votos útiles por reseña, y una valoración por debajo del promedio (64% y 60%) [T7]. Es una compra de alta consideración en la que los clientes leen las opiniones antes de decidir.
- **Celulares y wearables** es la peor valorada de la temporada 1 (49%) y mejora a 58% en la temporada 2 [T7].

## 4. Promociones y campañas

- Las promociones con nombre aparecen en las noticias [T9]: Prime Day en julio y su edición de octubre (5 noticias), Día sin IVA de julio a septiembre, Black Friday en noviembre (9 noticias, el pico del semestre), Cyber Monday en octubre y noviembre, y Navidad en diciembre. Octubre y noviembre tienen el mayor número de noticias sobre promociones (13 cada uno) [T8].
- Los clientes casi no mencionan promociones en sus reseñas: 9 de 3.000 [T10], sobre todo Prime Day y Regreso a clases [T9]. Hablan del producto, no de la campaña con la que lo compraron.
- **No es posible medir qué promoción generó más interacción con estos datos.** La única métrica de interacción disponible son los votos útiles de las reseñas, y las reseñas casi no mencionan las campañas. El chatbot lo advierte cuando se le pregunta. Ver la recomendación 5.

## 5. Comparación de métodos de sentimiento

Sobre las mismas 3.000 reseñas, usando las estrellas como referencia (1–2 negativo, 3 neutro, 4–5 positivo) [T11, T12; detalle en [comparacion_sentimiento.md](comparacion_sentimiento.md)]:

| Método | Coincide con las estrellas | F1 macro |
|---|---:|---:|
| Modelo de lenguaje local (qwen2.5 7B) | 87,0% | 66,2% |
| pysentimiento (modelo especializado) | 84,0% | 62,9% |

- El modelo de lenguaje es algo mejor y, además, extrae temas y promociones en la misma lectura, por eso es el que usa el chatbot.
- Detecta 491 de las 500 reseñas de 1–2 estrellas como negativas [T12].
- **Las reseñas de 3 estrellas se leen como quejas:** el modelo clasifica 144 de 209 como negativas [T12]. Un "3" se comporta más como un cliente insatisfecho que como uno neutral.
- **Hay quejas escondidas en buenas calificaciones:** 91 reseñas de 4–5 estrellas tienen texto negativo [T12]. Las estrellas solas las pasan por alto.

## 6. Oportunidades para Mercadeo

1. **Atacar las fallas tempranas del producto.** Si el 86–88% de las quejas son por funcionamiento, conviene un protocolo de cambio rápido en los primeros días tras la compra, y usar el chatbot para identificar qué productos y marcas concentran esas quejas antes de promocionarlos.
2. **Computadores y tablets: convertir el interés en confianza.** Es la categoría más consultada y está por debajo del promedio de valoración. Conviene publicar guías comparativas, fichas técnicas más claras, garantía extendida visible y asesoría antes de la compra. Celulares y wearables necesita la misma atención en la primera mitad del semestre.
3. **Reforzar el servicio al cliente de noviembre y diciembre.** Las quejas por servicio aparecen en la temporada de mayor volumen, así que conviene planear capacidad de atención y políticas de cambio de regalos antes de Black Friday.
4. **Reforzar las campañas de julio a septiembre.** En esa temporada el precio pesa más en las quejas (27,2% de las reseñas negativas) y agosto y septiembre son los meses más débiles. Día sin IVA y Prime Day son oportunidades para mover la percepción de precio en ese periodo.
5. **Medir las promociones en la fuente.** Para responder qué promoción funciona mejor se necesitan datos que hoy no existen en estas fuentes: códigos de campaña en ventas y encuestas, y comentarios de redes sociales recolectados con las API oficiales. La solución ya admite el canal de redes sociales para incorporarlos.
6. **Leer las reseñas de 3 estrellas y las quejas escondidas en calificaciones altas.** Son clientes recuperables (más de 230 en el semestre), y el chatbot permite filtrarlas por mes, tema y categoría.
7. **Usar las fortalezas en la comunicación.** Los clientes satisfechos destacan que el producto funciona y es de calidad. Cámaras y seguridad, Accesorios, Audio y TV y video en la temporada de regalos son las categorías con mejor percepción para protagonizar campañas.

## Limitaciones de esta lectura

- *AI Comprar SAS* es ficticia. Las reseñas son de clientes de Amazon en Estados Unidos y en inglés, y se usan como sustituto. Los hallazgos ilustran el método más que describir a una empresa real.
- Las diferencias de uno o dos puntos entre meses o temporadas pueden ser ruido. Las categorías pequeñas (45–64 reseñas por temporada) se mueven más que Accesorios o Audio.
- El volumen de reseñas por mes es fijo (500) por diseño de la muestra, así que no sirve para comparar el interés entre meses. Para eso se usan los votos útiles.
- Los temas los asigna un modelo de 7B. "Funcionamiento" es una categoría amplia, así que para detallar las fallas conviene leer las reseñas citadas por el chatbot.
