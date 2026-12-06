import json

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import PreferenciasAudio


class PreferenciasAudioTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username="audio_test", password="ClaveSegura-12345"
        )
        self.client.login(username="audio_test", password="ClaveSegura-12345")

    def test_perfil_crea_preferencias_por_defecto(self):
        respuesta = self.client.get(reverse("cuentas:perfil"))
        self.assertEqual(respuesta.status_code, 200)
        preferencias = PreferenciasAudio.objects.get(usuario=self.usuario)
        self.assertTrue(preferencias.efectos_activados)
        self.assertEqual(preferencias.volumen_musica, 25)

    def test_guardar_preferencias_audio(self):
        respuesta = self.client.post(
            reverse("cuentas:preferencias_audio"),
            data=json.dumps({
                "musica_activada": False,
                "efectos_activados": True,
                "volumen_musica": 40,
                "volumen_efectos": 80,
            }),
            content_type="application/json",
        )
        self.assertEqual(respuesta.status_code, 200)
        preferencias = PreferenciasAudio.objects.get(usuario=self.usuario)
        self.assertFalse(preferencias.musica_activada)
        self.assertTrue(preferencias.efectos_activados)
        self.assertEqual(preferencias.volumen_musica, 40)
        self.assertEqual(preferencias.volumen_efectos, 80)

    def test_rechaza_volumen_fuera_de_rango(self):
        respuesta = self.client.post(
            reverse("cuentas:preferencias_audio"),
            data=json.dumps({"volumen_musica": 150}),
            content_type="application/json",
        )
        self.assertEqual(respuesta.status_code, 400)
    def test_inicio_requiere_autenticacion(self):
        self.client.logout()
        respuesta = self.client.get(reverse("cuentas:inicio"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("cuentas:login"), respuesta.url)


    def test_cerrar_sesion_protege_perfil(self):
        self.client.post(reverse('cuentas:logout'))
        respuesta = self.client.get(reverse('cuentas:perfil'))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse('cuentas:login'), respuesta.url)
