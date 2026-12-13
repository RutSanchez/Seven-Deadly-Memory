/* Utilidades de interfaz sin estilos en línea (compatibles con la CSP). */
(() => {
    "use strict";

    // Menú móvil
    const boton = document.querySelector("[data-menu]");
    const nav = document.getElementById("nav-principal");
    if (boton && nav) {
        boton.addEventListener("click", () => {
            const abierto = nav.classList.toggle("abierta");
            boton.setAttribute("aria-expanded", String(abierto));
        });
    }

    // [data-cols="N"] -> variable CSS --cols
    document.querySelectorAll("[data-cols]").forEach((el) => el.style.setProperty("--cols", el.dataset.cols));

    // Los mensajes informativos desaparecen solos
    document.querySelectorAll(".mensaje-success").forEach((el) => window.setTimeout(() => el.remove(), 6000));
})();
