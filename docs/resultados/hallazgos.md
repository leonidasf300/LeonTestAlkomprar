# Hallazgos: percepción de clientes, julio–diciembre de 2022

**Para:** área de Mercadeo de AI Comprar SAS · **Estado:** borrador

**Base:** 3.000 reseñas de clientes de productos de electrónica (500 por mes) y 170 noticias del sector en Colombia. De las reseñas, 600 (100 por mes) se analizaron con un modelo de lenguaje para extraer sentimiento, temas y promociones. La temporada 1 va de julio a septiembre y la temporada 2 de octubre a diciembre (Black Friday y Navidad).

Cada cifra sale de una consulta reproducible: la referencia **[Tn]** indica la tabla correspondiente en [cifras_hallazgos.md](cifras_hallazgos.md), que se regenera con `uv run python scripts/cifras_hallazgos.py`. Las reseñas provienen de Amazon (Estados Unidos) y se usan como sustituto de las opiniones de clientes de la empresa; ver las limitaciones al final.

## Resumen

1. **La percepción es estable y mayoritariamente positiva:** 70% de reseñas positivas en ambas temporadas, y las negativas bajan levemente de 25,3% a 23,7% [T2].
2. **El problema principal no es el precio, sino que el producto falle:** "funcionamiento" aparece en el 86–88% de las reseñas negativas [T4].
3. **Las quejas por precio caen a la mitad en la temporada de ofertas:** pasan del 32,9% al 21,1% de las reseñas negativas, mientras que suben las quejas por calidad y aparece el servicio al cliente [T4].
4. **Computadores y tablets es la categoría que más se consulta y la que peor se valora:** 2,4–2,5 votos útiles por reseña (entre cuatro y seis veces más que Accesorios) y solo 42–44% de reseñas positivas [T7].
5. **Las promociones se ven en las noticias, no en las opiniones:** solo 1 de las 600 reseñas analizadas menciona una promoción [T10]. Black Friday domina las noticias de noviembre [T9]. Con estos datos no se puede medir qué promoción generó más interacción.

## 1. Percepción por temporada y mes

| | Temporada 1 (jul–sep) | Temporada 2 (oct–dic) |
|---|---:|---:|
| Reseñas positivas | 70,0% | 70,3% |
| Reseñas negativas | 25,3% | 23,7% |
| Reseñas neutras | 4,7% | 6,0% |

Fuente: [T2], 300 reseñas analizadas por temporada.

- **Mejores meses:** julio (mes 1) tiene la mayor proporción de reseñas positivas (75%) y el promedio de estrellas más alto (4,21) [T1, T3]. Coincide con Prime Day.
- **Punto bajo:** septiembre y octubre (meses 3 y 4) concentran las reseñas más negativas (30% y 28%) [T3]. Agosto tiene el promedio de estrellas más bajo (4,08) y la mayor proporción de calificaciones de 1–2 estrellas (18,2%) [T1].
- **Recuperación al cierre de año:** noviembre y diciembre vuelven al 72% de positivas y al 21–22% de negativas [T3].
- Las variaciones son moderadas: las calificaciones de 1–2 estrellas se mueven entre 15,6% y 18,2% en todo el semestre [T1].

## 2. De qué se quejan y qué valoran los clientes

**Quejas** (% de las reseñas negativas que mencionan cada tema) [T4]:

| Tema | Temporada 1 | Temporada 2 |
|---|---:|---:|
| Funcionamiento (fallas, dejó de servir, batería) | 88,2% | 85,9% |
| Calidad | 28,9% | 33,8% |
| Precio u oferta | 32,9% | 21,1% |
| Servicio al cliente | — | 8,5% |
| Devolución | 7,9% | — |

- El funcionamiento es la primera queja en **todos** los meses [T6]. En noviembre (mes 5, una de las preguntas del enunciado) le siguen la calidad y el diseño [T6].
- En la temporada de ofertas el precio deja de ser un motivo de queja tan frecuente, pero suben las quejas por calidad. Además, el servicio al cliente entra entre los seis temas principales, posiblemente por el mayor volumen de compras y regalos de fin de año.

**Elogios** (% de las reseñas positivas) [T5]: funcionamiento (65–67%), calidad (52–53%) y facilidad de uso (27%). El precio aparece en solo una de cada cinco reseñas positivas, así que los clientes satisfechos valoran que el producto funcione bien más que su precio.

## 3. Categorías

Ranking de categorías con al menos 20 reseñas analizadas por temporada [T7]:

| Temporada | Mejor valorada | % positivas | Le siguen |
|---|---|---:|---|
| 1 | Accesorios (188 reseñas) | 74% | Cámaras y seguridad 65%, Audio 63% |
| 2 | Cámaras y seguridad (25 reseñas) | 76% | Accesorios 73%, Audio 67% |

