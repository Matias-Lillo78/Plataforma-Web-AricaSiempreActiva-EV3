from django import forms
from .models import Actividad, Categoria

class ActividadForm(forms.ModelForm):
    class Meta:
        model = Actividad
        fields = ['titulo', 'descripcion', 'categorias', 'fecha', 'hora', 'lugar', 'precio', 'cupo_maximo', 'imagen', 'latitud', 'longitud']
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'hora': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
            'lugar': forms.TextInput(attrs={'placeholder': 'Ej: Playa Chinchorro, sector norte'}),
            'latitud': forms.HiddenInput(),
            'longitud': forms.HiddenInput(),
        }
        labels = {
            'fecha': 'Día',
            'hora': 'Horario',
            'lugar': 'Lugar',
        }
        help_texts = {
            'categorias': 'Mantén presionada la tecla Ctrl para elegir más de una.',
            'hora': 'Hora de inicio de la actividad.',
            'lugar': 'Nombre o referencia del lugar (se completa solo al buscar en el mapa, puedes editarlo).',
        }

class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['nombre']
