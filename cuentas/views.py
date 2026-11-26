from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, render, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST

from material.models import Material
from material.reputacion import estadisticas, medallas
from . import monedas
from .forms import RegistroForm, UsuarioForm, PerfilForm
from .models import Perfil
from .planes import (
    PRECIO_PREMIUM, descargas_usadas_hoy, filas_comparacion, formato_bytes,
    obtener_plan, uso_almacenamiento,
)

from .colores import COLOR_PREDETERMINADO, colores_permitidos, grupos_para

def registro(request):
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            return redirect('home')
    else:
        form = RegistroForm()
    return render(request, 'cuentas/registro.html', {'form': form})


def perfil(request, username):
    usuario = get_object_or_404(get_user_model(), username=username)
    stats = estadisticas(usuario)

    return render(request, 'cuentas/perfil.html', {
        'usuario': usuario,
        'datos': Perfil.objects.filter(usuario=usuario).first(),
        'es_propio': request.user == usuario,
        'stats': stats,
        'medallas': medallas(stats),
        'materiales': Material.objects.visibles_para(request.user).filter(autor=usuario).select_related('materia'),
        'colecciones': usuario.colecciones.filter(publica=True).annotate(total=Count('materiales')),
    })

@login_required
def editar_perfil(request):
    perfil_usuario, _ = Perfil.objects.get_or_create(usuario=request.user)
    usuario = get_user_model().objects.get(pk=request.user.pk)
    es_premium = perfil_usuario.es_premium

    if request.method == 'POST':
        form_usuario = UsuarioForm(request.POST, instance=usuario)
        form_perfil = PerfilForm(request.POST, instance=perfil_usuario, es_premium=es_premium)
        usuario_valido = form_usuario.is_valid()
        perfil_valido = form_perfil.is_valid()
        if usuario_valido and perfil_valido:
            usuario = form_usuario.save()
            form_perfil.save()
            messages.success(request, 'Perfil actualizado.')
            return redirect('perfil', username=usuario.username)
    else:
        form_usuario = UsuarioForm(instance=usuario)
        form_perfil = PerfilForm(instance=perfil_usuario, es_premium=es_premium)

    seleccionado = (form_perfil['color'].value() or '').upper()
    if seleccionado not in colores_permitidos(es_premium):
        seleccionado = COLOR_PREDETERMINADO

    return render(request, 'cuentas/editar_perfil.html', {
        'form_usuario': form_usuario,
        'form_perfil': form_perfil,
        'grupos': grupos_para(es_premium),
        'color_seleccionado': seleccionado,
    })


def planes(request):
    costo = monedas.COSTO_PREMIUM_30_DIAS
    contexto = {
        'filas': filas_comparacion(),
        'precio_texto': f'{PRECIO_PREMIUM:,}'.replace(',', '.') if PRECIO_PREMIUM else None,
        'pagos_simulados': settings.PAGOS_SIMULADOS,
        'costo_premium': costo,
        'monedas_por_material': monedas.MONEDAS_POR_MATERIAL,
        'max_premios_por_dia': monedas.MAX_PREMIOS_POR_DIA,
    }
    if request.user.is_authenticated:
        plan = obtener_plan(request.user)
        usado = uso_almacenamiento(request.user)
        limite = plan['almacenamiento_bytes']
        saldo = monedas.saldo(request.user)
        contexto.update({
            'perfil': Perfil.objects.filter(usuario=request.user).first(),
            'uso_texto': formato_bytes(usado),
            'limite_texto': formato_bytes(limite),
            'porcentaje': min(100, round(usado * 100 / limite)),
            'descargas_hoy': descargas_usadas_hoy(request.user),
            'descargas_limite': plan['descargas_diarias'],
            'saldo': saldo,
            'faltan': max(0, costo - saldo),
            'porcentaje_monedas': min(100, saldo * 100 // costo),
            'movimientos': request.user.movimientos_monedas.all()[:10],
        })
    return render(request, 'cuentas/planes.html', contexto)


@login_required
@require_POST
def activar_premium(request):
    """Suscripción con dinero: por ahora es de prueba y solo funciona con DEBUG activo."""
    if not settings.PAGOS_SIMULADOS:
        messages.error(request, 'Los pagos online todavía no están habilitados. Mientras tanto podés conseguir Premium con monedas.')
        return redirect('planes')

    perfil_usuario, _ = Perfil.objects.get_or_create(usuario=request.user)
    base = perfil_usuario.premium_hasta if perfil_usuario.es_premium else timezone.now()
    perfil_usuario.premium_hasta = base + timedelta(days=30)
    perfil_usuario.save(update_fields=['premium_hasta'])
    messages.success(request, 'Premium activado por 30 días (modo de prueba, no se cobró dinero).')
    return redirect('planes')


@login_required
@require_POST
def canjear_premium(request):
    if monedas.canjear_premium(request.user):
        messages.success(
            request, f'Canjeaste {monedas.COSTO_PREMIUM_30_DIAS} monedas por 30 días de Premium. ⭐'
        )
    else:
        faltan = monedas.COSTO_PREMIUM_30_DIAS - monedas.saldo(request.user)
        messages.error(request, f'Todavía no te alcanzan las monedas: te faltan {faltan}.')
    return redirect('planes')