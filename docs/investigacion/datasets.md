# Investigación de datasets

Fecha: 2026-12-18. Se buscaba una base parecida a lo que tendría Alkomprar (retail de tecnología en Colombia), con material rico para explorar, y que más adelante pudiera reemplazarse por datos de scraping.

**Decisión:** Amazon Reviews 2023, categoría Electronics, julio–diciembre de 2022, como fuente principal. MeLiSA queda como alternativa B. Ver [decisiones.md](../diseno/decisiones.md) (D1).

## Candidatos revisados

| Dataset | Idioma / país | Fechas | Licencia | Veredicto |
|---|---|---|---|---|
| [Amazon Reviews 2023](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023) (McAuley Lab) | Inglés | **Sí** (unix ms), de 1996 a septiembre de 2023 | No declarada; pide citar a Hou et al. 2024 | ✅ **Principal** |
| [MeLiSA](https://huggingface.co/datasets/lpsc-fiuba/melisa) (Mercado Libre) | Español de 7 países, Colombia incluida | **No** (recolectado entre agosto de 2020 y enero de 2021) | Acuerdo propio de Amazon; la tarjeta dice "demo version" | 🅱️ Alternativa |
| [amazon_reviews_multi_es](https://huggingface.co/datasets/SetFit/amazon_reviews_multi_es) | Español de España | No | No declarada; el original fue retirado en 2023 | ❌ Sin categorías ni fechas |
| [Olist](https://github.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist) | Portugués | Sí | CC BY-NC-SA 4.0 | ❌ Idioma |
| Datasets sintéticos de Kaggle o gomask | Inglés, sobre todo | Sí | Variables | ❌ Genéricos |

## Evaluación de Amazon Reviews 2023

Scripts en [scripts/exploracion/](../../scripts/exploracion/). Datos crudos en `data/raw/amazon2023/`, fuera de git.

### Campos
- **Reseña:** `rating`, `title`, `text`, `images`, `asin`, `parent_asin`, `user_id`, `timestamp`, `helpful_vote`, `verified_purchase`.
- **Metadata de producto:** `main_category`, `title`, `average_rating`, `rating_number`, `features`, `description`, `price`, `images`, `videos`, `store`, `categories`, `details`, `parent_asin`, `bought_together`.

### Volumen y descarga

| Categoría | Tamaño | Descargado |
|---|---|---|
| Electronics, reseñas | 22,6 GB (43,9 millones) | **~6 %** (2,66 millones; la conexión se cortó) |
| Electronics, metadata | 5,2 GB | **~11 %** (169 mil productos; se detuvo a 0,15 MB/s) |
| Appliances, reseñas y metadata | 0,9 GB y 0,3 GB | Completo |
| Cell_Phones_and_Accessories | 9,3 GB | No descargado |

El corte de la descarga es una **limitación que hay que documentar**: trabajamos con una porción del dataset, no con todo.

### Distribución temporal
- Los datos caen bruscamente desde abril de 2023 (Electronics: 14 mil en marzo de 2023; Appliances: 198 en septiembre de 2023). Por eso la ventana se fija en **julio–diciembre de 2022**.
- Electronics, julio–diciembre de 2022: **141.272 reseñas**, de las cuales **41.792 tienen metadata**.
- Con metadata, por mes: julio 6.961 · agosto 7.482 · septiembre 6.465 · octubre 7.006 · noviembre 6.394 · diciembre 7.484.

### Electronics (julio–diciembre de 2022)
- **Estrellas:** 1★ 16.0 mil · 2★ 7.2 mil · 3★ 10.4 mil · 4★ 16.8 mil · 5★ 90.9 mil (64 %).
- **Texto:** mediana de 154 caracteres, p90 de 629. El 87 % son compras verificadas y el 23 % tiene al menos un voto de "útil".
- **Menciones:**
  - devoluciones o reembolsos: 7,0 mil;
  - entregas o envíos: 5,1 mil;
  - servicio al cliente: 4,1 mil;
  - ofertas, descuentos o Black Friday: 3,6 mil;
  - "amazon": 4,3 mil.
- **Top categorías (con metadata):**

  | Categoría | Reseñas |
  |---|---|
  | Accesorios y periféricos de computador | 7,4 mil |
  | Accesorios de laptop | 3,5 mil |
  | Audífonos | 3,4 mil |
  | Accesorios de tablet | 3,3 mil |
  | Accesorios de TV | 2,1 mil |
  | Almacenamiento | 1,2 mil |
  | Parlantes portátiles | 1,2 mil |
  | Smartwatches | 0,7 mil |
  | Computadores y tablets | 0,7 mil |
  | Televisores | 0,4 mil |
  | Monitores | 0,3 mil |
  | Sin categoría | 4,5 mil |

- **Top marcas:** Amazon (2,3 mil), Blink, Fintie, YOREPEK, Samsung, Apple, JBL, Amazon Renewed, Amazon Basics, SanDisk, Anker.

### Appliances, descartada como principal
Tiene 159 mil reseñas entre julio y diciembre de 2022, pero está **dominada por repuestos**: piezas de secadoras y neveras, máquinas de café y filtros. No se parece al catálogo de Alkomprar.

### Observaciones para el análisis y la sustentación
- **Las estrellas tienen ruido.** Ejemplo: una reseña de 5★ titulada "DO NOT purchase this ice machine". Esto justifica comparar los métodos de sentimiento.
- **Las marcas propias de Amazon** (Amazon, Basics, Blink, Renewed) dan unas 3.800 reseñas sobre la "marca de la casa".
- **Las temporadas reales encajan con el enunciado:** Prime Day (julio), Prime Early Access (octubre), Black Friday y Navidad.

## Cita

> Hou, Y., Li, J., He, Z., Yan, A., Chen, X., & McAuley, J. (2024). *Bridging Language and Items for Retrieval and Recommendation*. arXiv:2403.03952.

## Cómo cambiar de fuente

Ver la sección 2 de [arquitectura.md](../diseno/arquitectura.md): todas las fuentes entregan el mismo `Registro` y la fuente se elige con `DATA_SOURCE`.
