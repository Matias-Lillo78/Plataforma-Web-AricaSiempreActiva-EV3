from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from gremios.models import Gremio
from experiencias.models import ExperienciaPanorama
from datetime import datetime
from .models import Actividad, Horario
from .forms import ActividadForm

def _gremio_del_usuario(request):
    return get_object_or_404(Gremio, perfil__usuario=request.user)

def _copiar_a_experiencia(actividad):
    experiencia, _ = ExperienciaPanorama.objects.update_or_create(
        actividad=actividad,
        defaults={
            'gremio': actividad.gremio,
            'titulo': actividad.titulo,
            'descripcion': actividad.descripcion,
            'imagen': actividad.imagen,
            'datos_contacto': actividad.gremio.contacto,
        },
    )
    experiencia.categorias.set(actividad.categorias.all())  

def lista_actividades(request):
   
    if request.user.is_authenticated and hasattr(request.user, 'perfil'):
        if request.user.perfil.rol.nombre == 'Gremio':
            return redirect('mis-actividades')
        if request.user.perfil.rol.nombre == 'Administrador':
            return redirect('panel')

    actividades = Actividad.objects.filter(estado='Activa')
    return render(request, 'catalogo/actividad_list.html', {'actividades': actividades})

def detalle_actividad(request, id):
    actividad = get_object_or_404(Actividad, pk=id)
    return render(request, 'catalogo/actividad_detail.html', {'actividad': actividad})


@login_required
def mis_actividades(request):
    gremio = _gremio_del_usuario(request)
    actividades = Actividad.objects.filter(gremio=gremio).annotate(inscritos=Sum('inscripcion__cantidad'))
    certificacion = gremio.certificacion_set.last()  

    
    id = request.GET.get('actividad')
    if id:
        elegida = get_object_or_404(actividades, pk=id)  # solo actividades de este gremio
    else:
        elegida = actividades.first()

    participantes = []
    recaudado = 0
    if elegida:
        participantes = elegida.inscripcion_set.all().order_by('-id')
        for inscripcion in participantes:
            recaudado += inscripcion.pago.monto

    return render(request, 'catalogo/mis_actividades.html', {
        'actividades': actividades,
        'gremio': gremio,
        'certificacion': certificacion,
        'elegida': elegida,
        'participantes': participantes,
        'recaudado': recaudado,
    })

def _leer_horarios(request):
    # lee los campos <input type="time" name="horarios"> (pueden ser varios)
    horas = []
    for texto in request.POST.getlist('horarios'):
        if texto and texto not in horas:
            horas.append(texto)
    horas.sort()
    return horas

def _guardar_horarios(actividad, horas):
    # borra solo los horarios que el gremio quitó (asi no se pierden los de las inscripciones)
    for horario in actividad.horarios.all():
        if horario.hora.strftime('%H:%M') not in horas:
            horario.delete()
    # crea los horarios nuevos
    existentes = [h.hora.strftime('%H:%M') for h in actividad.horarios.all()]
    for texto in horas:
        if texto not in existentes:
            Horario.objects.create(actividad=actividad, hora=datetime.strptime(texto, '%H:%M').time())
    # la primera hora se guarda en "hora" para que el mapa pueda filtrar por mañana, tarde o noche
    if horas:
        actividad.hora = datetime.strptime(horas[0], '%H:%M').time()
    else:
        actividad.hora = None
    actividad.save()

@login_required
def crear_actividad(request):
    gremio = _gremio_del_usuario(request)
    if not gremio.verificado():
        messages.error(request, 'Tu gremio debe estar verificado para publicar')
        return redirect('mis-actividades')

    form = ActividadForm(request.POST or None, request.FILES or None)
    horarios = _leer_horarios(request)
    # el horario es obligatorio: debe tener al menos uno
    error_horarios = request.method == 'POST' and not horarios
    if request.method == 'POST':
        if form.is_valid() and not error_horarios:
            actividad = form.save(commit=False)
            actividad.gremio = gremio 
            actividad.save()
            actividad.categorias.set(form.cleaned_data['categorias'])
            _guardar_horarios(actividad, horarios)
            _copiar_a_experiencia(actividad)
            messages.success(request, 'Actividad creada')
            return redirect('mis-actividades')
        messages.error(request, 'La actividad no se pudo crear')
    return render(request, 'catalogo/actividad_form.html', {'form': form, 'accion': 'Crear', 'horarios': horarios, 'error_horarios': error_horarios})

@login_required
def editar_actividad(request, id):

    actividad = get_object_or_404(Actividad, pk=id, gremio=_gremio_del_usuario(request))

    form = ActividadForm(request.POST or None, request.FILES or None, instance=actividad)
    horarios = _leer_horarios(request)
    error_horarios = request.method == 'POST' and not horarios
    if request.method == 'POST':
        if form.is_valid() and not error_horarios:
            form.save()
            _guardar_horarios(actividad, horarios)
            _copiar_a_experiencia(actividad)
            messages.success(request, 'Actividad actualizada')
            return redirect('mis-actividades')
    # al abrir el formulario se muestran los horarios que ya tiene la actividad
    if request.method == 'GET':
        horarios = [h.hora.strftime('%H:%M') for h in actividad.horarios.all()]
    return render(request, 'catalogo/actividad_form.html', {'form': form, 'accion': 'Actualizar', 'horarios': horarios, 'error_horarios': error_horarios})

@login_required
def eliminar_actividad(request, id):
    actividad = get_object_or_404(Actividad, pk=id, gremio=_gremio_del_usuario(request))

    if request.method == 'POST':
        actividad.delete() 
        messages.success(request, 'Actividad eliminada')
        return redirect('mis-actividades')
    return render(request, 'catalogo/actividad_delete.html', {'actividad': actividad})
