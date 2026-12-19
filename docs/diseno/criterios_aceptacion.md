# Criterios de aceptación — "Earth ≈ 365"

La prueba de concepto está **terminada** cuando todas las entradas de [`features.json`](../../features.json) están en `"passes": true`. Cada una necesita evidencia registrada en `progreso.md`: el comando que la verifica y un extracto de su salida.

## Criterio principal: las 6 preguntas del enunciado

Un script de evaluación (`python -m <paquete>.eval` o similar) hace al chatbot, **sin intervención humana**, estas preguntas:

| # | Pregunta | La respuesta pasa si… |
|---|---|---|
| 1 | ¿Qué opinó la gente sobre la empresa AI Comprar SAS durante el Mes 1? | Todas las citas tienen fecha en julio de 2022, y la respuesta menciona la distribución de sentimiento calculada por SQL para julio (±5 puntos porcentuales) |
| 2 | ¿Cuál fue la percepción general de los usuarios durante la primera temporada? | Las citas están entre julio y septiembre de 2022, y la respuesta reporta el sentimiento predominante de la temporada 1 según SQL |
| 3 | ¿Qué productos tuvieron mayor visibilidad o interés por parte de los usuarios durante los meses 3 y 4? | La respuesta nombra al menos 2 de las 3 categorías o productos con más reseñas e interacciones (`helpful_vote`) en septiembre y octubre de 2022 según SQL |
| 4 | ¿Qué descuentos o promociones generaron mayor interacción? | La respuesta nombra al menos 1 de los 3 eventos o promociones más mencionados según SQL, cita al menos una **noticia** del recolector, y reconoce la limitación si los datos son escasos |
| 5 | ¿Cuáles fueron las principales quejas de los usuarios durante el mes 5? | La respuesta incluye el tema de queja n.º 1 de noviembre de 2022 según SQL, y las citas son reseñas negativas de noviembre |
| 6 | ¿Qué productos o categorías recibieron mejores comentarios? | La respuesta nombra la categoría con mayor % de sentimiento positivo (con un mínimo de N reseñas) según SQL |

**Además, en las 6 respuestas:**
- están **en español**;
- tienen **al menos 2 citas**, y cada cita (`id` del registro) **existe en la base**;
- el script imprime una tabla de PASA/FALLA por pregunta y termina con código 0 solo si las 6 pasan.

La "verdad" se calcula con consultas SQL independientes del chatbot, dentro del mismo script.

## Otros criterios

| Área | Criterio |
|---|---|
| Datos | `registros` contiene ≥ 2.500 reseñas de Amazon (julio–diciembre de 2022, ~500 por mes) y ≥ 30 noticias; todas con fecha, fuente y contenido |
| Contrato | Test: cada fuente entrega `Registro` válidos (campos obligatorios, tipos, fechas dentro de la ventana) |
| Sentimiento | Tabla de exactitud y matriz de confusión del LLM y de pysentimiento contra las estrellas, guardada en `docs/resultados/` |
| Robustez | Con Ollama apagado, la interfaz muestra un mensaje claro (sin traza); con un JSON inválido del LLM, se reintenta y luego se usa un valor por defecto registrado en el log |
| Enriquecimiento parcial | En la construcción con Fable: ≥ 600 reseñas enriquecidas (100 por mes) y todas las noticias; todas las reseñas cargadas con embeddings |
| Comando nocturno | `scripts/completar_enriquecimiento.py` enriquece los pendientes, completa los embeddings y regenera la evaluación de las 6 preguntas, la tabla de sentimiento y el export; con `--limite N` procesa solo N |
| Reanudable | Interrumpir el enriquecimiento y volver a lanzarlo continúa donde iba, sin duplicar |
| Docker | Desde un clon limpio: `docker compose up` levanta db, ollama y app; el comando de ingesta documentado carga los datos; la app responde una pregunta en `http://localhost:8501` |
| Nube preparada | Con `LLM_PROVIDER=anthropic` el código usa el proveedor de Anthropic (test con mock; sin llamadas reales) |
| Entregables | `entregables/base_procesada.csv` (o `.parquet`) con fecha, fuente, contenido y etiquetas; README completo con la sección de limitaciones; borrador de `docs/resultados/hallazgos.md` |
| Calidad | `pytest` pasa; sin credenciales en el repo; `.env.example` documentado |
