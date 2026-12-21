"""Optional voice mode for the Streamlit UI: dictate questions and listen to answers.

Uses the browser's Web Speech API through `st.components.v2` (no build step, no paid provider):
- dictation: `SpeechRecognition` in Spanish (Chrome and Edge; the browser sends the audio to its own
  speech service, so dictation needs internet and is not local, unlike the rest of the app);
- reading aloud: `speechSynthesis` with a Spanish voice, preferring on-device voices (Windows ships
  Microsoft Sabina/Helena/Laura), so listening stays local.

Text reaches the components only through `data` and is used as speech or `textContent`, never as HTML.
"""

from __future__ import annotations

import hashlib
import re

import streamlit as st

IDIOMA = "es-CO"

_CSS = """
.voz { display: flex; align-items: center; gap: .6rem; font-family: var(--st-font, sans-serif); }
.voz button {
  border: 1px solid var(--st-border-color, #ccc); background: var(--st-secondary-background-color, #f0f2f6);
  color: var(--st-text-color, inherit); border-radius: .5rem; padding: .3rem .8rem; cursor: pointer; font-size: .9rem;
}
.voz button:hover { border-color: var(--st-primary-color, #ff4b4b); }
.voz button.activo { border-color: var(--st-primary-color, #ff4b4b); color: var(--st-primary-color, #ff4b4b); }
.voz .estado { font-size: .85rem; opacity: .75; }
"""

_JS_MICROFONO = """
export default function (component) {
  const { data, setTriggerValue, parentElement } = component;
  const Reconocimiento = window.SpeechRecognition || window.webkitSpeechRecognition;
  const caja = document.createElement('div'); caja.className = 'voz';
  const boton = document.createElement('button'); boton.type = 'button';
  const estado = document.createElement('span'); estado.className = 'estado';
  caja.append(boton, estado); parentElement.appendChild(caja);

  if (!Reconocimiento) {
    boton.textContent = '🎤 Dictar'; boton.disabled = true;
    estado.textContent = 'El dictado por voz requiere Chrome o Edge.';
    return;
  }
  let rec = null;
  const reposo = () => { boton.textContent = '🎤 Dictar pregunta'; boton.classList.remove('activo'); };
  reposo();

  boton.onclick = () => {
    if (rec) { rec.stop(); return; }
    window.speechSynthesis && window.speechSynthesis.cancel();   // do not listen to our own voice
    rec = new Reconocimiento();
    rec.lang = data.idioma; rec.interimResults = true; rec.continuous = false; rec.maxAlternatives = 1;
    let final = '';
    rec.onstart = () => { boton.textContent = '⏹ Detener'; boton.classList.add('activo'); estado.textContent = 'Escuchando… hable ahora.'; };
    rec.onresult = (e) => {
      let parcial = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) final += t; else parcial += t;
      }
      estado.textContent = (final + ' ' + parcial).trim() || 'Escuchando…';
    };
    rec.onerror = (e) => {
      const mensajes = {
        'not-allowed': 'Permita el uso del micrófono en el navegador.',
        'service-not-allowed': 'Permita el uso del micrófono en el navegador.',
        'no-speech': 'No se escuchó nada. Intente de nuevo.',
        'audio-capture': 'No se encontró un micrófono.',
        'network': 'El dictado necesita conexión a internet.',
      };
      estado.textContent = mensajes[e.error] || ('Error de dictado: ' + e.error);
      final = '';
    };
    rec.onend = () => {
      rec = null; reposo();
      const texto = final.trim();
      if (texto) { estado.textContent = '“' + texto + '”'; setTriggerValue('texto', texto); }
    };
    rec.start();
  };
  return () => { if (rec) rec.abort(); };
}
"""

