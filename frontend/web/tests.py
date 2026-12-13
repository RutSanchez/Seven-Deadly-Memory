"""Pruebas del frontend con la API simulada (no necesita backend ni base de datos).

Ejecutar:   DJANGO_DEBUG=1 python manage.py test
En Docker:  docker compose exec frontend python manage.py test
"""
import json
from unittest import mock

import requests
from django.test import SimpleTestCase, override_settings

from web import api

PK = "11111111-1111-1111-1111-111111111111"


class Resp:
    def __init__(self, status=200, datos=None):
        self.status_code = status
        self._datos = datos if datos is not None else {}

    def json(self):
        return self._datos


def login_ok(servicio=False):
    return Resp(200, {"ok": True, "access": "ACC1", "refresh": "REF1",
                      "usuario": {"username": "ana", "email": "a@a.com", "servicio": servicio},
                      "preferencias_audio": {"musica_activada": True, "efectos_activados": True,
                                             "volumen_musica": 30, "volumen_efectos": 70}})


class Base(SimpleTestCase):
    def setUp(self):
        api._servicio.update({"access": None, "exp": 0.0})
        patcher = mock.patch.object(api._http, "request")
        self.req = patcher.start()
        self.addCleanup(patcher.stop)

    def entrar(self):
        self.req.return_value = login_ok()
        self.client.post("/cuentas/login/", {"username": "ana", "password": "x"})
        self.req.reset_mock()
        self.req.side_effect = None

    def llamadas(self):
        return [(c.args[0], c.args[1].replace(api.settings.API_BASE_URL, "")) for c in self.req.call_args_list]


