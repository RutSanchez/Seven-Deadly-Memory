from django.core.management.base import BaseCommand

from juego.servicios import cerrar_vencidas


class Command(BaseCommand):
    help = "Marca como TIEMPO_AGOTADO las partidas EN_CURSO cuyo límite ya pasó."

    def handle(self, *args, **opciones):
        cerradas = cerrar_vencidas()
        self.stdout.write(self.style.SUCCESS(f"Partidas cerradas: {cerradas}"))
