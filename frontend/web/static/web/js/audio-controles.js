/* Controles de sonido: botón flotante (siempre visible) y panel del perfil.
 * Todos los elementos [data-audio=...] se mantienen sincronizados y los cambios
 * se guardan en el perfil del jugador (con retardo) cuando hay sesión. */
(() => {
    "use strict";
    const raiz = document.documentElement;
    const csrf = document.querySelector('meta[name="csrf-token"]')?.content || "";
    const urlGuardar = raiz.dataset.guardarUrl || "";
    const $$ = (sel) => Array.from(document.querySelectorAll(`[data-audio="${sel}"]`));

    const estado = {
        musica_activada: raiz.dataset.musica !== "false",
        efectos_activados: raiz.dataset.efectos !== "false",
        volumen_musica: Number(raiz.dataset.volMusica || 25),
        volumen_efectos: Number(raiz.dataset.volEfectos || 65),
    };

    function aplicar() {
        window.SevenAudio?.establecer({
            musica: estado.musica_activada,
            efectos: estado.efectos_activados,
            volMusica: estado.volumen_musica / 100,
            volEfectos: estado.volumen_efectos / 100,
        });
    }

    function pintar() {
        $$("chk-musica").forEach((e) => (e.checked = estado.musica_activada));
        $$("chk-efectos").forEach((e) => (e.checked = estado.efectos_activados));
        $$("vol-musica").forEach((e) => (e.value = estado.volumen_musica));
        $$("vol-efectos").forEach((e) => (e.value = estado.volumen_efectos));
        const silencio = !estado.musica_activada && !estado.efectos_activados;
        $$("icono").forEach((e) => (e.textContent = silencio ? "🔇" : "🔊"));
        $$("mute").forEach((e) => (e.textContent = silencio ? "Activar sonido" : "Silenciar todo"));
    }

    let espera = null;
    function mensaje(texto) {
        $$("estado").forEach((e) => (e.textContent = texto));
    }

    async function guardar() {
        if (!urlGuardar) return;
        mensaje("Guardando…");
        try {
            const r = await fetch(urlGuardar, {
                method: "POST",
                headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
                body: JSON.stringify(estado),
            });
            mensaje(r.ok ? "Preferencias guardadas en tu perfil." : "No se pudieron guardar las preferencias.");
        } catch (e) {
            mensaje("Sin conexión: no se guardaron las preferencias.");
        }
    }

    function cambio() {
        pintar();
        aplicar();
        window.clearTimeout(espera);
        espera = window.setTimeout(guardar, 600);
    }

    $$("chk-musica").forEach((e) => e.addEventListener("change", () => { estado.musica_activada = e.checked; cambio(); }));
    $$("chk-efectos").forEach((e) => e.addEventListener("change", () => { estado.efectos_activados = e.checked; cambio(); }));
    $$("vol-musica").forEach((e) => e.addEventListener("input", () => { estado.volumen_musica = Number(e.value); cambio(); }));
    $$("vol-efectos").forEach((e) => e.addEventListener("input", () => { estado.volumen_efectos = Number(e.value); cambio(); }));
    $$("mute").forEach((e) => e.addEventListener("click", () => {
        const silenciar = estado.musica_activada || estado.efectos_activados;
        estado.musica_activada = !silenciar;
        estado.efectos_activados = !silenciar;
        cambio();
    }));

    const boton = $$("panel-toggle")[0];
    const panel = $$("panel")[0];
    if (boton && panel) {
        boton.addEventListener("click", () => {
            const abrir = panel.hidden;
            panel.hidden = !abrir;
            boton.setAttribute("aria-expanded", String(abrir));
        });
        document.addEventListener("keydown", (ev) => {
            if (ev.key === "Escape" && !panel.hidden) { panel.hidden = true; boton.setAttribute("aria-expanded", "false"); boton.focus(); }
        });
    }

    pintar();
})();