class SesionTests(Base):
    def test_paginas_del_juego_exigen_sesion(self):
        for ruta in ("/jugar/", "/perfil/", "/historial/", f"/partidas/{PK}/"):
            r = self.client.get(ruta)
            self.assertEqual(r.status_code, 302)
            self.assertIn("/cuentas/login/", r["Location"])
        self.req.assert_not_called()

    def test_login_guarda_jwt_en_la_sesion_del_servidor_y_no_en_el_html(self):
        self.req.return_value = login_ok()
        r = self.client.post("/cuentas/login/", {"username": "ana", "password": "x"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.session["tokens"], {"access": "ACC1", "refresh": "REF1"})
        self.assertEqual(self.client.session["audio"]["volumen_musica"], 30)
        pagina = self.client.get("/").content.decode()
        self.assertNotIn("ACC1", pagina)
        self.assertNotIn("REF1", pagina)

    def test_login_incorrecto_no_crea_sesion(self):
        self.req.return_value = Resp(401, {"ok": False, "error": "mal"})
        r = self.client.post("/cuentas/login/", {"username": "ana", "password": "x"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Usuario o contraseña incorrectos.")
        self.assertNotIn("tokens", self.client.session)

    def test_la_cuenta_de_servicio_no_puede_iniciar_sesion_como_jugador(self):
        self.req.return_value = login_ok(servicio=True)
        r = self.client.post("/cuentas/login/", {"username": "svc", "password": "x"})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("tokens", self.client.session)

    def test_siguiente_externo_se_ignora(self):
        self.req.return_value = login_ok()
        r = self.client.post("/cuentas/login/", {"username": "a", "password": "b", "siguiente": "https://malo.example/"})
        self.assertEqual(r["Location"], "/jugar/")

    def test_logout_invalida_refresh_y_limpia_la_sesion(self):
        self.entrar()
        self.req.return_value = Resp(200, {"ok": True})
        r = self.client.post("/cuentas/logout/")
        self.assertEqual(r.status_code, 302)
        self.assertIn(("POST", "/auth/logout/"), self.llamadas())
        self.assertNotIn("tokens", self.client.session)
        self.assertEqual(self.client.post("/cuentas/logout/").status_code, 302)

    def test_logout_solo_por_post(self):
        self.assertEqual(self.client.get("/cuentas/logout/").status_code, 405)

    def test_registro_muestra_errores_de_la_api(self):
        self.req.return_value = Resp(400, {"ok": False, "campos": {"password": ["Contraseña demasiado común."]}})
        r = self.client.post("/cuentas/registro/", {"username": "ana", "email": "a@a.com", "password": "1", "password2": "1"})
        self.assertContains(r, "Contraseña demasiado común.")
        self.assertNotIn("tokens", self.client.session)


class ApiClienteTests(Base):
    def test_envia_el_jwt_de_la_sesion_en_cada_llamada(self):
        self.entrar()
        self.req.return_value = Resp(200, {"ok": True, "niveles": [], "partida": None})
        self.client.get("/jugar/")
        for c in self.req.call_args_list:
            self.assertEqual(c.kwargs["headers"]["Authorization"], "Bearer ACC1")
            self.assertTrue(c.args[1].startswith("http://nginx/api/"))  # dirección interna de Nginx

    def test_usa_api_base_url_del_entorno(self):
        self.entrar()
        self.req.return_value = Resp(200, {"ok": True, "niveles": [], "partida": None})
        with override_settings(API_BASE_URL="http://otro-host/api"):
            self.client.get("/jugar/")
        self.assertTrue(self.req.call_args.args[1].startswith("http://otro-host/api/"))

    def test_renueva_el_access_token_y_reintenta_una_vez(self):
        self.entrar()
        self.req.side_effect = [Resp(401, {"detail": "x"}), Resp(200, {"access": "ACC2"}), Resp(200, {"ok": True, "pagina": 1, "paginas": 1, "total": 0, "partidas": []})]
        r = self.client.get("/historial/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.llamadas(), [("GET", "/historial/"), ("POST", "/auth/refresh/"), ("GET", "/historial/")])
        self.assertEqual(self.client.session["tokens"]["access"], "ACC2")
        self.assertEqual(self.client.session["tokens"]["refresh"], "REF1")

    def test_si_el_refresh_falla_cierra_la_sesion(self):
        self.entrar()
        self.req.side_effect = [Resp(401), Resp(401)]
        r = self.client.get("/historial/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/cuentas/login/", r["Location"])
        self.assertNotIn("tokens", self.client.session)

    def test_api_caida_muestra_503_y_conserva_la_sesion(self):
        self.entrar()
        self.req.side_effect = requests.ConnectionError("sin red")
        r = self.client.get("/perfil/")
        self.assertEqual(r.status_code, 503)
        self.assertIn("tokens", self.client.session)

    def test_usuario_de_servicio_se_autentica_una_vez_y_reutiliza_el_token(self):
        self.req.side_effect = [
            Resp(200, {"access": "SVC.eyJleHAiOjk5OTk5OTk5OTl9.x"}),
            Resp(200, {"ok": True, "niveles": [{"codigo": "facil", "nombre": "Fácil", "jugadores": []}]}),
            Resp(200, {"ok": True, "niveles": [{"codigo": "facil", "nombre": "Fácil", "jugadores": []}]}),
        ]
        with override_settings(API_SERVICE_USER="svc", API_SERVICE_PASSWORD="pw"):
            self.assertEqual(self.client.get("/clasificacion/").status_code, 200)
            self.assertEqual(self.client.get("/clasificacion/").status_code, 200)
        self.assertEqual([c for c in self.llamadas() if c[1] == "/auth/login/"], [("POST", "/auth/login/")])

    def test_clasificacion_sin_usuario_de_servicio_degrada_con_503(self):
        with override_settings(API_SERVICE_USER="", API_SERVICE_PASSWORD=""):
            self.assertEqual(self.client.get("/clasificacion/").status_code, 503)


class ProxyJuegoTests(Base):
    def test_proxys_json_sin_sesion_responden_401_en_json(self):
        r = self.client.get(f"/api/partidas/{PK}/estado/")
        self.assertEqual(r.status_code, 401)
        self.assertFalse(r.json()["ok"])

    def test_accion_exige_csrf(self):
        self.entrar()
        c = self.client_class(enforce_csrf_checks=True)
        c.session.update({"tokens": {"access": "A", "refresh": "R"}})
        c.session.save()
        c.cookies["sessionid"] = c.session.session_key
        r = c.post(f"/api/partidas/{PK}/accion/", json.dumps({"seq": 1, "tipo": "voltear", "pos": 0}), content_type="application/json")
        self.assertEqual(r.status_code, 403)

    def test_accion_reenvia_solo_campos_permitidos_y_el_status_del_backend(self):
        self.entrar()
        self.req.return_value = Resp(409, {"ok": False, "error": "La partida ya terminó."})
        r = self.client.post(f"/api/partidas/{PK}/accion/",
                             json.dumps({"seq": 5, "tipo": "voltear", "pos": 3, "puntaje": 99999}), content_type="application/json")
        self.assertEqual(r.status_code, 409)
        enviado = self.req.call_args.kwargs["json"]
        self.assertEqual(enviado, {"seq": 5, "tipo": "voltear", "pos": 3})   # nunca se reenvía un puntaje

    def test_partida_ajena_responde_404_en_la_pagina(self):
        self.entrar()
        self.req.return_value = Resp(404, {"ok": False, "error": "Partida no encontrada."})
        self.assertEqual(self.client.get(f"/partidas/{PK}/").status_code, 404)

    def test_partida_terminada_redirige_al_resultado(self):
        self.entrar()
        self.req.return_value = Resp(200, {"estado": "GANADA"})
        r = self.client.get(f"/partidas/{PK}/")
        self.assertEqual(r["Location"], f"/partidas/{PK}/resultado/")

    def test_pagina_de_partida_en_curso_se_dibuja(self):
        self.entrar()
        self.req.return_value = Resp(200, {"estado": "EN_CURSO", "dificultad": "normal", "dificultad_nombre": "Normal", "filas": 4,
                                           "columnas": 5, "total_cartas": 20, "errores_max": 15, "parejas_total": 10})
        r = self.client.get(f"/partidas/{PK}/")
        self.assertContains(r, 'data-total="20"')
        self.assertContains(r, "juego.js")
        self.assertIn("script-src 'self'", r["Content-Security-Policy"])


class SaludTests(Base):
    def test_salud_simple_no_llama_a_la_api(self):
        r = self.client.get("/salud/")
        self.assertEqual(r.status_code, 200)
        self.req.assert_not_called()

    def test_salud_profundo_refleja_la_api(self):
        self.req.return_value = Resp(200, {"ok": True})
        self.assertEqual(self.client.get("/salud/?profundo=1").status_code, 200)
        self.req.side_effect = requests.ConnectionError()
        r = self.client.get("/salud/?profundo=1")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["api"], "sin respuesta")
