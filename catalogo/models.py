from django.db import models
from gremios.models import Gremio, validar_latitud, validar_longitud

# Create your models here.
class Categoria(models.Model):
    nombre = models.CharField(max_length=45)

    def __str__(self):
        return self.nombre

class Actividad(models.Model):
    gremio = models.ForeignKey(Gremio, on_delete=models.CASCADE)
    categorias = models.ManyToManyField(Categoria)
    titulo = models.CharField(max_length=100)
    descripcion = models.CharField(max_length=255)
    fecha = models.DateField()
    hora = models.TimeField(null=True, blank=True)
    lugar = models.CharField(max_length=150, blank=True, default='')
    precio = models.PositiveIntegerField(default=0)
    cupo_maximo = models.PositiveIntegerField(default=0)
    estado = models.CharField(max_length=20, default='Activa')
    imagen = models.ImageField(upload_to='actividades', null=True, blank=True)
    latitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, validators=[validar_latitud])
    longitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, validators=[validar_longitud])

    BLOQUES_HORARIO = (
        ('manana', 'Mañana (06:00 - 12:00)'),
        ('tarde', 'Tarde (12:00 - 19:00)'),
        ('noche', 'Noche (19:00 - 00:00)'),
    )

    def bloque_horario(self):
        """Agrupa la hora de la actividad en mañana / tarde / noche, para filtrar por horario."""
        if not self.hora:
            return None
        if self.hora.hour < 12:
            return 'manana'
        if self.hora.hour < 19:
            return 'tarde'
        return 'noche'

    def __str__(self):
        return self.titulo

class Horario(models.Model):
    # cada actividad puede tener varios horarios (ej: 14:00, 16:30)
    actividad = models.ForeignKey(Actividad, on_delete=models.CASCADE, related_name='horarios')
    hora = models.TimeField()

    class Meta:
        ordering = ['hora']

    def __str__(self):
        return self.hora.strftime('%H:%M')
