# Prompts de ejemplo — Build Day (Claude Fable 5.2)

Transcripción de las diapositivas fotografiadas (`prompt_build_day1-3.jpeg`).

## 1. Juego de mesa original (`prompt_build_day1.jpeg`)

> Invent a **brand-new board game**, then build it with no libraries and no internet. The game should be truly original, not a twist on chess or checkers: quick to learn, fair to both sides, and deep enough to stay interesting. Teach the rules inside the app with a short illustrated walkthrough. Let me play against a computer opponent that thinks ahead with **real game-tree search** and plays well, with a difficulty setting, a hint button for me, and a **"Why this move?"** button that shows what it was weighing.

## 2. Computador diminuto desde cero (`prompt_build_day2.jpeg`)

> Build a **tiny computer from scratch**, with no libraries. Invent your own small CPU and instruction set, write an assembler for it, then write a **little playable game in that assembly language**, like Snake or Pong. Run the game on an emulator of your CPU and **show everything working live**: the game screen, the registers, memory lighting up as it's read and written, and the line of code running now. Add an editor where I can change the program, reassemble it and run it, with pause, step and speed controls.

## 3. Simulador del sistema solar (`prompt_build_day3.jpeg`, diapositiva "Working demo 4")

> Build a **solar system simulator** with no libraries and no internet. Use **real gravity**: every planet pulls on every other with its real mass, and each planet starts where it actually is on today's date. Add a date picker, a speed control from one day to one year per second, zoom and pan, and glowing, labeled planets with orbit trails. Show a **live readout of how many days each planet takes to go around the Sun**. Earth's should come out at about 365.

## Patrón común

| Elemento | Juego | CPU | Sistema solar |
|---|---|---|---|
| Entregable concreto en 1 frase | juego de mesa nuevo | CPU + ensamblador + juego | simulador |
| Restricción dura | sin librerías / sin internet | sin librerías | sin librerías / sin internet |
| Núcleo técnico "de verdad" | búsqueda en árbol real | ISA + ensamblador + emulador | gravedad N-cuerpos con masas reales |
| Transparencia / explicabilidad | botón "Why this move?" | registros, memoria y línea actual en vivo | lectura en vivo de periodos orbitales |
| Controles para el usuario | dificultad, pista | editor, pausa, paso, velocidad | fecha, velocidad, zoom/pan |
| Criterio verificable | justo y profundo | el juego corre en tu CPU | la Tierra ≈ 365 días |
