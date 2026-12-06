# Generated for Seven Deadly Memory.
import django.conf
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(django.conf.settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="PreferenciasAudio",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("musica_activada", models.BooleanField(default=True)),
                ("efectos_activados", models.BooleanField(default=True)),
                ("volumen_musica", models.PositiveSmallIntegerField(default=25)),
                ("volumen_efectos", models.PositiveSmallIntegerField(default=65)),
                ("usuario", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="preferencias_audio", to=django.conf.settings.AUTH_USER_MODEL)),
            ],
        ),
    ]
