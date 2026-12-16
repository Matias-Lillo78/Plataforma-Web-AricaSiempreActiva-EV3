from django import forms
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from datetime import date
from django.db.models import Sum, Avg
from catalogo.models import Actividad
from carrito.models import Inscripcion, Pago
from experiencias.models import Comentario
from .models import Gremio, Certificacion, Documento, validar_pdf

MAXIMO_DOCUMENTOS = 10


def _revisar_archivos(archivos, ya_subidos):
    total = ya_subidos + len(archivos)
    if total == 0:
        return 'Adjunta al menos un documento'
    if total > MAXIMO_DOCUMENTOS:
        return f'Puedes tener máximo {MAXIMO_DOCUMENTOS} documentos por solicitud'
    for archivo in archivos:
        try:
            validar_pdf(archivo)
        except forms.ValidationError as error:
            return f'{archivo.name}: {error.messages[0]}'
    return ''


@login_required
def solicitar_certificacion(request):
    gremio = get_object_or_404(Gremio, perfil__usuario=request.user)

    if gremio.certificacion_set.filter(estado_solicitud__in=['Pendiente', 'Aprobada']).exists():
        messages.error(request, 'Ya tienes una solicitud en revisión o aprobada')
        return redirect('mis-actividades')

    
    certificacion = gremio.certificacion_set.filter(estado_solicitud='Observada').first()

    if request.method == 'POST':
        archivos = request.FILES.getlist('documentos') 
        ya_subidos = certificacion.documentos.count() if certificacion else 0
        rut = request.POST.get('antecedentes', '').strip()
        error = _revisar_archivos(archivos, ya_subidos)
        if not rut:
            error = 'Escribe el RUT de la empresa'

        if error:
            messages.error(request, error)
        else:
            if certificacion is None:
                certificacion = Certificacion(gremio=gremio)
            certificacion.antecedentes = rut  
            certificacion.estado_solicitud = 'Pendiente'
            certificacion.save()
            for archivo in archivos:
                Documento.objects.create(certificacion=certificacion, nombre=archivo.name, archivo=archivo)
            messages.success(request, 'Solicitud enviada')
            return redirect('mis-actividades')

    return render(request, 'gremios/solicitud.html', {'certificacion': certificacion, 'maximo': MAXIMO_DOCUMENTOS})


@login_required
def eliminar_documento(request, id):
    
    documento = get_object_or_404(Documento, pk=id, certificacion__gremio__perfil__usuario=request.user,
                                  certificacion__estado_solicitud='Observada')
    if request.method == 'POST':
        documento.archivo.delete()  
        documento.delete()
        messages.success(request, 'Documento eliminado')
    return redirect('solicitar-certificacion')


def _suma(pagos):
    return pagos.aggregate(Sum('monto'))['monto__sum'] or 0


def _mes_anterior(hoy):
    # devuelve (mes, año) del mes pasado
    if hoy.month == 1:
        return 12, hoy.year - 1
    return hoy.month - 1, hoy.year


@login_required
def estadisticas_gremio(request):
    gremio = get_object_or_404(Gremio, perfil__usuario=request.user)
    hoy = date.today()
    pagos = Pago.objects.filter(estado='Aprobado', inscripcion__actividad__gremio=gremio)
    mes_pasado, año_pasado = _mes_anterior(hoy)
    este_mes = _suma(pagos.filter(fecha__year=hoy.year, fecha__month=hoy.month))
    mes_anterior = _suma(pagos.filter(fecha__year=año_pasado, fecha__month=mes_pasado))

    actividades = Actividad.objects.filter(gremio=gremio).annotate(
        personas=Sum('inscripcion__cantidad'),
        ingresos=Sum('inscripcion__pago__monto'),
    ).order_by('-ingresos')
    # nota promedio de cada actividad (de las opiniones de su experiencia)
    for actividad in actividades:
        actividad.nota = Comentario.objects.filter(experiencia__actividad=actividad).aggregate(Avg('valoracion'))['valoracion__avg']

    opiniones = Comentario.objects.filter(experiencia__gremio=gremio)
    personas = Inscripcion.objects.filter(actividad__gremio=gremio).aggregate(Sum('cantidad'))['cantidad__sum'] or 0
    libres = actividades.aggregate(Sum('cupo_maximo'))['cupo_maximo__sum'] or 0

    return render(request, 'gremios/estadisticas.html', {
        'gremio': gremio,
        'hoy': hoy,
        'ingresos': _suma(pagos),
        'total_pagos': pagos.count(),
        'este_mes': este_mes,
        'diferencia': este_mes - mes_anterior,
        'mes_anterior': mes_anterior,
        'personas': personas,
        'promedio': opiniones.aggregate(Avg('valoracion'))['valoracion__avg'],
        'total_opiniones': opiniones.count(),
        'actividades': actividades,
        'cupos': [('Ocupados', personas), ('Libres', libres)],
        'total_cupos': personas + libres,
        'ultimas_opiniones': opiniones.order_by('-fecha', '-id')[:3],
    })


@login_required
def estadisticas_ventas(request):
    gremio = get_object_or_404(Gremio, perfil__usuario=request.user)
    hoy = date.today()
    pagos = Pago.objects.filter(estado='Aprobado', inscripcion__actividad__gremio=gremio)

    nombres = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic']
    meses = []
    for numero in range(1, 13):
        meses.append((nombres[numero - 1], _suma(pagos.filter(fecha__year=hoy.year, fecha__month=numero))))

    mes_pasado, año_pasado = _mes_anterior(hoy)
    actual = _suma(pagos.filter(fecha__year=hoy.year, fecha__month=hoy.month))
    anterior = _suma(pagos.filter(fecha__year=año_pasado, fecha__month=mes_pasado))

    return render(request, 'gremios/estadisticas_ventas.html', {
        'gremio': gremio,
        'hoy': hoy,
        'actual': actual,
        'anterior': anterior,
        'diferencia': actual - anterior,
        'total_año': _suma(pagos.filter(fecha__year=hoy.year)),
        'meses': meses,
        'pagos': pagos.order_by('-fecha', '-id')[:12],
    })


@login_required
def estadisticas_opiniones(request):
    gremio = get_object_or_404(Gremio, perfil__usuario=request.user)
    opiniones = Comentario.objects.filter(experiencia__gremio=gremio)
    notas = []
    for nota in [5, 4, 3, 2, 1]:
        notas.append((nota, opiniones.filter(valoracion=nota).count()))

    return render(request, 'gremios/estadisticas_opiniones.html', {
        'gremio': gremio,
        'promedio': opiniones.aggregate(Avg('valoracion'))['valoracion__avg'],
        'total': opiniones.count(),
        'cinco': opiniones.filter(valoracion=5).count(),
        'notas': notas,
        'opiniones': opiniones.order_by('-fecha', '-id'),
    })
