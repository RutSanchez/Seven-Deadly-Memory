
"""Pruebas automatizadas del Memory Game.

Ejecutar:  DJANGO_DEBUG=1 python manage.py test
(en Docker:  docker compose exec web python manage.py test)
"""
import json
from collections import Counter
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.utils import timezone

from .logica import barajar, calcular_puntaje
from .models import Movimiento, Partida
from .niveles import NIVELES
from .servicios import ConfirmacionRequerida, cerrar_vencidas, crear_partida

User = get_user_model()


class BaseJuego(TestCase):
    def setUp(self):
        self.u1 = User.objects.create_user("ana", "ana@example.com", "Clave-segura-123")
        self.u2 = User.objects.create_user("luis", "luis@example.com", "Clave-segura-123")
        self.c1 = Client()
        self.c1.force_login(self.u1)
        self.c2 = Client()
        self.c2.force_login(self.u2)
        self.seq = 0

    # ---- ayudas
    def nueva(self, nivel="normal", saltar_vista_previa=True):
        p = crear_partida(self.u1, nivel)
        if saltar_vista_previa:
            self.mover_inicio(p, 10)
        return p

    def mover_inicio(self, p, segundos_atras):
        Partida.objects.filter(pk=p.pk).update(
            inicio_servidor=timezone.now() - timedelta(seconds=segundos_atras)
        )

    def voltear(self, p, pos, seq=None, cliente=None):
        if seq is None:
            self.seq += 1
            seq = self.seq
        r = (cliente or self.c1).post(
            f"/api/partidas/{p.id}/accion/",
            data=json.dumps({"tipo": "voltear", "pos": pos, "seq": seq}),
            content_type="application/json",
        )
        return r, r.json()

    def estado(self, p, cliente=None):
        r = (cliente or self.c1).get(f"/api/partidas/{p.id}/estado/")
        return r, r.json()

    def quitar_bloqueo(self, p):
        p.refresh_from_db()
        p.estado_juego["bloqueo_hasta"] = None
        p.save(update_fields=["estado_juego"])

    def pares(self, p):
        p.refresh_from_db()
        por_simbolo = {}
        for i, s in enumerate(p.estado_juego["orden"]):
            por_simbolo.setdefault(s, []).append(i)
        return list(por_simbolo.values())

    def distintas(self, p):
        orden = Partida.objects.get(pk=p.pk).estado_juego["orden"]
        a = 0
        b = next(i for i, s in enumerate(orden) if s != orden[a])
        return a, b

    def fallar(self, p, veces=1):
        a, b = self.distintas(p)
        ultimo = None
        for _ in range(veces):
            self.voltear(p, a)
            ultimo = self.voltear(p, b)
            self.quitar_bloqueo(p)
        return ultimo

    def jugar_todo(self, p, fallos=0):
        if fallos:
            self.fallar(p, fallos)
        ultimo = None
        for a, b in self.pares(p):
            self.voltear(p, a)
            ultimo = self.voltear(p, b)
        return ultimo


class LogicaPuraTests(TestCase):
    def test_niveles_coinciden_con_la_ficha(self):  # C05
        f, n, d = NIVELES["facil"], NIVELES["normal"], NIVELES["dificil"]
        self.assertEqual((f.parejas, f.limite_segundos, f.fallos_permitidos, f.vista_previa), (8, 150, 16, 3.0))
        self.assertEqual((n.parejas, n.limite_segundos, n.fallos_permitidos, n.vista_previa), (10, 150, 15, 1.5))
        self.assertEqual((d.parejas, d.limite_segundos, d.fallos_permitidos, d.vista_previa), (18, 210, 22, 0))
        self.assertEqual((f.tiempo_muestra, n.tiempo_muestra, d.tiempo_muestra), (1.0, 0.8, 0.6))
        self.assertEqual((f.multiplicador, n.multiplicador, d.multiplicador), (1.0, 1.5, 2.0))

    def test_baraja_cada_simbolo_exactamente_dos_veces(self):
        for nivel in NIVELES.values():
            cartas = barajar(nivel.parejas)
            self.assertEqual(len(cartas), nivel.total_cartas)
            conteo = Counter(cartas)
            self.assertEqual(len(conteo), nivel.parejas)
            self.assertTrue(all(v == 2 for v in conteo.values()))

    def test_puntaje_ejemplo_del_pdf(self):  # C08
        self.assertEqual(calcular_puntaje("normal", 58, 6), 1710)
        self.assertEqual(calcular_puntaje("facil", 100, 0), 1500)
        self.assertEqual(calcular_puntaje("dificil", 0, 22), 900)

    def test_puntaje_minimo_si_gana(self):
        self.assertEqual(calcular_puntaje("facil", 0, 100), 100)
        self.assertEqual(calcular_puntaje("dificil", 0, 100), 200)


