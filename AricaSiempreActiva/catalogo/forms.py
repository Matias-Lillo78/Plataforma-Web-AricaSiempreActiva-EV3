from datetime import date
from django import forms
from .models import Actividad, Categoria

class ActividadForm(forms.ModelForm):
    class Meta:
        model = Actividad
        # los horarios se guardan aparte (pueden ser varios)
        fields = ['titulo', 'descripcion', 'categorias', 'fecha', 'precio', 'cupo_maximo', 'imagen', 'lugar', 'latitud', 'longitud']
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 4}),
            'fecha': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            # el lugar lo completa solo el buscador del mapa
            'lugar': forms.HiddenInput(),
            'latitud': forms.HiddenInput(),
            'longitud': forms.HiddenInput(),
        }
        labels = {
            'titulo': 'Título',
            'descripcion': 'Descripción',
            'categorias': 'Categorías (Ctrl para elegir varias)',
            'fecha': 'Día',
            'precio': 'Precio por persona',
            'cupo_maximo': 'Cupos',
            'imagen': 'Foto',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # el calendario no deja elegir dias que ya pasaron
        self.fields['fecha'].widget.attrs['min'] = date.today().isoformat()

    def clean_fecha(self):
        fecha = self.cleaned_data['fecha']
        # al editar se puede dejar la misma fecha que ya tenia la actividad
        if self.instance.pk and fecha == self.instance.fecha:
            return fecha
        if fecha < date.today():
            raise forms.ValidationError('La fecha no puede ser anterior a hoy')
        return fecha

class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['nombre']
