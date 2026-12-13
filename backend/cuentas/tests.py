"""Pruebas de autenticación JWT, privilegios y preferencias de audio."""
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from .models import PreferenciasAudio

User = get_user_model()
CLAVE = "Clave-Segura-98765"


def registrar(c, usuario="maria", email="maria@example.com", clave=CLAVE, clave2=None):
    return c.post(
        "/api/auth/registro/",
        {"username": usuario, "email": email, "password": clave, "password2": clave2 or clave},
        format="json",
    )


class AuthJWTTests(TestCase):
    def setUp(self):
        self.c = APIClient()

    def test_c01_registro_valido_devuelve_tokens(self):
        r = registrar(self.c)
        self.assertEqual(r.status_code, 201)
        d = r.json()
        self.assertTrue(d["access"] and d["refresh"])
        self.assertEqual(d["usuario"]["username"], "maria")
        self.assertTrue(PreferenciasAudio.objects.filter(usuario__username="maria").exists())

    def test_c01_registro_rechaza_duplicados_y_claves_debiles(self):
        registrar(self.c)
        self.assertEqual(registrar(self.c).status_code, 400)  # usuario y correo repetidos
        self.assertIn("password", registrar(self.c, "otra", "otra@example.com", "12345678", "12345678").json()["campos"])
        self.assertIn("password2", registrar(self.c, "otra", "otra@example.com", CLAVE, "distinta").json()["campos"])
        self.assertIn("email", registrar(self.c, "otra", "no-es-correo").json()["campos"])

    def test_login_devuelve_access_y_refresh(self):
        registrar(self.c)
        r = self.c.post("/api/auth/login/", {"username": "maria", "password": CLAVE}, format="json")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertTrue(d["access"] and d["refresh"])
        self.assertIn("preferencias_audio", d)

    def test_login_incorrecto_responde_401_con_formato_comun(self):
        registrar(self.c)
        r = self.c.post("/api/auth/login/", {"username": "maria", "password": "mal"}, format="json")
        self.assertEqual(r.status_code, 401)
        self.assertFalse(r.json()["ok"])

    def test_c02_token_valido_abre_endpoints_protegidos(self):
        access = registrar(self.c).json()["access"]
        self.assertEqual(self.c.get("/api/auth/yo/").status_code, 401)
        self.c.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        r = self.c.get("/api/auth/yo/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["usuario"]["username"], "maria")

    def test_token_manipulado_se_rechaza(self):
        access = registrar(self.c).json()["access"]
        self.c.credentials(HTTP_AUTHORIZATION=f"Bearer {access[:-3]}abc")
        self.assertEqual(self.c.get("/api/auth/yo/").status_code, 401)

    def test_refresh_entrega_nuevo_access(self):
        refresh = registrar(self.c).json()["refresh"]
        r = self.c.post("/api/auth/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["access"])

    def test_logout_invalida_el_refresh_token(self):
        refresh = registrar(self.c).json()["refresh"]
        self.assertEqual(self.c.post("/api/auth/logout/", {"refresh": refresh}, format="json").status_code, 200)
        self.assertEqual(self.c.post("/api/auth/refresh/", {"refresh": refresh}, format="json").status_code, 401)
        # idempotente
        self.assertEqual(self.c.post("/api/auth/logout/", {"refresh": refresh}, format="json").status_code, 200)


class PreferenciasAudioTests(TestCase):
    def setUp(self):
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION=f"Bearer {registrar(self.c).json()['access']}")

    def test_c12_guardar_y_leer_preferencias(self):
        r = self.c.put(
            "/api/preferencias-audio/",
            {"musica_activada": False, "efectos_activados": True, "volumen_musica": 40, "volumen_efectos": 80},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        p = self.c.get("/api/preferencias-audio/").json()["preferencias"]
        self.assertEqual(p, {"musica_activada": False, "efectos_activados": True, "volumen_musica": 40, "volumen_efectos": 80})

    def test_rechaza_volumen_fuera_de_rango(self):
        self.assertEqual(self.c.put("/api/preferencias-audio/", {"volumen_musica": 150}, format="json").status_code, 400)

    def test_actualizacion_parcial(self):
        self.c.patch("/api/preferencias-audio/", {"volumen_efectos": 10}, format="json")
        p = self.c.get("/api/preferencias-audio/").json()["preferencias"]
        self.assertEqual(p["volumen_efectos"], 10)
        self.assertEqual(p["volumen_musica"], 25)  # sin cambios


class UsuarioServicioTests(TestCase):
    """El usuario de servicio del frontend tiene privilegios básicos: solo datos públicos."""

    def setUp(self):
        call_command("crear_usuario_servicio", usuario="svc_test", password="Servicio-Clave-12345", verbosity=0)
        self.c = APIClient()
        r = self.c.post("/api/auth/login/", {"username": "svc_test", "password": "Servicio-Clave-12345"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["usuario"]["servicio"])
        self.c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['access']}")

    def test_no_es_staff_ni_superusuario_ni_tiene_permisos(self):
        u = User.objects.get(username="svc_test")
        self.assertFalse(u.is_staff or u.is_superuser)
        self.assertEqual(u.get_all_permissions(), set())
        self.assertEqual(list(u.groups.values_list("name", flat=True)), ["servicio_frontend"])

    def test_puede_leer_clasificacion_y_niveles(self):
        self.assertEqual(self.c.get("/api/clasificacion/").status_code, 200)
        self.assertEqual(self.c.get("/api/niveles/").status_code, 200)

    def test_no_puede_jugar_ni_ver_perfiles(self):
        self.assertEqual(self.c.post("/api/partidas/nueva/", {"nivel": "facil"}, format="json").status_code, 403)
        self.assertEqual(self.c.get("/api/perfil/").status_code, 403)
        self.assertEqual(self.c.get("/api/historial/").status_code, 403)
        self.assertEqual(self.c.get("/api/preferencias-audio/").status_code, 403)

    def test_el_comando_es_idempotente_y_rota_la_clave(self):
        call_command("crear_usuario_servicio", usuario="svc_test", password="Otra-Clave-Nueva-777", verbosity=0)
        self.assertEqual(User.objects.filter(username="svc_test").count(), 1)
        r = APIClient().post("/api/auth/login/", {"username": "svc_test", "password": "Otra-Clave-Nueva-777"}, format="json")
        self.assertEqual(r.status_code, 200)
