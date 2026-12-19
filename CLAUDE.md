# CLAUDE.md — Reglas de trabajo del proyecto

Proyecto: prueba técnica de Analista de IA. Se construye una solución de percepción de clientes y un chatbot para **AI Comprar SAS** (empresa ficticia).

## Documentos que mandan
- Especificación: [docs/diseno/arquitectura.md](docs/diseno/arquitectura.md)
- Decisiones ya tomadas (no se reabren): [docs/diseno/decisiones.md](docs/diseno/decisiones.md)
- Enunciado original: [docs/contexto/prueba_tecnica/enunciado.md](docs/contexto/prueba_tecnica/enunciado.md)
- Alineación con el enunciado y brechas: [docs/diseno/alineacion_enunciado.md](docs/diseno/alineacion_enunciado.md)
- Definición de terminado: `features.json` y [docs/diseno/criterios_aceptacion.md](docs/diseno/criterios_aceptacion.md)

## Cómo trabajar
- **Avanza una funcionalidad a la vez**, en el orden de `features.json`. Primero construye un esqueleto de punta a punta con pocos datos y luego amplía.
- **Una funcionalidad solo pasa a `"passes": true` después de probarla de punta a punta**, como lo haría un usuario, no solo con tests unitarios. Anota en `progreso.md` el comando que la verifica y un extracto de su salida.
- **No edites ni borres tests ni criterios para que pasen.** Si un criterio parece incorrecto, anótalo en `progreso.md` y sigue con el resto.
- **Al terminar cada funcionalidad:** haz un commit con un mensaje descriptivo y añade una entrada breve en `progreso.md` (qué se hizo, cómo se verificó, qué sigue).
- **Al empezar o retomar:** lee `progreso.md`, `git log --oneline -20` y `features.json`. Corre la verificación de lo ya hecho antes de seguir.
- **Da avances breves en el chat** al empezar y periódicamente: qué estás haciendo y qué sigue.
- **No te detengas a pedir confirmación** entre funcionalidades. Las decisiones de diseño ya están tomadas. Si algo no está definido, elige la opción más simple coherente con `arquitectura.md`, anótala en `progreso.md` y continúa.
- **Reparto:** Fable construye el núcleo (F01–F08, F10–F13 y F19) y termina ahí. Opus construye el resto (F09, F14–F18, F20–F25). Cada uno solo marca en `true` las suyas. El proyecto termina cuando todas las entradas de `features.json` están en `"passes": true`.

## Reglas técnicas
- Python 3.12, con un venv creado por `uv` en `.venv/`. Las dependencias se fijan en `pyproject.toml` o `requirements.txt`.
- Todo se configura por variables de entorno (`.env.example` en el repo; `.env` nunca se sube). Las variables están en la sección 6 de `arquitectura.md`.
- Hay que manejar los errores de forma explícita: Ollama caído, base de datos no disponible, JSON inválido del LLM o datos vacíos. Siempre con un mensaje claro y sin trazas crudas en la interfaz.
- Código modular y simple: la única abstracción obligatoria son los proveedores de LLM y de embeddings, y las fuentes. Nada de abstracciones para usos únicos.
- **El enriquecimiento con LLM en CPU es lento:** Fable enriquece una muestra de 20 reseñas por mes (120) más las noticias; Opus enriquece después 100 por mes (600) en segundo plano y deja `scripts/completar_enriquecimiento.py`, reanudable e idempotente, para la base completa de noche. **Nadie enriquece la base completa dentro de una sesión de construcción.**
- Los datos crudos están en `data/raw/amazon2023/` (ya descargados, fuera de git). No los vuelvas a descargar si existen.
- Las respuestas del chatbot van **siempre en español** y citan fecha, fuente y extracto.
- Borra los archivos temporales que crees para depurar.

## Lo que no se hace
- No hagas push forzado, `git reset --hard` ni borres el historial.
- No leas ni subas `.env` ni credenciales.
- No hagas scraping de redes sociales con login ni evadas bloqueos.
- No modifiques `docs/contexto/` ni `docs/diseno/decisiones.md`.
