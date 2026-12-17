

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('catalogo', '0006_actividad_latitud_actividad_longitud'),
    ]

    operations = [
        migrations.AddField(
            model_name='actividad',
            name='hora',
            field=models.TimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='actividad',
            name='lugar',
            field=models.CharField(blank=True, default='', max_length=150),
        ),
    ]
