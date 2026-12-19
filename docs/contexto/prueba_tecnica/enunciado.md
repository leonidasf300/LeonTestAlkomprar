# Prueba técnica — Analista de Inteligencia Artificial

Transcripción de [Prueba_Tecnica_Analista_IA.xlsx](Prueba_Tecnica_Analista_IA.xlsx), para leerla sin abrir Excel.

## Información general

Prueba realizada para postulación al cargo "Analista de Inteligencia Artificial". Los componentes a evaluar son: recolección y procesamiento de datos, desarrollo de chatbots / agentes conversacionales, arquitectura y calidad del código, contenerización (Dockerizado) y análisis de resultados.

**Herramientas y software:** el lenguaje de programación obligatorio es Python. Para las demás herramientas (fuentes y extracción de datos, modelos de IA, contenerización, bases de datos vectoriales, interfaz, visualizaciones, entre otras) NO hay restricción alguna. Se recomienda usar Ollama para ejecutar localmente un modelo de lenguaje para ser consumido por el chatbot.

## Proyecto: Análisis de sentimientos y percepción de la empresa XXXXX SAS

### Contexto
El área de Mercadeo está evaluando la percepción que han tenido los clientes y usuarios sobre la empresa XXXXX SAS durante los últimos seis (6) meses, con especial interés en dos temporadas comerciales:
- **Temporada mes 1 al mes 3:** opiniones, comentarios y reacciones frente a las campañas, promociones, productos y experiencias de la temporada.
- **Temporada mes 4 al mes 6:** percepción frente a las ofertas, descuentos, productos destacados y campañas comerciales de la temporada.

### Objetivo
Desarrollar una solución que permita recopilar, procesar y analizar información pública (Facebook, Instagram, X, anuncios, publicaciones, web en general, ...) sobre la percepción de los usuarios respecto a la empresa XXXXX SAS, con la cual se deberá construir un chatbot/agente conversacional que responda preguntas en lenguaje natural, con respuestas sustentadas en la información recopilada.

> Nota: el objetivo no es solamente desarrollar un chatbot, sino construir una solución que transforme información pública dispersa en conocimiento útil para la toma de decisiones del área de Mercadeo.

### Sustentación
Sustentación de máximo 15 minutos, presencial, donde se muestren los procesos llevados a cabo en la resolución del proyecto junto a los hallazgos y desafíos más importantes.

## Preguntas de ejemplo para el chatbot

| # | Pregunta |
|---|---|
| 1 | ¿Qué opinó la gente sobre la empresa XXXXX SAS durante el Mes 1? |
| 2 | ¿Cuál fue la percepción general de los usuarios durante la primera temporada? |
| 3 | ¿Qué productos tuvieron mayor visibilidad o interés por parte de los usuarios durante los meses 3 y 4? |
| 4 | ¿Qué descuentos o promociones generaron mayor interacción? |
| 5 | ¿Cuáles fueron las principales quejas de los usuarios durante el mes 5? |
| 6 | ¿Qué productos o categorías recibieron mejores comentarios? |

## Entregables

| # | Entregable | Descripción |
|---|---|---|
| 1 | Código fuente | Proyecto desarrollado en Python. |
| 2 | Base de información | Conjunto de datos recopilados y procesados (con fecha, fuente y contenido de cada registro, cuando estén disponibles). |
| 3 | Chatbot funcional | Solución local que permita realizar consultas sobre la percepción de los usuarios. |
| 4 | Docker (contenerización) | Dockerfile construido con Docker o herramientas open source (Podman, etc.) con la configuración necesaria para contenerizar el proyecto. |
| 5 | Documentación | README con instrucciones para instalar, configurar y ejecutar la solución, incluyendo requisitos, dependencias y limitaciones encontradas. |
| 6 | Resultados del análisis | Breve resumen de los principales hallazgos, tendencias y oportunidades de mejora identificadas. |

## Consideraciones
- Las herramientas son de uso libre, pagas u open source; la única restricción es usar Python para el desarrollo del chatbot.
- Respetar las condiciones de acceso de cada plataforma al seleccionar fuentes y herramientas de extracción.
- Se recomienda usar herramientas de IA de ejecución local (como Ollama) para el consumo del LLM.
- Se valorarán las buenas prácticas de programación: modularidad, manejo de errores y organización del código.
- Documentar cualquier limitación encontrada durante la recolección de información.
- No es obligatorio desplegar en servicios pagos de nube; puede ser en plataformas open source o en ejecución local.
