import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Dificultad(models.TextChoices):
    FACIL = "facil", "Fácil"
    NORMAL = "normal", "Normal"
    DIFICIL = "dificil", "Difícil"


class Estado(models.TextChoices):
    EN_CURSO = "EN_CURSO", "En curso"
    GANADA = "GANADA", "Ganada"
    PERDIDA = "PERDIDA", "Perdida"
    TIEMPO_AGOTADO = "TIEMPO_AGOTADO", "Tiempo agotado"
    ABANDONADA = "ABANDONADA", "Abandonada"


class Partida(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="partidas"
    )
    dificultad = models.CharField(max_length=10, choices=Dificultad.choices)
    estado = models.CharField(max_length=15, choices=Estado.choices, default=Estado.EN_CURSO)
    inicio_servidor = models.DateTimeField(default=timezone.now)
    limite_segundos = models.PositiveIntegerField()
    fin_servidor = models.DateTimeField(null=True, blank=True)
    duracion_segundos = models.FloatField(null=True, blank=True)
    puntaje = models.PositiveIntegerField(default=0)
    errores = models.PositiveSmallIntegerField(default=0)
    movimientos = models.PositiveIntegerField(default=0)
    # Estado PRIVADO: {"orden": [...], "emparejadas": [...], "visibles": [...], "bloqueo_hasta": ts}
    estado_juego = models.JSONField(default=dict)
    semilla = models.CharField(max_length=32, blank=True)  # identificador de la baraja (auditoría)
    version = models.PositiveIntegerField(default=1)       # sube con cada cambio de estado

    class Meta:
        ordering = ["-inicio_servidor"]
        constraints = [
            # Solo una partida EN_CURSO por usuario (lo garantiza la base de datos).
            models.UniqueConstraint(
                fields=["usuario"],
                condition=Q(estado="EN_CURSO"),
                name="una_partida_en_curso_por_usuario",
            ),
        ]
        indexes = [
            models.Index(fields=["dificultad", "estado", "puntaje"], name="idx_dif_estado_puntaje"),
        ]

    def __str__(self):
        return f"{self.usuario} · {self.dificultad} · {self.estado}"


class Movimiento(models.Model):
    partida = models.ForeignKey(Partida, on_delete=models.CASCADE, related_name="jugadas")
    numero = models.PositiveIntegerField()
    tipo = models.CharField(max_length=20)
    datos = models.JSONField(default=dict)
    creado_en = models.DateTimeField(default=timezone.now)
    aceptado = models.BooleanField(default=True)
    # Respuesta que se devolvió: así una jugada repetida recibe exactamente la misma.
    respuesta = models.JSONField(default=dict)
    codigo = models.PositiveSmallIntegerField(default=200)

    class Meta:
        ordering = ["numero"]
        constraints = [
            # Evita jugadas duplicadas con el mismo número de secuencia.
            models.UniqueConstraint(fields=["partida", "numero"], name="movimiento_unico_por_partida"),
        ]

    def __str__(self):
        return f"{self.partida_id} #{self.numero} ({'ok' if self.aceptado else 'rechazado'})"