_JS_LECTOR = """
const REANUDAR_MS = 5000;   // Chrome pauses long utterances silently; resume() works around it
const ARRANQUE_MS = 1500;   // an online voice that does not start by then is replaced by a local one

function voces() {
  const es = window.speechSynthesis.getVoices().filter((v) => (v.lang || '').toLowerCase().startsWith('es'));
  const preferidas = [/Sabina/i, /Helena/i, /Laura/i, /Dalia/i, /Elvira/i, /Paulina/i, /Monica/i];
  const locales = es.filter((v) => v.localService);
  const principal = preferidas.map((p) => locales.find((v) => p.test(v.name))).find(Boolean)
    || locales[0] || es.find((v) => /Google/i.test(v.name)) || es[0] || null;
  return { principal, respaldo: locales[0] || null };
}

function decir(texto, voz, espera) {
  return new Promise((resolver) => {
    const u = new SpeechSynthesisUtterance(texto);
    u.lang = (voz && voz.lang) || 'es-ES'; if (voz) u.voice = voz; u.rate = 1.0;
    let empezo = false, fin = false, intervalo = null, reloj = null;
    const terminar = (r) => { if (fin) return; fin = true; clearInterval(intervalo); clearTimeout(reloj); resolver(r); };
    u.onstart = () => { empezo = true; clearTimeout(reloj);
      intervalo = setInterval(() => { if (window.speechSynthesis.paused) window.speechSynthesis.resume(); }, REANUDAR_MS); };
    u.onend = () => terminar('ok');
    u.onerror = () => terminar(empezo ? 'ok' : 'falla');
    window.speechSynthesis.speak(u);
    if (espera) reloj = setTimeout(() => { if (!empezo) { window.speechSynthesis.cancel(); terminar('falla'); } }, espera);
  });
}

export default function (component) {
  const { data, parentElement } = component;
  const caja = document.createElement('div'); caja.className = 'voz';
  const boton = document.createElement('button'); boton.type = 'button';
  caja.append(boton); parentElement.appendChild(caja);
  if (!('speechSynthesis' in window)) { boton.textContent = '🔊 No disponible'; boton.disabled = true; return; }

  window.__vozLeidas = window.__vozLeidas || new Set();   // answers already read aloud on this page
  let activo = false;
  const reposo = () => { activo = false; boton.textContent = '🔊 Escuchar respuesta'; boton.classList.remove('activo'); };

  async function leer() {
    window.speechSynthesis.cancel();
    activo = true; boton.textContent = '⏹ Detener lectura'; boton.classList.add('activo');
    for (const frase of data.frases) {
      if (!activo) break;
      const { principal, respaldo } = voces();
      const enLinea = principal && !principal.localService;
      const r = await decir(frase, principal, enLinea ? ARRANQUE_MS : null);
      if (r === 'falla' && enLinea && respaldo) await decir(frase, respaldo, null);
    }
    reposo();
  }
  boton.onclick = () => { if (activo) { activo = false; window.speechSynthesis.cancel(); reposo(); } else { leer(); } };
  reposo();

  if (data.auto && !window.__vozLeidas.has(data.id)) {
    window.__vozLeidas.add(data.id);
    // voices load asynchronously the first time; wait for them before speaking
    if (window.speechSynthesis.getVoices().length) leer();
    else window.speechSynthesis.addEventListener('voiceschanged', () => leer(), { once: true });
  }
}
"""

_microfono = st.components.v2.component("aicomprar_microfono", css=_CSS, js=_JS_MICROFONO)
_lector = st.components.v2.component("aicomprar_lector", css=_CSS, js=_JS_LECTOR)


def texto_para_voz(texto: str) -> list[str]:
    """Plain sentences to read aloud: drops Markdown marks, citation markers and links."""
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", texto)          # [label](url) -> label
    t = re.sub(r"\[\d+(?:\s*[,–-]\s*\d+)*\]", "", t)             # [1], [2, 3], [1-2]
    t = re.sub(r"[*_`#>]+", "", t)
    t = re.sub(r"^\s*[-•]\s+", "", t, flags=re.MULTILINE)
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\s+([.,;:!?…])", r"\1", t)                      # "positivo ." left by a removed [1]
    frases = re.split(r"(?<=[.!?…])\s+", t)
    return [f.strip() for f in frases if f.strip()]


def microfono(key: str = "microfono") -> str | None:
    """Dictation button. Returns the dictated text on the run right after the user stops speaking."""
    resultado = _microfono(data={"idioma": IDIOMA}, key=key, on_texto_change=lambda: None)
    return getattr(resultado, "texto", None) or None


def lector(texto: str, key: str, auto: bool = False) -> None:
    """Button that reads `texto` aloud; with `auto`, it also starts reading once when first shown."""
    frases = texto_para_voz(texto)
    if not frases:
        return
    ident = hashlib.sha1(texto.encode("utf-8")).hexdigest()[:12]
    _lector(data={"frases": frases, "auto": auto, "id": ident}, key=key)
