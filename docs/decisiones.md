# Registro de decisiones

Cada decisión indica su estado: **Propuesta** (falta acordarla), **Decidida** o **Descartada**.

## Entorno (paso 2) — revisado el 2026-12-18

| Elemento | Estado | Implicación |
|---|---|---|
| Equipo | ASUS Vivobook S16, AMD Ryzen 9 270 (8 núcleos / 16 hilos), **47 GB de RAM** | Da para modelos de 7B–14B cuantizados en CPU |
| GPU | AMD Radeon 780M integrada, sin NVIDIA ni CUDA | Inferencia en CPU, o con Vulkan si Ollama lo soporta en esta iGPU. Habrá que medir la velocidad |
| Disco | C: 43 GB libres · D: 574 GB libres | Conviene mover los modelos de Ollama a D: con `OLLAMA_MODELS` |
| Python | 3.14.6 | Puede haber librerías de ML sin wheels para 3.14. **Propuesta:** fijar Python 3.12 en Docker y en un venv |
| Ollama | **No está instalado** | Hay que instalarlo antes del paso 7 |
| Docker | CLI 29.6.1 instalado, pero **el daemon no estaba corriendo** | Hay que abrir Docker Desktop. Ollama dentro de Docker en Windows sin GPU NVIDIA corre solo en CPU |
| Podman | No instalado | No hace falta |

## Fuentes de datos (paso 3) — Propuesta, pendiente de discutir

**Ventana de tiempo.** Propuesta: **julio a diciembre de 2026**.
- Temporada 1 (meses 1–3): julio a septiembre, con Amor y Amistad en septiembre.
- Temporada 2 (meses 4–6): octubre a diciembre, con Black Friday del 19 de noviembre al 4 de diciembre y la temporada navideña.

Encaja con lo que el enunciado pide para la temporada 2 (ofertas y descuentos). La alternativa son los 6 meses corridos hasta hoy, del 18 de junio al 18 de diciembre.

**Empresa.** El enunciado dice "XXXXX SAS" y el repo se llama Alkomprar. Propuesta: el nombre de la empresa y sus alias van en un archivo de configuración, sin estar fijos en el código.

| Fuente | Cómo se accede | Legal y viable | Qué aporta | Valoración |
|---|---|---|---|---|
| Noticias y blogs (El Colombiano, Enter.co, La República…) | RSS de Google News o de los medios, más descarga del artículo | Sí, si se respeta robots.txt y se guardan extracto y enlace | Campañas, promociones, Black Friday. Es el lado de la empresa | **Alta** |
| YouTube: comentarios en videos de la marca, reseñas y unboxings | YouTube Data API v3, con clave gratuita | Sí, dentro de sus políticas de desarrollador | Opiniones reales con fecha | **Alta** |
| Reddit (r/Colombia, r/medellin, etc.) | API oficial, que desde 2026 requiere aprobación | Incierto, por la aprobación y las restricciones de uso con IA | Quejas francas | Media/baja |
| Reseñas de Google Maps | Places API (solo unas 5 reseñas por sede, con limitaciones para guardarlas) | Limitado | Experiencia en tienda | Baja |
| Reseñas de productos en alkomprar.com | Hay que revisar robots.txt y los términos del sitio | Por verificar | Productos y categorías mejor valorados | Por verificar |
| X, Facebook, Instagram | La API de X es de pago; Meta solo da acceso a páginas propias; el scraping viola sus términos | **No** | — | **Descartada.** Se documenta como limitación, que el enunciado pide |

**Riesgo de volumen.** Puede que las fuentes legales no den suficientes registros por mes, sobre todo para "quejas del mes 5". Opciones:
- (a) aceptarlo y documentarlo;
- (b) completar con un conjunto **sintético etiquetado como tal**, para la demo;
- (c) ampliar las fuentes.

Hay que decidirlo en el chat.