class JugadaTests(BaseJuego):
    def test_m1_misma_carta_dos_veces_se_rechaza_sin_fallo(self):
        p = self.nueva()
        r1, _ = self.voltear(p, 0)
        r2, cuerpo = self.voltear(p, 0)
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 400)
        p.refresh_from_db()
        self.assertEqual(p.errores, 0)
        self.assertEqual(p.estado_juego["visibles"], [0])

    def test_m2_carta_ya_emparejada_responde_400(self):
        p = self.nueva()
        a, b = self.pares(p)[0]
        self.voltear(p, a)
        self.voltear(p, b)
        p.refresh_from_db()
        antes = (p.movimientos, p.errores, list(p.estado_juego["emparejadas"]))
        r, _ = self.voltear(p, a)
        self.assertEqual(r.status_code, 400)
        p.refresh_from_db()
        self.assertEqual(antes, (p.movimientos, p.errores, list(p.estado_juego["emparejadas"])))

    def test_m3_el_estado_no_revela_el_orden_completo(self):
        p = self.nueva()
        self.voltear(p, 0)
        r, datos = self.estado(p)
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("orden", datos)
        self.assertNotIn("tablero", datos)
        self.assertNotIn("vista_previa", datos)
        self.assertEqual(len(datos["visibles"]), 1)
        self.assertEqual(datos["emparejadas"], [])

    def test_m4_superar_los_fallos_pierde_y_bloquea(self):
        p = self.nueva()  # Normal: 15 fallos permitidos
        self.fallar(p, 15)
        p.refresh_from_db()
        self.assertEqual(p.estado, "EN_CURSO")
        self.fallar(p, 1)
        p.refresh_from_db()
        self.assertEqual(p.estado, "PERDIDA")
        self.assertEqual(p.puntaje, 0)
        r, cuerpo = self.voltear(p, 0)
        self.assertEqual(r.status_code, 409)

    def test_m5_ganar_calcula_el_puntaje_con_la_formula(self):
        p = self.nueva()
        self.mover_inicio(p, 92)
        self.jugar_todo(p, fallos=2)

        p.refresh_from_db()

        self.assertEqual(p.estado, "GANADA")
        self.assertEqual(p.errores, 2)

        segundos_transcurridos = (
            p.fin_servidor - p.inicio_servidor
        ).total_seconds()

        segundos_restantes = max(
            0,
            p.limite_segundos - segundos_transcurridos
        )

        puntaje_esperado = calcular_puntaje(
            "normal",
            segundos_restantes,
            2
        )

        self.assertEqual(p.puntaje, puntaje_esperado)

    def test_m6_tiempo_agotado(self):
        p = self.nueva()
        self.mover_inicio(p, 200)  # límite 150 s + 2 s de tolerancia superados
        r, datos = self.estado(p)
        self.assertEqual(datos["estado"], "TIEMPO_AGOTADO")
        self.assertEqual(datos["puntaje"], 0)
        self.assertIn("tablero", datos)  # terminada: se muestran todas las cartas
        p.refresh_from_db()
        self.assertEqual(p.duracion_segundos, 150.0)
        r, _ = self.voltear(p, 0)
        self.assertEqual(r.status_code, 409)

    def test_bloqueo_tras_un_fallo_rechaza_la_tercera_carta(self):
        p = self.nueva()
        a, b = self.distintas(p)
        self.voltear(p, a)
        _, cuerpo = self.voltear(p, b)
        self.assertEqual(cuerpo["evento"], "fallo")
        r, _ = self.voltear(p, 2 if 2 not in (a, b) else 3)
        self.assertEqual(r.status_code, 400)

    def test_posicion_o_secuencia_invalidas(self):
        p = self.nueva()
        self.assertEqual(self.voltear(p, 999)[0].status_code, 400)
        self.assertEqual(self.voltear(p, "x")[0].status_code, 400)
        self.assertEqual(self.voltear(p, 1, seq=0)[0].status_code, 400)
        self.assertEqual(self.voltear(p, 1, seq="a")[0].status_code, 400)


