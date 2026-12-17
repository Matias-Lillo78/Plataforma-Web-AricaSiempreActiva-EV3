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
from catalogo.models import Actividad
from .models import Carrito, ItemCarrito, Inscripcion, Pago

def _carrito_del_usuario(request):
    carrito, _ = Carrito.objects.get_or_create(usuario=request.user.perfil)
    return carrito

def _item_del_usuario(request, item_id):
    return get_object_or_404(ItemCarrito, id=item_id, carrito__usuario=request.user.perfil)

def _webpay():
    return Transaction(WebpayOptions(IntegrationCommerceCodes.WEBPAY_PLUS,
                       IntegrationApiKeys.WEBPAY, IntegrationType.TEST))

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

    carrito = _carrito_del_usuario(request)
    item, creado = ItemCarrito.objects.get_or_create(carrito=carrito, actividad=actividad)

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
        for item in items:
            if item.cantidad > item.actividad.cupo_maximo:
                messages.error(request, f'No quedan cupos suficientes en {item.actividad}')
                return redirect('ver-carrito')

        orden = uuid.uuid4().hex[:26]
        request.session[orden] = [[i.actividad_id, i.cantidad, i.sub_total()] for i in items]
        r = _webpay().create(orden, str(request.user.id), total,
                             request.build_absolute_uri(reverse('retorno-pago')))
        return redirect(f"{r['url']}?token_ws={r['token']}")

    return render(request, 'carrito/pagar.html', {'items': items, 'total': total})

def _aprobado(request, items, total, codigo):
    return render(request, 'carrito/resultado_pago.html', {
        'aprobado': True, 'items': items, 'total': total, 'codigo': codigo})

@csrf_exempt
def retorno_pago(request):
    datos = request.POST or request.GET
    fallo = lambda: render(request, 'carrito/resultado_pago.html', {'aprobado': False})
    token = datos.get('token_ws')
    if not token or 'TBK_TOKEN' in datos or not request.user.is_authenticated:
        return fallo()

    orden = _webpay().status(token)['buy_order']
    perfil = request.user.perfil
    compra = request.session.get(orden)

    if not compra:  # recarga de una compra ya registrada
        pagos = Pago.objects.filter(codigo_transaccion=orden, inscripcion__turista=perfil)
        if not pagos:
            return fallo()
        items = [ItemCarrito(actividad=p.inscripcion.actividad,
                             cantidad=p.inscripcion.cantidad) for p in pagos]
        return _aprobado(request, items, sum(p.monto for p in pagos), orden)

    with transaction.atomic():
        items = []
        for act_id, cant, monto in compra:
            act = Actividad.objects.select_for_update().get(pk=act_id)
            if cant > act.cupo_maximo:
                return fallo()  # sin commit no se cobra
            items.append((ItemCarrito(actividad=act, cantidad=cant), monto))

        r = _webpay().commit(token)
        if r['status'] != 'AUTHORIZED' or r['response_code'] != 0:
            return fallo()

        for item, monto in items:
            ins = Inscripcion.objects.create(turista=perfil, actividad=item.actividad,
                                             cantidad=item.cantidad, estado='Confirmada')
            Pago.objects.create(inscripcion=ins, monto=monto, estado='Aprobado',
                                codigo_transaccion=orden)
            item.actividad.cupo_maximo -= item.cantidad
            item.actividad.save()
        ItemCarrito.objects.filter(carrito__usuario=perfil,
                                   actividad_id__in=[c[0] for c in compra]).delete()

    del request.session[orden]
    return _aprobado(request, [i for i, _ in items], r['amount'], orden)