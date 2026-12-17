from django import forms
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from datetime import date
from django.db.models import Sum, Avg
from catalogo.models import Actividad
from carrito.models import Inscripcion, Pago
from experiencias.models import Comentario
from .models import Gremio, Certificacion, Documento, validar_pdf
from .forms import DatosGremioForm, UbicacionGremioForm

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


def _rut_valido(rut):
    rut = rut.replace('.', '')
    if '-' not in rut:
        return False
    partes = rut.split('-')
    numero = partes[0]
    digito = partes[1].upper()
    if not numero.isdigit() or len(numero) < 7 or len(numero) > 8:
        return False
    if digito != 'K' and not digito.isdigit():
        return False
    if len(digito) != 1:
        return False
    return True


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
        elif not _rut_valido(rut):
            error = 'Escribe un rut valido: 12.345.678-9'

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
    # seccion elegida en el menu lateral (por defecto el resumen)
    seccion = request.GET.get('seccion', 'resumen')

    pagos = Pago.objects.filter(estado='Aprobado', inscripcion__actividad__gremio=gremio)
    opiniones = Comentario.objects.filter(experiencia__gremio=gremio)
    actividades = Actividad.objects.filter(gremio=gremio).annotate(
        personas=Sum('inscripcion__cantidad'),
        ingresos=Sum('inscripcion__pago__monto'),
    ).order_by('-ingresos')
    personas = Inscripcion.objects.filter(actividad__gremio=gremio).aggregate(Sum('cantidad'))['cantidad__sum'] or 0
    libres = actividades.aggregate(Sum('cupo_maximo'))['cupo_maximo__sum'] or 0

    mes_pasado, año_pasado = _mes_anterior(hoy)
    este_mes = _suma(pagos.filter(fecha__year=hoy.year, fecha__month=hoy.month))
    mes_anterior = _suma(pagos.filter(fecha__year=año_pasado, fecha__month=mes_pasado))

    # datos que se usan en el menu y en el resumen
    datos = {
        'gremio': gremio,
        'hoy': hoy,
        'seccion': seccion,
        'ingresos': _suma(pagos),
        'total_pagos': pagos.count(),
        'este_mes': este_mes,
        'mes_anterior': mes_anterior,
        'diferencia': este_mes - mes_anterior,
        'personas': personas,
        'libres': libres,
        'total_cupos': personas + libres,
        'cupos': [('Ocupados', personas), ('Libres', libres)],
        'promedio': opiniones.aggregate(Avg('valoracion'))['valoracion__avg'],
        'total_opiniones': opiniones.count(),
        'actividades': actividades,
    }

    # datos extra solo de la seccion elegida
    if seccion == 'ventas':
        nombres = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic']
        meses = []
        for numero in range(1, 13):
            meses.append((nombres[numero - 1], _suma(pagos.filter(fecha__year=hoy.year, fecha__month=numero))))
        datos['meses'] = meses
        datos['total_año'] = _suma(pagos.filter(fecha__year=hoy.year))
        datos['pagos'] = pagos.order_by('-fecha', '-id')

    elif seccion == 'actividades':
        # nota promedio de cada actividad
        for actividad in actividades:
            actividad.nota = Comentario.objects.filter(experiencia__actividad=actividad).aggregate(Avg('valoracion'))['valoracion__avg']

    elif seccion == 'opiniones':
        notas = []
        for nota in [5, 4, 3, 2, 1]:
            notas.append((nota, opiniones.filter(valoracion=nota).count()))
        datos['notas'] = notas
        datos['opiniones'] = opiniones.order_by('-fecha', '-id')

    return render(request, 'gremios/estadisticas.html', datos)


@login_required
def perfil_gremio(request):
    gremio = get_object_or_404(Gremio, perfil__usuario=request.user)
    seccion = request.GET.get('seccion', 'resumen')
    verificado = gremio.verificado()

    # cada seccion tiene su propio formulario, solo se llena el que se envio
    enviado = request.POST if request.method == 'POST' else None
    datos_form = DatosGremioForm(enviado if seccion == 'datos' else None, instance=gremio)
    ubicacion_form = UbicacionGremioForm(enviado if seccion == 'ubicacion' else None, instance=gremio)

    if request.method == 'POST':
        if seccion == 'datos':
            form = datos_form
        else:
            form = ubicacion_form
            # la ubicacion solo la pueden poner los gremios verificados
            if not verificado:
                messages.error(request, 'Tu gremio debe estar verificado para agregar su ubicación')
                return redirect(reverse('perfil-gremio') + '?seccion=ubicacion')

        if form.is_valid():
            form.save()
            messages.success(request, 'Cambios guardados')
            return redirect(reverse('perfil-gremio') + '?seccion=' + seccion)
        messages.error(request, 'Revisa los datos del formulario')

    # estado de la ultima solicitud de verificacion (para mostrarlo en la seccion ubicacion)
    solicitud = gremio.certificacion_set.order_by('-id').first()

    return render(request, 'gremios/perfil.html', {
        'gremio': gremio,
        'seccion': seccion,
        'verificado': verificado,
        'solicitud': solicitud,
        'datos_form': datos_form,
        'ubicacion_form': ubicacion_form,
        'total_actividades': Actividad.objects.filter(gremio=gremio).count(),
    })