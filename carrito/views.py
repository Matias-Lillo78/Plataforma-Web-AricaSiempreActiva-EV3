import uuid
from datetime import date
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from transbank.webpay.webpay_plus.transaction import Transaction
from transbank.common.options import WebpayOptions
from transbank.common.integration_commerce_codes import IntegrationCommerceCodes
from transbank.common.integration_api_keys import IntegrationApiKeys
from transbank.common.integration_type import IntegrationType
from transbank.error.transbank_error import TransbankError
from catalogo.models import Actividad, Horario
from .models import Carrito, ItemCarrito, Inscripcion, Pago

def _carrito_del_usuario(request):
    carrito, _ = Carrito.objects.get_or_create(usuario=request.user.perfil)
    return carrito

def _item_del_usuario(request, item_id):
    return get_object_or_404(ItemCarrito, id=item_id, carrito__usuario=request.user.perfil)

def _webpay():
    # ambiente de integracion de Transbank: es de prueba, no se cobra dinero real
    return Transaction(WebpayOptions(IntegrationCommerceCodes.WEBPAY_PLUS,
                       IntegrationApiKeys.WEBPAY, IntegrationType.TEST))

def _actividad_sin_cupos(compra):
    # una actividad puede estar varias veces (con distintos horarios),
    # por eso se suman todas las personas de cada actividad antes de revisar los cupos
    personas = {}
    for c in compra:
        personas[c['actividad']] = personas.get(c['actividad'], 0) + c['cantidad']
    for actividad_id, cantidad in personas.items():
        actividad = Actividad.objects.get(pk=actividad_id)
        if cantidad > actividad.cupo_maximo:
            return actividad
    return None

def _confirmar_compra(perfil, compra, codigo):
    # crea las inscripciones y los pagos, y descuenta los cupos
    for c in compra:
        actividad = Actividad.objects.get(pk=c['actividad'])
        horario = Horario.objects.filter(pk=c['horario']).first()
        inscripcion = Inscripcion.objects.create(
            turista=perfil, actividad=actividad, horario=horario,
            cantidad=c['cantidad'], estado='Confirmada',
        )
        Pago.objects.create(inscripcion=inscripcion, monto=c['monto'], estado='Aprobado', codigo_transaccion=codigo)
        actividad.cupo_maximo -= c['cantidad']
        actividad.save()

def _pago_aprobado(request, perfil, codigo):
    pagos = Pago.objects.filter(codigo_transaccion=codigo, inscripcion__turista=perfil)
    total = 0
    for p in pagos:
        total += p.monto
    return render(request, 'carrito/resultado_pago.html', {
        'aprobado': True, 'pagos': pagos, 'total': total, 'codigo': codigo,
    })

def _pago_rechazado(request, motivo=''):
    return render(request, 'carrito/resultado_pago.html', {'aprobado': False, 'motivo': motivo})

@login_required
def ver_carrito(request):
    carrito = _carrito_del_usuario(request)
    return render(request, 'carrito/ver_carrito.html', {
        'items': carrito.items.all(),
        'total': carrito.total(),
    })

@login_required
def mis_inscripciones(request):
    
    inscripciones = Inscripcion.objects.filter(turista=request.user.perfil).order_by('-id')
    total = 0
    for i in inscripciones:
        total += i.pago.monto
    return render(request, 'carrito/mis_inscripciones.html', {
        'inscripciones': inscripciones,
        'total': total,
        'hoy': date.today(),
    })

@login_required
def agregar_carrito(request, id):
    if request.user.perfil.rol.nombre != 'Turista':
        return redirect('lista-actividades')

    actividad = get_object_or_404(Actividad, pk=id)
    if actividad.cupo_maximo <= 0:
        messages.error(request, 'No hay cupos')
        return redirect('lista-actividades')

    # horario elegido por el turista (si la actividad tiene horarios)
    horario = actividad.horarios.filter(pk=request.POST.get('horario') or 0).first()
    if actividad.horarios.exists() and horario is None:
        messages.error(request, 'Elige un horario para la actividad')
        return redirect('detalle-actividad', actividad.id)

    carrito = _carrito_del_usuario(request)
    item, creado = ItemCarrito.objects.get_or_create(carrito=carrito, actividad=actividad, horario=horario)

    if not creado:
        if item.cantidad < actividad.cupo_maximo:
            item.cantidad += 1
            item.save()
        else:
            messages.error(request, 'No quedan cupos')

    return redirect('ver-carrito')

