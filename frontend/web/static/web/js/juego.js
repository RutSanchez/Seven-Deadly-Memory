/* Tablero del Memory Game. El navegador solo dibuja y propone jugadas; el servidor decide.
 * - El reloj visible se calcula a partir de los segundos restantes que envía el servidor.
 * - Cada jugada lleva un número de secuencia; ante un corte de red se reintenta con el MISMO número.
 * - Al terminar la partida: se revelan las cartas, suena victoria/derrota y se pasa al resultado. */
(() => {
    "use strict";
    const app = document.getElementById("juego-app");
    if (!app) return;

    const $ = (id) => document.getElementById(id);
    const tablero = $("tablero"), elTiempo = $("tiempo"), elErrores = $("errores"), elParejas = $("parejas");
    const elMovs = $("movimientos"), elMensaje = $("mensaje-juego"), hudTiempo = $("hud-tiempo");
    const hudFallos = $("hud-fallos"), barra = $("barra-tiempo"), btnAbandonar = $("btn-abandonar");
    const dialogo = $("dlg-abandonar");
    const csrf = document.querySelector('meta[name="csrf-token"]').content;
    const URL = { estado: app.dataset.estadoUrl, accion: app.dataset.accionUrl, abandonar: app.dataset.abandonarUrl, resultado: app.dataset.resultadoUrl };

    window.SevenAudio?.nivel(app.dataset.nivel);

    let partida = null;
    let anclaje = 0;               // performance.now() cuando llegó el último estado
    let secuencia = Math.floor(Math.random() * 800000000) + 100000000;
    let procesando = false;
    let temporales = [];           // las dos cartas de un fallo, visibles hasta que el servidor las oculta
    let ronda = 0;                 // invalida respuestas de consultas antiguas
    let ultimoSegundo = null;
    let temporizadorVista = null;
    let terminando = false;
    let ultimosErrores = 0;
    let cartas = [];

    function decir(texto, fuerte) {
        elMensaje.textContent = texto;
        elMensaje.classList.toggle("fuerte", !!fuerte);
    }

    function restante() {
        if (!partida || !partida.en_curso) return 0;
        return Math.max(0, partida.segundos_restantes - (performance.now() - anclaje) / 1000);
    }

    function construirTablero() {
        tablero.style.setProperty("--cols", partida.columnas);
        tablero.textContent = "";
        cartas = [];
        for (let pos = 0; pos < partida.total_cartas; pos++) {
            const b = document.createElement("button");
            b.type = "button";
            b.className = "carta";
            b.dataset.pos = String(pos);
            b.setAttribute("aria-label", `Carta ${pos + 1}`);
            b.innerHTML = '<span class="carta-int"><span class="cara dorso" aria-hidden="true">✦</span><span class="cara frente"></span></span>';
            b.addEventListener("click", () => voltear(pos));
            tablero.appendChild(b);
            cartas.push({ el: b, frente: b.querySelector(".frente"), simbolo: null });
        }
    }

    function pintar() {
        const emparejadas = new Map(partida.emparejadas.map((c) => [c.pos, c.simbolo]));
        const visibles = new Map(partida.visibles.map((c) => [c.pos, c.simbolo]));
        const fallo = new Map(temporales.map((c) => [c.pos, c.simbolo]));
        const previa = partida.vista_previa ? partida.vista_previa.tablero : null;
        const final = partida.tablero || null;

        cartas.forEach((c, pos) => {
            let simbolo = emparejadas.get(pos) ?? visibles.get(pos) ?? fallo.get(pos);
            if (simbolo === undefined && previa) simbolo = previa[pos];
            if (simbolo === undefined && final) simbolo = final[pos];
            const volteada = simbolo !== undefined;
            if (volteada && c.simbolo !== simbolo) { c.frente.textContent = simbolo; c.simbolo = simbolo; }
            c.el.classList.toggle("volteada", volteada);
            const eraEmp = c.el.classList.contains("emparejada");
            c.el.classList.toggle("emparejada", emparejadas.has(pos));
            if (!eraEmp && emparejadas.has(pos)) { void c.el.offsetWidth; }
            c.el.classList.toggle("fallo", fallo.has(pos));
            c.el.classList.toggle("sin-usar", !!final && !emparejadas.has(pos));
            c.el.disabled = !partida.en_curso || procesando || terminando || emparejadas.has(pos) || visibles.has(pos)
                || fallo.has(pos) || !!partida.vista_previa || partida.bloqueo_segundos > 0;
        });
    }

    function pintarMarcadores() {
        elErrores.textContent = `${partida.errores} / ${partida.errores_max}`;
        elParejas.textContent = `${partida.parejas_encontradas} / ${partida.parejas_total}`;
        elMovs.textContent = partida.movimientos;
        hudFallos.classList.toggle("hay-fallos", partida.errores > 0);
    }

    function pintarReloj() {
        const r = restante();
        const total = Math.max(0, Math.ceil(r));
        elTiempo.textContent = `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
        barra.style.width = `${Math.min(100, (r / partida.limite_segundos) * 100)}%`;
        const alerta = partida.en_curso && r <= 10 && r > 0;
        hudTiempo.classList.toggle("alerta", alerta);
        barra.classList.toggle("alerta", alerta);
        if (alerta && total !== ultimoSegundo) window.SevenAudio?.play("tick");
        ultimoSegundo = total;
        if (partida.en_curso && r <= 0 && !terminando) sincronizar();   // el servidor decide si terminó
    }

    function mensajeDeEstado() {
        if (!partida.en_curso) return;
        if (partida.vista_previa) decir("¡Memoriza las cartas!", true);
        else if (partida.bloqueo_segundos > 0) decir("Las cartas se ocultan…");
        else if (partida.gracia) decir("Tiempo cumplido: se aceptan jugadas por latencia unos segundos.");
        else if (partida.visibles.length === 1) decir("Elige la segunda carta.");
        else decir("Voltea dos cartas.");
    }

    function aplicar(datos) {
        const nueva = !partida;
        partida = datos;
        anclaje = performance.now();
        if (nueva) construirTablero();
        if (datos.errores > ultimosErrores) hudFallos.classList.add("hay-fallos");
        ultimosErrores = datos.errores;
        pintarMarcadores();
        pintar();
        pintarReloj();
        mensajeDeEstado();

        window.clearTimeout(temporizadorVista);
        if (datos.en_curso && datos.vista_previa) {
            temporizadorVista = window.setTimeout(sincronizar, datos.vista_previa.segundos * 1000 + 80);
        }
        if (!datos.en_curso) terminar();
    }

    function terminar() {
        if (terminando) return;
        terminando = true;
        btnAbandonar.disabled = true;
        const ganada = partida.estado === "GANADA";
        const textos = { GANADA: "¡Ganaste! Calculando tu puntaje…", PERDIDA: "Superaste los fallos permitidos.",
            TIEMPO_AGOTADO: "¡Se agotó el tiempo!", ABANDONADA: "Partida abandonada." };
        decir(textos[partida.estado] || "Partida finalizada.", true);
        if (partida.estado !== "ABANDONADA") window.SevenAudio?.play(ganada ? "victory" : "defeat");
        window.setTimeout(() => { window.location.href = URL.resultado; }, partida.estado === "ABANDONADA" ? 300 : 1900);
    }

    function irALogin(datos) {
        window.location.href = (datos && datos.login) || "/cuentas/login/";
    }

    async function sincronizar() {
        if (procesando || terminando) return;
        const mia = ++ronda;
        try {
            const r = await fetch(URL.estado, { headers: { Accept: "application/json" } });
            const datos = await r.json();
            if (r.status === 401) return irALogin(datos);
            if (mia !== ronda || procesando) return;     // llegó tarde: hay una jugada más reciente
            if (!r.ok) return decir(datos.error || "No se pudo cargar la partida.");
            aplicar(datos);
        } catch (e) {
            decir("Sin conexión con el servidor. Reintentando…");
        }
    }

    async function enviarConReintentos(seq, pos) {
        for (let intento = 1; intento <= 3; intento++) {
            try {
                const r = await fetch(URL.accion, {
                    method: "POST",
                    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
                    body: JSON.stringify({ seq, tipo: "voltear", pos }),
                });
                return { r, datos: await r.json() };
            } catch (e) {
                if (intento === 3) throw e;
                decir(`Conexión interrumpida. Reintentando (${intento}/2)…`);
                await new Promise((ok) => setTimeout(ok, 500 * intento));
            }
        }
    }

    async function voltear(pos) {
        if (procesando || terminando || !partida || !partida.en_curso) return;
        procesando = true;
        ronda++;
        pintar();
        window.SevenAudio?.play("click");
        const seq = secuencia++;
        try {
            const { r, datos } = await enviarConReintentos(seq, pos);
            if (r.status === 401) return irALogin(datos);
            const cuerpo = datos.partida || null;
            procesando = false;
            if (r.ok && datos.evento === "fallo") {
                temporales = datos.cartas || [];
                window.SevenAudio?.play("miss");
                const espera = ((cuerpo && cuerpo.bloqueo_segundos) || 1) * 1000;
                window.setTimeout(() => { temporales = []; if (partida && partida.en_curso) { pintar(); sincronizar(); } }, espera);
            } else if (r.ok && datos.evento === "pareja") {
                window.SevenAudio?.play("match");
            }
            if (cuerpo) aplicar(cuerpo);
            if (!r.ok && datos.error && partida && partida.en_curso) decir(datos.error);
        } catch (e) {
            procesando = false;
            decir("No se pudo completar la jugada. Inténtalo de nuevo.");
            pintar();
        } finally {
            procesando = false;
            if (partida && partida.en_curso && !terminando) pintar();
        }
    }

    // Abandonar con confirmación (cuadro de diálogo nativo)
    btnAbandonar.addEventListener("click", () => { if (dialogo.showModal) dialogo.showModal(); else if (confirm("¿Abandonar la partida?")) abandonar(); });
    dialogo.addEventListener("close", () => { if (dialogo.returnValue === "confirmar") abandonar(); dialogo.returnValue = ""; });

    async function abandonar() {
        btnAbandonar.disabled = true;
        try {
            const r = await fetch(URL.abandonar, { method: "POST", headers: { "X-CSRFToken": csrf } });
            const datos = await r.json();
            if (r.status === 401) return irALogin(datos);
            if (datos.partida) { ronda++; aplicar(datos.partida); }
            else { decir(datos.error || "No se pudo abandonar la partida."); btnAbandonar.disabled = false; }
        } catch (e) {
            decir("Error al abandonar la partida.");
            btnAbandonar.disabled = false;
        }
    }

    document.addEventListener("visibilitychange", () => { if (!document.hidden) sincronizar(); });
    window.setInterval(() => { if (partida && !terminando) pintarReloj(); }, 250);
    window.setInterval(sincronizar, 3000);
    sincronizar();
})();
