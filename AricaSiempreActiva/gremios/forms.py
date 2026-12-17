from django import forms
from .models import Gremio


class DatosGremioForm(forms.ModelForm):
    class Meta:
        model = Gremio
        fields = ['nombre_empresa', 'contacto', 'sitio_web']
        labels = {
            'nombre_empresa': 'Nombre del gremio',
            'contacto': 'Teléfono o correo de contacto',
            'sitio_web': 'Sitio web o red social',
        }


class UbicacionGremioForm(forms.ModelForm):
    class Meta:
        model = Gremio
        fields = ['direccion', 'latitud', 'longitud']
        labels = {'direccion': 'Dirección'}
        widgets = {
            'latitud': forms.HiddenInput(),
            'longitud': forms.HiddenInput(),
        }

