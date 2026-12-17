from datetime import date, timedelta
from django.urls import reverse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, Avg, Max
from registro.models import Administrador, Perfil
from gremios.models import Gremio, Certificacion, HistorialDecision
from catalogo.models import Categoria, Actividad
from catalogo.forms import CategoriaForm
from carrito.models import Inscripcion, Pago
from experiencias.models import Comentario, ExperienciaPanorama

def _admin_del_usuario(request):
    return get_object_or_404(Administrador, perfil__usuario=request.user)

@login_required
def panel_inicio(request):
    _admin_del_usuario(request)
    # seccion elegida en el menu lateral (por defecto las solicitudes)
    seccion = request.GET.get('seccion', 'solicitudes')
    return render(request, 'panel/panel.html', {
        'seccion': seccion,
        'pendientes': Certificacion.objects.filter(estado_solicitud='Pendiente'),
        'gremios': Gremio.objects.all(),
        'categorias': Categoria.objects.annotate(total=Count('actividad')),  
        'historial': HistorialDecision.objects.order_by('-id')[:10],
        'form': CategoriaForm(),
    })

@login_required
def revisar_certificacion(request, id):
    _admin_del_usuario(request)
    certificacion = get_object_or_404(Certificacion, pk=id)
    return render(request, 'panel/revisar.html', {
        'c': certificacion,
        'historial': certificacion.historialdecision_set.order_by('-id'),
    })

@login_required
def decidir_certificacion(request, id):
    admin = _admin_del_usuario(request)
    certificacion = get_object_or_404(Certificacion, pk=id)
    estado = request.POST.get('estado')    
    mensaje = request.POST.get('mensaje', '')

    if request.method == 'POST' and estado in ['Aprobada', 'Rechazada', 'Observada']:
        if estado != 'Aprobada' and not mensaje:
            messages.error(request, 'Escribe un mensaje para el gremio')
            return redirect('revisar-certificacion', id)

        HistorialDecision.objects.create(
            administrador=admin,
            certificacion=certificacion,
            estado_anterior=certificacion.estado_solicitud,
            estado_nuevo=estado,
            observaciones=mensaje,
        )
        certificacion.estado_solicitud = estado
        certificacion.mensaje_admin = mensaje
        certificacion.administrador = admin
        if estado == 'Aprobada':
            certificacion.fecha_emision = date.today()
            certificacion.estado_vigencia = 'Vigente'
        certificacion.save()
        messages.success(request, f'Solicitud {estado.lower()}')
    return redirect('panel')

@login_required
def crear_categoria(request):
    _admin_del_usuario(request)
    form = CategoriaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Categoría creada')
    return redirect(reverse('panel') + '?seccion=categorias')

@login_required
def eliminar_categoria(request, id):
    _admin_del_usuario(request)
    categoria = get_object_or_404(Categoria, pk=id)

    if request.method == 'POST':
        if categoria.actividad_set.exists() or categoria.experienciapanorama_set.exists():
            messages.error(request, f'No se puede eliminar "{categoria}": tiene actividades asociadas')
        else:
            categoria.delete()
            messages.success(request, 'Categoría eliminada')
    return redirect(reverse('panel') + '?seccion=categorias')

def _suma(pagos):
    # suma el monto de los pagos que le pasemos
    return pagos.aggregate(Sum('monto'))['monto__sum'] or 0

def _pagos():
    return Pago.objects.filter(estado='Aprobado')

def _meses_del_año(año):
    nombres = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic']
    meses = []
    for numero in range(1, 13):
        meses.append((nombres[numero - 1], _suma(_pagos().filter(fecha__year=año, fecha__month=numero))))
    return meses

@login_required
def estadisticas(request):
    _admin_del_usuario(request)
    hoy = date.today()
    pagos = _pagos()

    ingresos = _suma(pagos)
    ticket = 0
    if pagos.count() > 0:
        ticket = ingresos // pagos.count()

    # ganancias de las ultimas 4 semanas
    semanas = []
    for i in range(4):
        fin = hoy - timedelta(days=7 * i)
        inicio = fin - timedelta(days=6)
        semanas.append((inicio, fin, _suma(pagos.filter(fecha__range=(inicio, fin)))))
    mayor_semana = max([total for inicio, fin, total in semanas]) or 1

    return render(request, 'panel/estadisticas.html', {
        'hoy': hoy,
        'semana': _suma(pagos.filter(fecha__gte=hoy - timedelta(days=6))),
        'mes': _suma(pagos.filter(fecha__year=hoy.year, fecha__month=hoy.month)),
        'ingresos': ingresos,
        'ticket': ticket,
        'total_pagos': pagos.count(),
        'semanas': semanas,
        'mayor_semana': mayor_semana,
        'turistas': Perfil.objects.filter(rol__nombre='Turista').count(),
        'total_gremios': Gremio.objects.count(),
        'verificados': Gremio.objects.filter(certificacion__estado_solicitud='Aprobada').distinct().count(),
        'total_actividades': Actividad.objects.count(),
        'con_cupos': Actividad.objects.filter(cupo_maximo__gt=0).count(),
        'personas': Inscripcion.objects.aggregate(Sum('cantidad'))['cantidad__sum'] or 0,
        'total_inscripciones': Inscripcion.objects.count(),
        'promedio': Comentario.objects.aggregate(Avg('valoracion'))['valoracion__avg'],
        'total_opiniones': Comentario.objects.count(),
        'pendientes': Certificacion.objects.filter(estado_solicitud='Pendiente').count(),
    })

