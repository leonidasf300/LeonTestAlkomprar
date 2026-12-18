# Paso 1 — Investigación: prompts de alto nivel y Claude Fable 5.2

Fecha: 2026-12-18.

## Lo que se encontró sobre Fable 5.2

- Lanzado el **9 de noviembre de 2026**. El ID de la API es `claude-fable-5-2`. Según la prensa cuesta $8 por millón de tokens de entrada y $40 por millón de salida, y es hasta un 30 % más rápido que Fable 5.1 ([SD Times](https://sdtimes.com/ai/anthropic-introduces-claude-fable-5-2-mythos-5-2/), [9to5Mac](https://9to5mac.com/2026/11/09/anthropic-upgrades-claude-with-new-fable-5-2-model-details-here/), [TestingCatalog](https://www.testingcatalog.com/anthropic-launches-claude-fable-5-2-and-mythos-5-2/)).
- SD Times dice que Anthropic sigue recomendando **Opus 5.5 para la mayoría de las tareas de código**. Eso encaja con el plan: Fable 5.2 para construir y Opus para iterar. No lo verifiqué en la página de Anthropic.
- Página oficial del lanzamiento, citada por la prensa: https://www.anthropic.com/claude-fable-and-mythos-5-2. No la abrí.
- **No encontré publicados los prompts exactos del Build Day** (juego de mesa, CPU, sistema solar). Lo que circula son recopilaciones de terceros, de calidad variable ([charliehills.ai](https://charliehills.ai/guides/5-craziest-fable-5-2-builds), [murphmaxxing](https://www.murphmaxxing.com/vault/fable-5-2-7-projects), [Medium](https://medium.com/@lemon_prince/how-to-build-anything-with-fable-5-2-full-course-67239e1204d6), [Substack](https://ericmelillo.substack.com/p/plan-with-the-big-model-build-with)).

## Guía oficial de Anthropic que aplica a nuestro prompt

Fuentes: [Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices), [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) y [Claude Code best practices](https://code.claude.com/docs/en/best-practices).

1. **Un criterio que pase o falle.** "Give Claude something it can run that comes back pass or fail": un test, un exit code o una captura. Hay que pedir evidencia (el comando y su salida), no solo "todo pasa". Es nuestro "Earth ≈ 365".
2. **Responder cuatro preguntas en el prompt:** ¿sabe cómo se ve "terminado"? ¿Puede comprobar su propio trabajo? ¿Qué puede tocar? ¿Qué lo detiene?
3. **Decir lo que no puede ver,** es decir, lo que no está en el repo: el hardware, las fuentes elegidas, la fecha de corte, el idioma de las respuestas.
4. **Pedir explícitamente la ambición.** Claude tiende a construir "the smallest thing that satisfies". Si queremos manejo de errores, estados vacíos, etc., hay que pedirlo.
5. **Dar el porqué de cada regla.** Claude generaliza mejor cuando entiende la razón.
6. **Avanzar por partes, no de un solo golpe.** Usar una lista de funcionalidades en **JSON** con `"passes": false`, que el agente solo puede cambiar a `true` tras probar de punta a punta. Mantener un archivo de progreso y hacer commits descriptivos. Antes de seguir, comprobar de punta a punta lo que ya existe.
7. **Probar como lo haría un usuario.** El fallo típico es declarar terminado algo que solo pasó pruebas unitarias o curl.
8. **Evitar la sobreingeniería:** "The right amount of complexity is the minimum needed". Nada de abstracciones para usos únicos. Hay que borrar los archivos temporales.
9. **Patrón de spec primero.** Una sesión entrevista y escribe `SPEC.md`, y otra sesión nueva construye a partir de la spec. Es exactamente nuestro flujo: pasos 4–6 y luego el paso 7.
10. **Particularidades de Fable 5.2:**
    - Da pocas actualizaciones de progreso en ejecuciones largas, así que hay que pedirle una línea inicial y avances periódicos.
    - La profundidad se controla con el **nivel de effort**, no con frases como "piensa mucho".
    - En Claude Code se cambia con `/model fable`.

## Cómo se traduce el patrón del Build Day a esta prueba

| Elemento del Build Day | En nuestra prueba |
|---|---|
| Entregable en 1 frase | Pipeline de percepción + chatbot RAG local con respuestas citadas |
| Restricción dura ("no libraries") | **No aplica.** Se reemplaza por: todo corre local (Ollama), solo fuentes que respeten sus términos de uso, y funciona con `docker compose up` |
| Núcleo técnico "de verdad" | Sentimiento y temas por registro, y búsqueda filtrada por fecha y temporada |
| Explicabilidad ("Why this move?") | Cada respuesta muestra los registros citados: fecha, fuente, enlace y sentimiento |
| Controles para el usuario | Filtros de mes, temporada y fuente, y quizá un panel con gráficas |
| Criterio verificable ("Earth ≈ 365") | Las 6 preguntas del enunciado respondidas con citas que existen en la base, además de un script de evaluación que lo compruebe |