class TiempoTests(BaseJuego):
    def test_vista_previa_bloquea_jugadas_y_luego_desaparece(self):
        p = self.nueva("facil", saltar_vista_previa=False)
        _, datos = self.estado(p)
        self.assertEqual(len(datos["vista_previa"]["tablero"]), 16)
        self.assertEqual(self.voltear(p, 0)[0].status_code, 400)
        self.mover_inicio(p, 10)
        _, datos = self.estado(p)
        self.assertNotIn("vista_previa", datos)

    def test_dificil_no_tiene_vista_previa(self):
        p = self.nueva("dificil", saltar_vista_previa=False)
        _, datos = self.estado(p)
        self.assertNotIn("vista_previa", datos)
        self.assertEqual(self.voltear(p, 0)[0].status_code, 200)

    def test_jugada_ganadora_dentro_de_la_tolerancia_de_2_segundos(self):
        p = self.nueva()
        self.mover_inicio(p, 151)  # pasó el límite por ~1 s
        _, datos = self.estado(p)
        self.assertEqual(datos["estado"], "EN_CURSO")
        self.assertTrue(datos["gracia"])
        self.jugar_todo(p)
        p.refresh_from_db()
        self.assertEqual(p.estado, "GANADA")
        self.assertEqual(p.puntaje, 1500)  # 0 s restantes, 0 fallos

    def test_jugada_fuera_de_la_tolerancia_se_rechaza(self):
        p = self.nueva()
        self.mover_inicio(p, 153)
        r, _ = self.voltear(p, 0)
        self.assertEqual(r.status_code, 409)
        p.refresh_from_db()
        self.assertEqual(p.estado, "TIEMPO_AGOTADO")

    def test_comando_cerrar_vencidas(self):
        p = self.nueva()
        self.mover_inicio(p, 300)
        self.assertEqual(cerrar_vencidas(), 1)
        p.refresh_from_db()
        self.assertEqual(p.estado, "TIEMPO_AGOTADO")


class IdempotenciaTests(BaseJuego):
    def test_c10_misma_jugada_dos_veces_no_se_aplica_dos_veces(self):
        p = self.nueva()
        r1, c1 = self.voltear(p, 0, seq=1)
        r2, c2 = self.voltear(p, 0, seq=1)
        self.assertEqual((r1.status_code, r2.status_code), (200, 200))
        self.assertEqual(c1, c2)
        self.assertEqual(Movimiento.objects.filter(partida=p).count(), 1)
        p.refresh_from_db()
        self.assertEqual(p.estado_juego["visibles"], [0])

    def test_repetir_la_jugada_final_no_duplica_el_puntaje(self):
        p = self.nueva()
        (r_ult, cuerpo_ult) = self.jugar_todo(p)
        ultimo_seq, ultima_pos = self.seq, self.pares(p)[-1][1]
        p.refresh_from_db()
        puntaje, fin = p.puntaje, p.fin_servidor
        movimientos = Movimiento.objects.filter(partida=p).count()
        r, cuerpo = self.voltear(p, ultima_pos, seq=ultimo_seq)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(cuerpo, cuerpo_ult)
        p.refresh_from_db()
        self.assertEqual((p.puntaje, p.fin_servidor), (puntaje, fin))
        self.assertEqual(Movimiento.objects.filter(partida=p).count(), movimientos)

    def test_abandonar_es_idempotente(self):
        p = self.nueva()
        r1 = self.c1.post(f"/api/partidas/{p.id}/abandonar/")
        p.refresh_from_db()
        fin = p.fin_servidor
        r2 = self.c1.post(f"/api/partidas/{p.id}/abandonar/")
        self.assertEqual((r1.status_code, r2.status_code), (200, 200))
        p.refresh_from_db()
        self.assertEqual((p.estado, p.puntaje, p.fin_servidor), ("ABANDONADA", 0, fin))

    def test_abandonar_una_partida_ya_ganada_responde_409(self):
        p = self.nueva()
        self.jugar_todo(p)
        r = self.c1.post(f"/api/partidas/{p.id}/abandonar/")
        self.assertEqual(r.status_code, 409)


