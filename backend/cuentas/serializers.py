from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as ErrorDjango
from django.core.validators import validate_email
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import PreferenciasAudio
from .permisos import es_usuario_servicio

User = get_user_model()


def datos_usuario(usuario):
    return {
        "id": usuario.id,
        "username": usuario.username,
        "email": usuario.email,
        "servicio": es_usuario_servicio(usuario),
    }


def datos_preferencias(p):
    return {
        "musica_activada": p.musica_activada,
        "efectos_activados": p.efectos_activados,
        "volumen_musica": p.volumen_musica,
        "volumen_efectos": p.volumen_efectos,
    }


class RegistroSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.CharField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password2 = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_username(self, valor):
        valor = valor.strip()
        if len(valor) < 3:
            raise serializers.ValidationError("El usuario debe tener al menos 3 caracteres.")
        if not all(c.isalnum() or c in "@.+-_" for c in valor):
            raise serializers.ValidationError("Solo letras, números y @/./+/-/_ .")
        if User.objects.filter(username__iexact=valor).exists():
            raise serializers.ValidationError("Ese nombre de usuario ya existe.")
        return valor

    def validate_email(self, valor):
        valor = valor.strip()
        try:
            validate_email(valor)
        except ErrorDjango:
            raise serializers.ValidationError("Ingresa un correo electrónico válido.")
        if User.objects.filter(email__iexact=valor).exists():
            raise serializers.ValidationError("Este correo electrónico ya está registrado.")
        return valor

    def validate(self, datos):
        if datos["password"] != datos["password2"]:
            raise serializers.ValidationError({"password2": ["Las contraseñas no coinciden."]})
        candidato = User(username=datos["username"], email=datos["email"])
        try:
            validate_password(datos["password"], candidato)  # validadores de Django
        except ErrorDjango as e:
            raise serializers.ValidationError({"password": list(e.messages)})
        return datos

    def create(self, datos):
        return User.objects.create_user(
            username=datos["username"], email=datos["email"], password=datos["password"]
        )


class LoginSerializer(TokenObtainPairSerializer):
    """Igual que el de simplejwt, pero responde también con los datos del usuario."""

    def validate(self, attrs):
        datos = super().validate(attrs)
        datos["ok"] = True
        datos["usuario"] = datos_usuario(self.user)
        if not es_usuario_servicio(self.user):
            p, _ = PreferenciasAudio.objects.get_or_create(usuario=self.user)
            datos["preferencias_audio"] = datos_preferencias(p)
        return datos


class PreferenciasSerializer(serializers.ModelSerializer):
    volumen_musica = serializers.IntegerField(min_value=0, max_value=100, required=False)
    volumen_efectos = serializers.IntegerField(min_value=0, max_value=100, required=False)

    class Meta:
        model = PreferenciasAudio
        fields = ["musica_activada", "efectos_activados", "volumen_musica", "volumen_efectos"]
