from django.contrib.auth import get_user_model
from django.db.models import Avg, Count
from django.shortcuts import render

from material.models import Material


def home(request):
    base = Material.objects.filter(privado=False).select_related('materia__carrera', 'autor').annotate(
        promedio=Avg('valoraciones__puntaje'),
        cantidad_valoraciones=Count('valoraciones', distinct=True),
    )
    destacados = base.filter(cantidad_valoraciones__gt=0).order_by(
        '-promedio', '-cantidad_valoraciones', '-fecha_subida'
    )[:6]
    recientes = base.order_by('-fecha_subida')[:6]

    return render(request, 'inicio/home.html', {
        'destacados': destacados,
        'recientes': recientes,
        'total_materiales': Material.objects.filter(privado=False).count(),
        'total_usuarios': get_user_model().objects.count(),
    })