class PrivacidadYUnicidadTests(BaseJuego):
    def test_c03_partida_ajena_responde_404(self):
        p = self.nueva()
        self.assertEqual(self.c2.get(f"/api/partidas/{p.id}/estado/").status_code, 404)
        self.assertEqual(self.voltear(p, 0, cliente=self.c2)[0].status_code, 404)
        self.assertEqual(self.c2.post(f"/api/partidas/{p.id}/abandonar/").status_code, 404)

    def test_las_api_exigen_sesion(self):
        anonimo = Client()
        p = self.nueva()
        self.assertEqual(anonimo.get(f"/api/partidas/{p.id}/estado/").status_code, 401)
        self.assertEqual(anonimo.post("/partidas/nueva/", {"nivel": "facil"}).status_code, 401)

    def test_solo_una_partida_en_curso_por_usuario(self):
        primera = crear_partida(self.u1, "facil")
        with self.assertRaises(ConfirmacionRequerida):
            crear_partida(self.u1, "normal")
        segunda = crear_partida(self.u1, "normal", confirmar=True)
        primera.refresh_from_db()
        self.assertEqual(primera.estado, "ABANDONADA")
        self.assertEqual(primera.puntaje, 0)
        self.assertEqual(Partida.objects.filter(usuario=self.u1, estado="EN_CURSO").count(), 1)
        self.assertEqual(segunda.estado, "EN_CURSO")

    def test_la_base_de_datos_impide_dos_en_curso(self):
        crear_partida(self.u1, "facil")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Partida.objects.create(
                usuario=self.u1, dificultad="facil", limite_segundos=150, estado_juego={}
            )

    def test_endpoint_nueva_pide_confirmacion(self):
        r1 = self.c1.post("/partidas/nueva/", data=json.dumps({"nivel": "facil"}), content_type="application/json")
        self.assertEqual(r1.status_code, 201)
        r2 = self.c1.post("/partidas/nueva/", data=json.dumps({"nivel": "facil"}), content_type="application/json")
        self.assertEqual(r2.status_code, 409)
        self.assertTrue(r2.json()["requiere_confirmacion"])
        r3 = self.c1.post(
            "/partidas/nueva/", data=json.dumps({"nivel": "facil", "confirmar": True}), content_type="application/json"
        )
        self.assertEqual(r3.status_code, 201)

    def test_dos_usuarios_simultaneos_no_mezclan_partidas(self):  # C14
        p1 = crear_partida(self.u1, "normal")
        p2 = crear_partida(self.u2, "normal")
        self.assertNotEqual(p1.id, p2.id)
        self.assertNotEqual(p1.estado_juego["orden"], None)
        self.assertEqual(Partida.objects.filter(estado="EN_CURSO").count(), 2)

    def test_nivel_invalido_responde_400(self):
        r = self.c1.post("/partidas/nueva/", data=json.dumps({"nivel": "imposible"}), content_type="application/json")
        self.assertEqual(r.status_code, 400)


class SaludTests(TestCase):
    def test_salud_responde_200(self):
        r = self.client.get("/salud/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])
