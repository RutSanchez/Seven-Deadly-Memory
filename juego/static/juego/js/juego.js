
document.addEventListener("DOMContentLoaded", () => {
    const app = document.getElementById("juego-app");

    if (!app) return;

    const tablero = document.getElementById("tablero");
    const tiempo = document.getElementById("tiempo");
    const errores = document.getElementById("errores");
    const movimientos = document.getElementById("movimientos");
    const parejas = document.getElementById("parejas");
    const mensaje = document.getElementById("mensaje-juego");
    const btnAbandonar = document.getElementById("btn-abandonar");

    const estadoUrl = app.dataset.estadoUrl;
    const accionUrl = app.dataset.accionUrl;
    const abandonarUrl = app.dataset.abandonarUrl;

    const csrf = document.querySelector(
        "[name=csrfmiddlewaretoken]"
    ).value;

    let partida = null;
    let secuencia = Math.floor(Math.random() * 800000000) + 100000000;
    let procesando = false;
    let cartasTemporales = [];
    let intervalo = null;
    let avisoTiempoReproducido = false;

    async function consultarEstado() {
        try {
            const respuesta = await fetch(estadoUrl);
            const datos = await respuesta.json();

            if (!respuesta.ok) {
                mensaje.textContent = datos.error || "No se pudo cargar la partida.";
                return;
            }

            actualizarPartida(datos);
        } catch (error) {
            mensaje.textContent = "Error al conectar con el servidor.";
        }
    }

    function actualizarPartida(datos) {
        partida = datos;

        mostrarEstadisticas();
        if (partida.en_curso && partida.segundos_restantes <= 10 && partida.segundos_restantes > 0 && !avisoTiempoReproducido) {
            window.SevenAudio?.play("warning");
            avisoTiempoReproducido = true;
        }
        dibujarTablero();

        if (partida.estado !== "EN_CURSO") {
            finalizarPartida();
        } else if (partida.vista_previa) {
            mensaje.textContent = "¡Memoriza las cartas!";
        } else if (partida.bloqueo_segundos > 0) {
            mensaje.textContent = "Espera a que se oculten las cartas.";
        } else {
            mensaje.textContent = "Selecciona dos cartas.";
        }
    }

    function mostrarEstadisticas() {
        tiempo.textContent = formatoTiempo(
            partida.segundos_restantes
        );

        errores.textContent =
            `${partida.errores} / ${partida.errores_max}`;

        movimientos.textContent = partida.movimientos;

        parejas.textContent =
            `${partida.parejas_encontradas} / ${partida.parejas_total}`;
    }

    function formatoTiempo(segundos) {
        const total = Math.max(0, Math.ceil(segundos));
        const minutos = Math.floor(total / 60);
        const restantes = total % 60;

        return `${String(minutos).padStart(2, "0")}:${String(restantes).padStart(2, "0")}`;
    }

    function dibujarTablero() {
        tablero.innerHTML = "";

        tablero.style.gridTemplateColumns =
            `repeat(${partida.columnas}, 1fr)`;

        const emparejadas = new Map(
            partida.emparejadas.map(carta => [
                carta.pos,
                carta.simbolo
            ])
        );

        const visibles = new Map(
            partida.visibles.map(carta => [
                carta.pos,
                carta.simbolo
            ])
        );

        const vistaPrevia = partida.vista_previa?.tablero;

        for (let pos = 0; pos < partida.total_cartas; pos++) {
            const carta = document.createElement("button");

            carta.type = "button";
            carta.className = "carta";

            const simbolo =
                emparejadas.get(pos) ??
                visibles.get(pos) ??
                cartasTemporales.find(c => c.pos === pos)?.simbolo ??
                vistaPrevia?.[pos];

            if (simbolo !== undefined) {
                carta.textContent = simbolo;
                carta.classList.add("volteada");
            } else {
                carta.textContent = "?";
            }

            if (emparejadas.has(pos)) {
                carta.classList.add("emparejada");
            }

            carta.disabled =
                !partida.en_curso ||
                procesando ||
                emparejadas.has(pos) ||
                visibles.has(pos) ||
                cartasTemporales.some(c => c.pos === pos) ||
                Boolean(partida.vista_previa) ||
                partida.bloqueo_segundos > 0;

            carta.addEventListener("click", () => voltearCarta(pos));

            tablero.appendChild(carta);
        }
    }

    async function voltearCarta(pos) {
        if (procesando || !partida?.en_curso) return;

        procesando = true;
        dibujarTablero();

        // Se conserva el mismo número de secuencia durante los reintentos.
        const secuenciaActual = secuencia++;

        try {
            let respuesta;
            let datos;

            // Primer intento y hasta dos reintentos.
            for (let intento = 1; intento <= 3; intento++) {
                try {
                    respuesta = await fetch(accionUrl, {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json",
                            "X-CSRFToken": csrf
                        },
                        body: JSON.stringify({
                            seq: secuenciaActual,
                            tipo: "voltear",
                            pos: pos
                        })
                    });

                    datos = await respuesta.json();
                    break;

                } catch (error) {
                    if (intento === 3) {
                        throw error;
                    }

                    mensaje.textContent =
                        `Conexión interrumpida. Reintentando (${intento}/2)...`;

                    await new Promise(resolve =>
                        setTimeout(resolve, 500 * intento)
                    );
                }
            }

            if (datos.partida) {
                actualizarPartida(datos.partida);
            }

            if (respuesta.ok && datos.evento === "pareja") {
                window.SevenAudio?.play("match");
            } else if (respuesta.ok && datos.evento === "fallo") {
                window.SevenAudio?.play("miss");
            }

            if (!respuesta.ok) {
                mensaje.textContent =
                    datos.error || "No se pudo voltear la carta.";

            } else if (datos.evento === "fallo") {
                cartasTemporales = datos.cartas || [];
                dibujarTablero();

                const espera =
                    (datos.partida?.bloqueo_segundos || 1) * 1000;

                setTimeout(() => {
                    cartasTemporales = [];
                    consultarEstado();
                }, espera);
            }

        } catch (error) {
            mensaje.textContent =
                "No se pudo completar la jugada. Intenta nuevamente.";

        } finally {
            procesando = false;

            if (partida?.en_curso) {
                dibujarTablero();
            }
        }
    }

    function finalizarPartida() {
        if (intervalo) {
            clearInterval(intervalo);
        }

        btnAbandonar.disabled = true;

        mensaje.textContent =
            "Partida finalizada. Cargando resultados...";

        window.location.href =
            `/partidas/${partida.id}/resultado/`;
    }

    btnAbandonar.addEventListener("click", async () => {
        if (!confirm("¿Estás segura de que deseas abandonar la partida?")) {
            return;
        }

        btnAbandonar.disabled = true;

        try {
            const respuesta = await fetch(abandonarUrl, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrf
                }
            });

            const datos = await respuesta.json();

            if (datos.partida) {
                actualizarPartida(datos.partida);
            } else {
                mensaje.textContent =
                    datos.error || "No se pudo abandonar la partida.";
                btnAbandonar.disabled = false;
            }

        } catch (error) {
            mensaje.textContent = "Error al abandonar la partida.";
            btnAbandonar.disabled = false;
        }
    });

    async function actualizarReloj() {
        if (!partida?.en_curso) return;

        await consultarEstado();
    }

    consultarEstado();

    intervalo = setInterval(actualizarReloj, 1000);
});