@login_required
def incrementar_item(request, id):
    item = _item_del_usuario(request, id)
    if item.cantidad < item.actividad.cupo_maximo:
        item.cantidad += 1
        item.save()
    return redirect('ver-carrito')

@login_required
def disminuir_item(request, id):
    item = _item_del_usuario(request, id)
    if item.cantidad > 1:
        item.cantidad -= 1
        item.save()
    return redirect('ver-carrito')

@login_required
def eliminar_item(request, id):
    item = _item_del_usuario(request, id)
    item.delete()
    return redirect('ver-carrito')

@login_required
def pagar(request):
    carrito = _carrito_del_usuario(request)
    items = list(carrito.items.all())
    if not items:
        return redirect('ver-carrito')
    total = carrito.total()

    if request.method == 'POST':
        # lo que se va a comprar (se guarda en la sesion mientras el turista paga en Webpay)
        compra = []
        for item in items:
            compra.append({
                'item': item.id, 'actividad': item.actividad_id, 'horario': item.horario_id,
                'cantidad': item.cantidad, 'monto': item.sub_total(),
            })

        sin_cupos = _actividad_sin_cupos(compra)
        if sin_cupos:
            messages.error(request, f'No quedan cupos suficientes en {sin_cupos}')
            return redirect('ver-carrito')

        # actividades gratis: no pasan por Webpay (no acepta montos en 0)
        if total == 0:
            codigo = 'GRATIS-' + uuid.uuid4().hex[:8]
            _confirmar_compra(request.user.perfil, compra, codigo)
            carrito.items.all().delete()
            return _pago_aprobado(request, request.user.perfil, codigo)

        orden = uuid.uuid4().hex[:26]
        request.session[orden] = compra
        try:
            respuesta = _webpay().create(orden, str(request.user.id), total,
                                         request.build_absolute_uri(reverse('retorno-pago')))
        except TransbankError:
            messages.error(request, 'No se pudo conectar con Webpay. Intenta nuevamente.')
            return redirect('pagar')
        # Webpay pide que el token se envie por POST: la plantilla lo hace sola
        return render(request, 'carrito/ir_a_webpay.html', {'url': respuesta['url'], 'token': respuesta['token']})

    return render(request, 'carrito/pagar.html', {'items': items, 'total': total})

@csrf_exempt
def retorno_pago(request):
    # Webpay vuelve aqui despues de pagar (o si el turista anula el pago)
    datos = request.POST or request.GET
    token = datos.get('token_ws')
    if not token or 'TBK_TOKEN' in datos or not request.user.is_authenticated:
        return _pago_rechazado(request)

    perfil = request.user.perfil
    try:
        orden = _webpay().status(token)['buy_order']
    except TransbankError:
        return _pago_rechazado(request)

    compra = request.session.get(orden)
    if not compra:
        # el turista recargo la pagina de un pago ya registrado
        if Pago.objects.filter(codigo_transaccion=orden, inscripcion__turista=perfil).exists():
            return _pago_aprobado(request, perfil, orden)
        return _pago_rechazado(request)

    with transaction.atomic():
        # se revisan los cupos otra vez: si alguien compro mientras tanto, no se cobra
        sin_cupos = _actividad_sin_cupos(compra)
        if sin_cupos:
            del request.session[orden]
            return _pago_rechazado(request, f'Se agotaron los cupos de {sin_cupos}.')

        try:
            respuesta = _webpay().commit(token)
        except TransbankError:
            return _pago_rechazado(request)
        if respuesta['status'] != 'AUTHORIZED' or respuesta['response_code'] != 0:
            del request.session[orden]
            return _pago_rechazado(request)

        _confirmar_compra(perfil, compra, orden)
        ids = [c['item'] for c in compra]
        ItemCarrito.objects.filter(id__in=ids, carrito__usuario=perfil).delete()

    del request.session[orden]
    return _pago_aprobado(request, perfil, orden)
