import random

from django.db.models import Q

from .models import Perfil
from .monedas import saldo
from .planes import plan_de_perfil


def plan(request):
    usuario = getattr(request, 'user', None)
    autenticado = usuario is not None and usuario.is_authenticated
    perfil = Perfil.objects.filter(usuario=usuario).first() if autenticado else None
    plan_actual = plan_de_perfil(perfil)

    contexto = {
        'plan_actual': plan_actual,
        'mostrar_publicidad': plan_actual['publicidad'] and random.random() < 0.3,
        'saldo_monedas': 0,
        'colecciones_menu': [],
        'fondo_hex': perfil.fondo_hex if perfil else '#ffffff',
    }
    if autenticado:
        from material.models import Coleccion
        contexto['saldo_monedas'] = saldo(usuario)
        contexto['colecciones_menu'] = list(
            Coleccion.objects.filter(Q(propietario=usuario) | Q(miembros=usuario)).distinct()[:8]
        )
    return contexto