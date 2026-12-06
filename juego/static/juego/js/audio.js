(() => {
    "use strict";
    const root = document.documentElement;
    const settings = {
        music: root.dataset.music === "true",
        effects: root.dataset.effects !== "false",
        musicVolume: Number(root.dataset.musicVolume || 25) / 100,
        effectsVolume: Number(root.dataset.effectsVolume || 65) / 100
    };
    let context = null;
    let musicTimer = null;
    let musicStep = 0;
    let unlocked = false;

    function audioContext() {
        const AudioContextClass = window.AudioContext || window.webkitAudioContext;
        if (!AudioContextClass) return null;
        if (!context) context = new AudioContextClass();
        if (context.state === "suspended") context.resume();
        return context;
    }

    function tone(frequency, duration, type = "sine", volume = settings.effectsVolume, delay = 0) {
        if (!settings.effects || volume <= 0) return;
        const ctx = audioContext();
        if (!ctx) return;
        const oscillator = ctx.createOscillator();
        const gain = ctx.createGain();
        const start = ctx.currentTime + delay;
        oscillator.type = type;
        oscillator.frequency.setValueAtTime(frequency, start);
        gain.gain.setValueAtTime(0.0001, start);
        gain.gain.exponentialRampToValueAtTime(Math.max(0.0002, volume * 0.16), start + 0.015);
        gain.gain.exponentialRampToValueAtTime(0.0001, start + duration);
        oscillator.connect(gain);
        gain.connect(ctx.destination);
        oscillator.start(start);
        oscillator.stop(start + duration + 0.03);
    }

    function startMusic() {
        if (!settings.music || musicTimer || !unlocked) return;
        const notes = [110, 164.81, 130.81, 196, 146.83, 220, 130.81, 174.61];
        const playStep = () => {
            if (!settings.music || !unlocked) return;
            const ctx = audioContext();
            if (!ctx) return;
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            const now = ctx.currentTime;
            osc.type = "triangle";
            osc.frequency.setValueAtTime(notes[musicStep % notes.length], now);
            gain.gain.setValueAtTime(0.0001, now);
            gain.gain.linearRampToValueAtTime(settings.musicVolume * 0.035, now + 0.25);
            gain.gain.linearRampToValueAtTime(0.0001, now + 1.65);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start(now);
            osc.stop(now + 1.7);
            musicStep++;
        };
        playStep();
        musicTimer = window.setInterval(playStep, 1800);
    }

    function stopMusic() {
        if (musicTimer) window.clearInterval(musicTimer);
        musicTimer = null;
    }

    function unlock() {
        unlocked = true;
        audioContext();
        startMusic();
    }

    document.addEventListener("pointerdown", unlock, { once: true });
    document.addEventListener("keydown", unlock, { once: true });

    window.SevenAudio = {
        setPreferences(next) {
            Object.assign(settings, next);
            if (typeof next.musicVolume === "number") settings.musicVolume = next.musicVolume;
            if (typeof next.effectsVolume === "number") settings.effectsVolume = next.effectsVolume;
            if (settings.music) startMusic(); else stopMusic();
        },
        play(event) {
            if (!settings.effects) return;
            const sounds = {
                match: [[523.25, 0.13, "sine", 0], [659.25, 0.16, "sine", 0.12]],
                miss: [[196, 0.22, "triangle", 0], [146.83, 0.25, "triangle", 0.16]],
                warning: [[880, 0.12, "square", 0], [880, 0.12, "square", 0.2]],
                victory: [[523.25, 0.18, "sine", 0], [659.25, 0.18, "sine", 0.16], [783.99, 0.3, "sine", 0.32]],
                defeat: [[220, 0.22, "triangle", 0], [174.61, 0.25, "triangle", 0.22], [130.81, 0.35, "triangle", 0.48]]
            };
            (sounds[event] || []).forEach(([freq, duration, type, delay]) => tone(freq, duration, type, settings.effectsVolume, delay));
        }
    };

    window.addEventListener("beforeunload", stopMusic);
})();