# ---------- Detalles de cada estadistica ----------

@login_required
def detalle_semana(request):
    _admin_del_usuario(request)
    hoy = date.today()
    inicio = hoy - timedelta(days=6)
    actual = _suma(_pagos().filter(fecha__range=(inicio, hoy)))
    anterior = _suma(_pagos().filter(fecha__range=(inicio - timedelta(days=7), inicio - timedelta(days=1))))

    dias = []
    for i in range(7):
        dia = inicio + timedelta(days=i)
        dias.append((dia, _suma(_pagos().filter(fecha=dia))))
    mayor_dia = max([total for dia, total in dias]) or 1
    mejor_dia = dias[0]
    for dia in dias:
        if dia[1] > mejor_dia[1]:
            mejor_dia = dia

    return render(request, 'panel/detalle_semana.html', {
        'mejor_dia': mejor_dia,
        'promedio_dia': actual // 7,
        'actual': actual,
        'anterior': anterior,
        'diferencia': actual - anterior,
        'inicio': inicio,
        'hoy': hoy,
        'dias': dias,
        'mayor_dia': mayor_dia,
        'actividades': Actividad.objects.filter(inscripcion__pago__fecha__gte=inicio).annotate(
            total=Sum('inscripcion__pago__monto'), personas=Sum('inscripcion__cantidad')).order_by('-total'),
    })

@login_required
def detalle_mes(request):
    _admin_del_usuario(request)
    hoy = date.today()
    if hoy.month == 1:
        mes_anterior, año_anterior = 12, hoy.year - 1
    else:
        mes_anterior, año_anterior = hoy.month - 1, hoy.year
    actual = _suma(_pagos().filter(fecha__year=hoy.year, fecha__month=hoy.month))
    anterior = _suma(_pagos().filter(fecha__year=año_anterior, fecha__month=mes_anterior))
    meses = _meses_del_año(hoy.year)
    mejor_mes = meses[0]
    total_año = 0
    for mes in meses:
        total_año = total_año + mes[1]
        if mes[1] > mejor_mes[1]:
            mejor_mes = mes

    return render(request, 'panel/detalle_mes.html', {
        'mejor_mes': mejor_mes,
        'total_año': total_año,
        'hoy': hoy,
        'actual': actual,
        'anterior': anterior,
        'diferencia': actual - anterior,
        'meses': meses,
        'mayor_mes': max([total for nombre, total in meses]) or 1,
        'gremios': Gremio.objects.filter(actividad__inscripcion__pago__fecha__year=hoy.year, actividad__inscripcion__pago__fecha__month=hoy.month).annotate(
            total=Sum('actividad__inscripcion__pago__monto')).order_by('-total'),
    })

@login_required
def detalle_ingresos(request):
    _admin_del_usuario(request)
    ingresos = _suma(_pagos())
    meses = _meses_del_año(date.today().year)
    mejor_mes = meses[0]
    for mes in meses:
        if mes[1] > mejor_mes[1]:
            mejor_mes = mes

    return render(request, 'panel/detalle_ingresos.html', {
        'ingresos': ingresos,
        'total_pagos': _pagos().count(),
        'mejor_mes': mejor_mes,
        'gremios': Gremio.objects.annotate(total=Sum('actividad__inscripcion__pago__monto')).filter(total__gt=0).order_by('-total'),
        'pagos': _pagos().order_by('-fecha', '-id'),
    })

@login_required
def detalle_ticket(request):
    _admin_del_usuario(request)
    pagos = _pagos()
    ticket = 0
    if pagos.count() > 0:
        ticket = _suma(pagos) // pagos.count()

    return render(request, 'panel/detalle_ticket.html', {
        'ticket': ticket,
        'mas_alto': pagos.order_by('-monto').first(),
        'mas_bajo': pagos.order_by('monto').first(),
        'precio_promedio': Actividad.objects.aggregate(Avg('precio'))['precio__avg'],
        'mayor_precio': Actividad.objects.aggregate(Max('precio'))['precio__max'] or 1,
        'actividades': Actividad.objects.annotate(ticket=Avg('inscripcion__pago__monto'), compras=Count('inscripcion__pago'),
                                                personas=Avg('inscripcion__cantidad')).order_by('-precio'),
    })

