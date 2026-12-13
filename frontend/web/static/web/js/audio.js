/* Audio sintetizado con Web Audio API (sin archivos de terceros: ver CREDITOS.md).
 * Eventos: click, match, miss, warning, tick, victory, defeat.
 * Música en bucle con un patrón distinto por nivel (más rápida en Difícil).
 * El audio solo empieza después de una interacción del usuario (política de los navegadores). */
(() => {
    "use strict";
    const raiz = document.documentElement;
    const ajustes = {
        musica: raiz.dataset.musica !== "false",
        efectos: raiz.dataset.efectos !== "false",
        volMusica: Number(raiz.dataset.volMusica || 25) / 100,
        volEfectos: Number(raiz.dataset.volEfectos || 65) / 100,
    };

    // Patrones de música por nivel: notas (Hz) y duración de cada paso (ms).
    const PATRONES = {
        menu:    { pasos: [110, 164.81, 130.81, 196, 146.83, 220, 130.81, 174.61], ms: 1900, onda: "triangle" },
        facil:   { pasos: [130.81, 196, 164.81, 220, 146.83, 246.94, 164.81, 196], ms: 1700, onda: "sine" },
        normal:  { pasos: [110, 164.81, 130.81, 196, 146.83, 220, 130.81, 174.61], ms: 1300, onda: "triangle" },
        dificil: { pasos: [98, 146.83, 116.54, 174.61, 103.83, 155.56, 123.47, 185], ms: 850, onda: "sawtooth" },
    };
    let patron = PATRONES.menu;
    let nivelActual = "menu";

    let ctx = null;
    let temporizador = null;
    let paso = 0;
    let desbloqueado = false;

    function contexto() {
        const Clase = window.AudioContext || window.webkitAudioContext;
        if (!Clase) return null;
        if (!ctx) ctx = new Clase();
        if (ctx.state === "suspended") ctx.resume();
        return ctx;
    }

    function tono(frecuencia, duracion, onda, volumen, retraso) {
        if (!ajustes.efectos || volumen <= 0 || !desbloqueado) return;
        const c = contexto();
        if (!c) return;
        const osc = c.createOscillator();
        const gan = c.createGain();
        const t0 = c.currentTime + (retraso || 0);
        osc.type = onda;
        osc.frequency.setValueAtTime(frecuencia, t0);
        gan.gain.setValueAtTime(0.0001, t0);
        gan.gain.exponentialRampToValueAtTime(Math.max(0.0002, volumen * 0.16), t0 + 0.012);
        gan.gain.exponentialRampToValueAtTime(0.0001, t0 + duracion);
        osc.connect(gan);
        gan.connect(c.destination);
        osc.start(t0);
        osc.stop(t0 + duracion + 0.03);
    }

    function pasoMusica() {
        if (!ajustes.musica || !desbloqueado) return;
        const c = contexto();
        if (!c) return;
        const osc = c.createOscillator();
        const gan = c.createGain();
        const t0 = c.currentTime;
        const dur = patron.ms / 1000;
        osc.type = patron.onda;
        osc.frequency.setValueAtTime(patron.pasos[paso % patron.pasos.length], t0);
        gan.gain.setValueAtTime(0.0001, t0);
        gan.gain.linearRampToValueAtTime(ajustes.volMusica * 0.035, t0 + dur * 0.14);
        gan.gain.linearRampToValueAtTime(0.0001, t0 + dur * 0.92);
        osc.connect(gan);
        gan.connect(c.destination);
        osc.start(t0);
        osc.stop(t0 + dur);
        paso++;
    }

    function iniciarMusica() {
        if (!ajustes.musica || temporizador || !desbloqueado) return;
        pasoMusica();
        temporizador = window.setInterval(pasoMusica, patron.ms);
    }

    function detenerMusica() {
        if (temporizador) window.clearInterval(temporizador);
        temporizador = null;
    }

    function desbloquear() {
        desbloqueado = true;
        contexto();
        iniciarMusica();
    }
    document.addEventListener("pointerdown", desbloquear, { once: true });
    document.addEventListener("keydown", desbloquear, { once: true });

    const SONIDOS = {
        click:   [[620, 0.06, "square", 0], [880, 0.05, "square", 0.04]],
        match:   [[523.25, 0.13, "sine", 0], [659.25, 0.16, "sine", 0.12], [783.99, 0.2, "sine", 0.24]],
        miss:    [[196, 0.22, "triangle", 0], [146.83, 0.26, "triangle", 0.16]],
        tick:    [[1200, 0.04, "square", 0]],
        warning: [[880, 0.12, "square", 0], [880, 0.12, "square", 0.2]],
        victory: [[523.25, 0.18, "sine", 0], [659.25, 0.18, "sine", 0.16], [783.99, 0.18, "sine", 0.32], [1046.5, 0.4, "sine", 0.5]],
        defeat:  [[220, 0.22, "triangle", 0], [174.61, 0.25, "triangle", 0.22], [130.81, 0.4, "triangle", 0.48]],
    };

    window.SevenAudio = {
        obtener: () => ({ ...ajustes }),
        /* next: { musica, efectos, volMusica, volEfectos } (volúmenes 0..1) */
        establecer(next) {
            Object.assign(ajustes, next);
            if (ajustes.musica) iniciarMusica(); else detenerMusica();
        },
        /* Cambia el patrón de música (menu | facil | normal | dificil). */
        nivel(nombre) {
            if (!PATRONES[nombre] || nombre === nivelActual) return;
            nivelActual = nombre;
            patron = PATRONES[nombre];
            paso = 0;
            if (temporizador) { detenerMusica(); iniciarMusica(); }
        },
        play(evento) {
            (SONIDOS[evento] || []).forEach(([f, d, o, r]) => tono(f, d, o, ajustes.volEfectos, r));
        },
        desbloqueado: () => desbloqueado,
    };

    window.addEventListener("pagehide", detenerMusica);
})();
