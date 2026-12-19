# AI Comprar SAS — Percepción de clientes y chatbot

Prueba técnica para el cargo de Analista de IA. El proyecto analiza la percepción de los clientes de un retailer de tecnología a partir de reseñas públicas y ofrece un chatbot local que responde preguntas en español, con citas a los datos.

> Estado: diseño cerrado; la construcción empieza el 19 de diciembre. Las instrucciones de instalación y ejecución se añadirán con la prueba de concepto.

## Documentación

| Documento | Contenido |
|---|---|
| [PLAN.md](PLAN.md) | Plan de trabajo y estado |
| [docs/contexto/prueba_tecnica/enunciado.md](docs/contexto/prueba_tecnica/enunciado.md) | Enunciado de la prueba (transcrito del Excel) |
| [docs/contexto/build_day/](docs/contexto/build_day/build_day_prompts.md) | Prompts de ejemplo del Build Day que inspiran el prompt maestro |
| [docs/investigacion/prompts_y_fable.md](docs/investigacion/prompts_y_fable.md) | Guías de Anthropic para prompts de alto nivel y Claude Fable 5.2 |
| [docs/investigacion/datasets.md](docs/investigacion/datasets.md) | Datasets evaluados y análisis de Amazon Reviews 2023 |
| [docs/diseno/decisiones.md](docs/diseno/decisiones.md) | Decisiones tomadas y su discusión |
| [docs/diseno/arquitectura.md](docs/diseno/arquitectura.md) | Arquitectura: local para la entrega, preparada para la nube |

## Estructura

```
PLAN.md · README.md
docs/
  contexto/        enunciado de la prueba y prompts del Build Day
  investigacion/   prompts y Fable 5.2, datasets
  diseno/          decisiones y arquitectura
scripts/
  exploracion/     scripts usados para evaluar Amazon Reviews 2023
data/              datos crudos y procesados (no se suben a git)
```

## Datos

Amazon Reviews 2023 (McAuley Lab), categoría Electronics, julio–diciembre de 2022.

> Hou, Y., Li, J., He, Z., Yan, A., Chen, X., & McAuley, J. (2024). *Bridging Language and Items for Retrieval and Recommendation*. arXiv:2403.03952.