@login_required
def detalle_turistas(request):
    _admin_del_usuario(request)
    turistas = Perfil.objects.filter(rol__nombre='Turista').annotate(
        inscripciones=Count('inscripcion'), personas=Sum('inscripcion__cantidad'), gastado=Sum('inscripcion__pago__monto')).order_by('-gastado')
    con_compras = turistas.filter(inscripciones__gt=0).count()
    return render(request, 'panel/detalle_turistas.html', {
        'turistas': turistas,
        'total': turistas.count(),
        'con_compras': con_compras,
        'sin_compras': turistas.count() - con_compras,
    })

@login_required
def detalle_gremios(request):
    _admin_del_usuario(request)
    verificados = Gremio.objects.filter(certificacion__estado_solicitud='Aprobada').distinct().count()
    return render(request, 'panel/detalle_gremios.html', {
        'total': Gremio.objects.count(),
        'verificados': verificados,
        'sin_verificar': Gremio.objects.count() - verificados,
        'gremios': Gremio.objects.annotate(num_actividades=Count('actividad', distinct=True), personas=Sum('actividad__inscripcion__cantidad'),
                                        ingresos=Sum('actividad__inscripcion__pago__monto')).order_by('-ingresos'),
    })

@login_required
def detalle_actividades(request):
    _admin_del_usuario(request)
    ocupados = Inscripcion.objects.aggregate(Sum('cantidad'))['cantidad__sum'] or 0
    libres = Actividad.objects.aggregate(Sum('cupo_maximo'))['cupo_maximo__sum'] or 0
    return render(request, 'panel/detalle_actividades.html', {
        'cupos': [('Ocupados', ocupados), ('Libres', libres)],
        'total_cupos': ocupados + libres,
        'total_inscritos': ocupados,
        'categorias': Categoria.objects.annotate(total=Count('actividad')).order_by('-total'),
        'total_categorias': Categoria.objects.aggregate(total=Count('actividad'))['total'],
        'total': Actividad.objects.count(),
        'con_cupos': Actividad.objects.filter(cupo_maximo__gt=0).count(),
        'agotadas': Actividad.objects.filter(cupo_maximo=0).count(),
        'actividades': Actividad.objects.annotate(inscritos=Sum('inscripcion__cantidad'), ingresos=Sum('inscripcion__pago__monto')).order_by('-inscritos'),
    })

@login_required
def detalle_valoraciones(request):
    _admin_del_usuario(request)
    total = Comentario.objects.count()
    notas = []
    for nota in [5, 4, 3, 2, 1]:
        notas.append((nota, Comentario.objects.filter(valoracion=nota).count()))
    return render(request, 'panel/detalle_valoraciones.html', {
        'promedio': Comentario.objects.aggregate(Avg('valoracion'))['valoracion__avg'],
        'total': total,
        'cinco': Comentario.objects.filter(valoracion=5).count(),
        'notas': notas,
        'experiencias': ExperienciaPanorama.objects.annotate(nota=Avg('comentario__valoracion'), opiniones=Count('comentario')).filter(opiniones__gt=0).order_by('-nota'),
    })

@login_required
def detalle_solicitudes(request):
    _admin_del_usuario(request)
    solicitudes = []
    for estado in ['Pendiente', 'Observada', 'Aprobada', 'Rechazada']:
        solicitudes.append((estado, Certificacion.objects.filter(estado_solicitud=estado).count()))
    return render(request, 'panel/detalle_solicitudes.html', {
        'solicitudes': solicitudes,
        'total_solicitudes': Certificacion.objects.count(),
    })

@login_required
def detalle_rankings(request):
    _admin_del_usuario(request)
    return render(request, 'panel/detalle_rankings.html', {
        'ingresos': _suma(_pagos()),
        'top': Actividad.objects.annotate(personas=Sum('inscripcion__cantidad')).filter(personas__gt=0).order_by('-personas')[:5],
        'top_gremios': Gremio.objects.annotate(total=Sum('actividad__inscripcion__pago__monto')).filter(total__gt=0).order_by('-total')[:5],
        'mejor_valoradas': ExperienciaPanorama.objects.annotate(nota=Avg('comentario__valoracion'), opiniones=Count('comentario')).filter(opiniones__gt=0).order_by('-nota')[:5],
    })
