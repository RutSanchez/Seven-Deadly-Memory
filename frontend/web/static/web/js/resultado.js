/* Pantalla de resultado: sonido de victoria/derrota (si el audio ya fue desbloqueado) y botón de repetición. */
(() => {
    "use strict";
    const app = document.getElementById("resultado-app");
    if (!app) return;
    const evento = app.dataset.evento === "victoria" ? "victory" : "defeat";
    window.SevenAudio?.nivel("menu");
    if (window.SevenAudio?.desbloqueado()) window.SevenAudio.play(evento);
    document.getElementById("btn-sonido-resultado")?.addEventListener("click", (e) => {
        window.SevenAudio?.play(evento);
        e.currentTarget.textContent = "🔊 Reproducir de nuevo";
    });
})();
