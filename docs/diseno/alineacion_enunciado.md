# Alineación con el enunciado

Revisión del diseño ([arquitectura.md](arquitectura.md)) contra cada punto de [Prueba_Tecnica_Analista_IA.xlsx](../contexto/prueba_tecnica/Prueba_Tecnica_Analista_IA.xlsx).

Leyenda: ✅ cubierto · ⚠️ cubierto parcialmente o con riesgo · ❌ falta

## Componentes evaluados

| Componente | Estado | Cómo lo cubrimos / qué falta |
|---|---|---|
| Recolección y procesamiento de datos | ⚠️ | Procesamiento: ✅. Recolección: solo descargamos un dataset ya armado (Amazon 2023). El evaluador puede esperar **recolección propia** de fuentes públicas. **Mitigación:** ver la brecha 1 |
| Desarrollo de chatbots / agentes | ✅ | Flujo fijo con filtros, SQL y pgvector, y respuestas con citas |
| Arquitectura y calidad del código | ✅ | Fuentes intercambiables, proveedores intercambiables, tests. El prompt debe exigir modularidad y manejo de errores |
| Contenerización | ✅ | Dockerfile + docker compose (app, Postgres + pgvector, Ollama) |
| Análisis de resultados | ✅ | Hallazgos por temporada, comparación de métodos de sentimiento, oportunidades de mejora |

## Contexto y objetivo

| Requisito | Estado | Nota |
|---|---|---|
| Percepción de "XXXXX SAS" en los **últimos 6 meses** | ⚠️ | Usamos julio–diciembre de 2022 con una empresa ficticia (AI Comprar SAS). Es defendible, pero hay que **decirlo de frente** en el README y la sustentación: el período y la empresa son configurables, y con datos actuales el sistema funciona igual |
| Temporada 1 (meses 1–3): campañas, promociones, productos, experiencias | ✅ | Julio–septiembre de 2022, con Prime Day |
| Temporada 2 (meses 4–6): ofertas, descuentos, productos destacados | ⚠️ | Octubre–diciembre, con Black Friday y Navidad. Pero solo ~3.600 de 141 mil reseñas mencionan ofertas: las reseñas hablan de productos, no de campañas |
| Fuentes: Facebook, Instagram, X, anuncios, publicaciones, web | ❌ | No hay redes sociales ni anuncios. Ver la brecha 1 |
| Chatbot que responde en lenguaje natural, sustentado en los datos | ✅ | Citas obligatorias y "no hay datos suficientes" cuando aplica |
| Nota: conocimiento útil para Mercadeo, no solo un chatbot | ✅ | Panel de tendencias y documento de hallazgos y oportunidades |

## Preguntas de ejemplo

| # | Pregunta | Estado | Cómo se responde |
|---|---|---|---|
| 1 | ¿Qué opinó la gente durante el mes 1? | ✅ | Filtro mes = julio, distribución de sentimiento, temas y citas |
| 2 | Percepción general de la primera temporada | ✅ | Filtro T1, la misma lógica |
| 3 | Productos con mayor visibilidad o interés en los meses 3 y 4 | ✅ | Ranking por volumen de reseñas y `helpful_vote`, por producto y categoría |
| 4 | Descuentos o promociones con mayor interacción | ⚠️ | Solo hay reseñas que *mencionan* ofertas, y `helpful_vote` como proxy. No hay datos de campañas reales. Ver la brecha 2 |
| 5 | Principales quejas del mes 5 | ✅ | Filtro noviembre, sentimiento negativo y top temas |
| 6 | Productos o categorías con mejores comentarios | ✅ | Ranking por sentimiento positivo, con un mínimo de N reseñas |

## Entregables

| # | Entregable | Estado | Nota |
|---|---|---|---|
| 1 | Código fuente en Python | ✅ | — |
| 2 | Base de información con fecha, fuente y contenido | ⚠️ | `data/` está fuera de git, así que **hay que entregar un export**: CSV o Parquet de la muestra procesada y enriquecida (~3.000 registros, unos pocos MB) en `entregables/` o adjunto al correo. ¡No olvidarlo! |
| 3 | Chatbot funcional local | ✅ | Streamlit + Ollama |
| 4 | Docker | ✅ | Dockerfile + compose |
| 5 | README con instalación, configuración, ejecución, requisitos, dependencias y **limitaciones** | ✅ | La sección de limitaciones debe incluir: dataset en inglés, período 2022, descarga parcial, sin redes sociales, licencia |
| 6 | Resumen de hallazgos, tendencias y oportunidades de mejora | ✅ | `docs/resultados/hallazgos.md` |

## Consideraciones

| Consideración | Estado |
|---|---|
| Python para el chatbot | ✅ |
| Respetar las condiciones de acceso de cada plataforma | ✅ Dataset académico citado, sin scraping de redes |
| IA local (Ollama) | ✅ (la API de Claude solo en la opción de nube) |
| Modularidad, manejo de errores y organización | ✅ Hay que exigirlo explícitamente en el prompt maestro |
| Documentar las limitaciones de la recolección | ✅ |
| Sin nube paga obligatoria | ✅ |

## Brechas y propuestas

> **Decisión:** se agrega el recolector de noticias (brecha 1) al alcance de la prueba de concepto. Ver la sección 2.1 de [arquitectura.md](arquitectura.md). Las brechas 2, 3 y 4 quedan cubiertas en `features.json`.

1. **Recolección propia y fuentes del enunciado (redes, web).** Es la brecha más visible, porque "recolección de datos" es un componente evaluado. Propuesta: agregar al alcance de la prueba de concepto **un recolector pequeño y real**: noticias y publicaciones web sobre la empresa real del sector, por RSS (Google News) o desde sitios de noticias, en el mismo esquema `Registro` con `fuente=web_noticias`.
   - Demuestra recolección propia y el cambio de fuente, y habla de campañas y promociones reales: Black Friday y otras temporadas.
   - Sin login, respetando robots.txt y a ritmo bajo.
   - Las redes sociales quedan documentadas como limitación, con la ruta legal: Graph API con las cuentas de la empresa o una herramienta de social listening.
2. **Pregunta 4 (promociones e interacción).** Las reseñas apenas hablan de promociones. El recolector de noticias de la brecha 1 aporta las campañas. Si no se agrega, la respuesta del chatbot debe reconocer la limitación en vez de inventar.
3. **Entregable 2.** Hay que añadir a la lista de funcionalidades un export de la base procesada en `entregables/`.
4. **Período y empresa.** Hay que explicar en el README y la sustentación por qué 2022 y por qué una empresa ficticia, y que ambos son configurables.
