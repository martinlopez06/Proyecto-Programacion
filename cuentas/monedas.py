from datetime import timedelta

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from .models import MovimientoMonedas, Perfil

MONEDAS_POR_MATERIAL = 10
MAX_PREMIOS_POR_DIA = 3
COSTO_PREMIUM_30_DIAS = 500


def saldo(usuario):
    return MovimientoMonedas.objects.filter(usuario=usuario).aggregate(total=Sum('cantidad'))['total'] or 0


def premiar_publicacion(usuario, material):
    """Da monedas por publicar un material público. Devuelve True si las dio."""
    if material.privado or material.monedas_otorgadas:
        return False

    premios_hoy = MovimientoMonedas.objects.filter(
        usuario=usuario,
        motivo=MovimientoMonedas.PUBLICACION,
        fecha__date=timezone.localdate(),
    ).count()
    if premios_hoy >= MAX_PREMIOS_POR_DIA:
        return False

    MovimientoMonedas.objects.create(
        usuario=usuario,
        cantidad=MONEDAS_POR_MATERIAL,
        motivo=MovimientoMonedas.PUBLICACION,
        descripcion=material.titulo[:100],
    )
    material.monedas_otorgadas = True
    material.save(update_fields=['monedas_otorgadas'])
    return True


def canjear_premium(usuario):
    """Cambia monedas por 30 días de Premium. Devuelve True si pudo."""
    with transaction.atomic():
        perfil, _ = Perfil.objects.select_for_update().get_or_create(usuario=usuario)
        if saldo(usuario) < COSTO_PREMIUM_30_DIAS:
            return False

        MovimientoMonedas.objects.create(
            usuario=usuario,
            cantidad=-COSTO_PREMIUM_30_DIAS,
            motivo=MovimientoMonedas.CANJE,
            descripcion='Premium por 30 días',
        )
        base = perfil.premium_hasta if perfil.es_premium else timezone.now()
        perfil.premium_hasta = base + timedelta(days=30)
        perfil.save(update_fields=['premium_hasta'])
    return True