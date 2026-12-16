from django import forms
from .models import Actividad, Categoria

class ActividadForm(forms.ModelForm):
    class Meta:
        model = Actividad
        fields = ['titulo', 'descripcion', 'categorias', 'fecha', 'precio', 'cupo_maximo', 'imagen', 'latitud', 'longitud']
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'latitud': forms.HiddenInput(),
            'longitud': forms.HiddenInput(),
        }
        help_texts = {
            'categorias': 'Mantén presionada la tecla Ctrl para elegir más de una.',
        }

class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['nombre']