- **Accesorios** concentra el volumen, con el 61% de las reseñas cargadas (909 y 926 por temporada), y mantiene una valoración alta y estable [T7].
- **Audio** mejora en la temporada 2: pasa de 63% a 67% de positivas y duplica sus votos útiles, de 121 a 225 (de 0,45 a 0,90 por reseña) [T7]. Encaja con la temporada de regalos.
- **Computadores y tablets** tiene la menor proporción de reseñas positivas (42% y 44%, sobre 12 y 16 reseñas analizadas, por debajo del mínimo del ranking) y, a la vez, el mayor interés: 2,44 y 2,52 votos útiles por reseña [T7]. Es una compra de alta consideración en la que los clientes leen las opiniones antes de decidir.

## 4. Promociones y campañas

- Las promociones con nombre aparecen en las noticias [T9]: Prime Day en julio y su edición de octubre (5 noticias), Día sin IVA de julio a septiembre, Black Friday en noviembre (9 noticias, el pico del semestre), Cyber Monday en octubre y noviembre, y Navidad en diciembre. Octubre y noviembre tienen el mayor número de noticias sobre promociones (13 cada uno) [T8].
- Los clientes casi no mencionan promociones en sus reseñas: 1 de 600 [T10]. Hablan del producto, no de la campaña con la que lo compraron.
- **No es posible medir qué promoción generó más interacción con estos datos.** La única métrica de interacción disponible son los votos útiles de las reseñas, y las reseñas no mencionan las campañas. El chatbot lo advierte cuando se le pregunta. Ver la recomendación 5.

## 5. Comparación de métodos de sentimiento

Sobre las mismas 600 reseñas, usando las estrellas como referencia (1–2 negativo, 3 neutro, 4–5 positivo) [T11, T12; detalle en [comparacion_sentimiento.md](comparacion_sentimiento.md)]:

| Método | Coincide con las estrellas | F1 macro |
|---|---:|---:|
| Modelo de lenguaje local (qwen2.5 7B) | 87,3% | 66,8% |
| pysentimiento (modelo especializado) | 84,3% | 65,5% |

- El modelo de lenguaje es algo mejor y, además, extrae temas y promociones en la misma lectura, por eso es el que usa el chatbot.
- Detecta 97 de las 100 reseñas de 1–2 estrellas como negativas [T12].
- **Las reseñas de 3 estrellas se leen como quejas:** el modelo clasifica 28 de 42 como negativas [T12]. Un "3" se comporta más como un cliente insatisfecho que como uno neutral.
- **Hay quejas escondidas en buenas calificaciones:** 22 reseñas de 4–5 estrellas tienen texto negativo [T12]. Las estrellas solas las pasan por alto.

## 6. Oportunidades para Mercadeo

1. **Atacar las fallas tempranas del producto.** Si el 86–88% de las quejas son por funcionamiento, conviene un protocolo de cambio rápido en los primeros días tras la compra, y usar el chatbot para identificar qué productos y marcas concentran esas quejas antes de promocionarlos.
2. **Computadores y tablets: convertir el interés en confianza.** Es la categoría más consultada y la peor valorada. Conviene publicar guías comparativas, fichas técnicas más claras, garantía extendida visible y asesoría antes de la compra.
3. **Reforzar el servicio al cliente de noviembre y diciembre.** Las quejas por servicio aparecen en la temporada de mayor volumen, así que conviene planear capacidad de atención y políticas de cambio de regalos antes de Black Friday.
4. **Reforzar las campañas de julio a septiembre.** En esa temporada el precio pesa más en las quejas (32,9% de las reseñas negativas) y septiembre es el mes más débil. Día sin IVA y Prime Day son oportunidades para mover la percepción de precio en ese periodo.
5. **Medir las promociones en la fuente.** Para responder qué promoción funciona mejor se necesitan datos que hoy no existen en estas fuentes: códigos de campaña en ventas y encuestas, y comentarios de redes sociales recolectados con las API oficiales. La solución ya admite el canal de redes sociales para incorporarlos.
6. **Leer las reseñas de 3 estrellas y las quejas escondidas en calificaciones altas.** Son clientes recuperables, y el chatbot permite filtrarlas por mes, tema y categoría.
7. **Usar las fortalezas en la comunicación.** Los clientes satisfechos destacan que el producto funciona y es de calidad. Accesorios, Cámaras y seguridad y Audio en la temporada de regalos son las categorías con mejor percepción para protagonizar campañas.

## Limitaciones de esta lectura

- *AI Comprar SAS* es ficticia. Las reseñas son de clientes de Amazon en Estados Unidos y en inglés, y se usan como sustituto. Los hallazgos ilustran el método más que describir a una empresa real.
- El sentimiento y los temas salen de una muestra de 600 reseñas (100 por mes). Las diferencias de pocos puntos entre meses pueden ser ruido muestral, y las categorías pequeñas (menos de 20 reseñas analizadas) son solo señales.
- El volumen de reseñas por mes es fijo (500) por diseño de la muestra, así que no sirve para comparar el interés entre meses. Para eso se usan los votos útiles.
- Los temas los asigna un modelo de 7B. "Funcionamiento" es una categoría amplia, así que para detallar las fallas conviene leer las reseñas citadas por el chatbot.
- El análisis de la base completa (3.000 reseñas) se ejecuta con `scripts/completar_enriquecimiento.py`, que regenera estas cifras al terminar.
