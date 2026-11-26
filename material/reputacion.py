from django.db.models import Avg, Count

from .models import Material, Valoracion, Comentario, Coleccion

PUNTOS_POR_MATERIAL = 10
PUNTOS_POR_VALORACION = 2
PUNTOS_EXTRA_VALORACION_ALTA = 3  # valoraciones de 4 o 5 estrellas
PUNTOS_POR_LIKE = 1

NIVELES = [
    (300, 'Referente'),
    (100, 'Experto'),
    (20, 'Aportante'),
    (0, 'Novato'),
]


def estadisticas(usuario):
    valoraciones = Valoracion.objects.filter(material__autor=usuario)
    promedio = valoraciones.aggregate(promedio=Avg('puntaje'))['promedio']

    stats = {
        'materiales': Material.objects.filter(autor=usuario, privado=False).count(),
        'valoraciones': valoraciones.count(),
        'valoraciones_altas': valoraciones.filter(puntaje__gte=4).count(),
        'promedio': promedio,
        'likes': Comentario.likes.through.objects.filter(comentario__autor=usuario).count(),
        'curador': (
            Coleccion.objects.filter(propietario=usuario, publica=True)
            .annotate(total=Count('materiales'))
            .filter(total__gte=3)
            .exists()
        ),
    }
    stats['puntos'] = (
        stats['materiales'] * PUNTOS_POR_MATERIAL
        + stats['valoraciones'] * PUNTOS_POR_VALORACION
        + stats['valoraciones_altas'] * PUNTOS_EXTRA_VALORACION_ALTA
        + stats['likes'] * PUNTOS_POR_LIKE
    )
    stats['nivel'] = next(nombre for minimo, nombre in NIVELES if stats['puntos'] >= minimo)
    return stats


def medallas(stats):
    promedio = stats['promedio'] or 0
    definiciones = [
        ('🌱', 'Primer aporte', 'Subir tu primer material', stats['materiales'] >= 1),
        ('📚', 'Colaborador', 'Subir 5 materiales', stats['materiales'] >= 5),
        ('🏅', 'Colaborador Destacado', 'Subir 15 materiales', stats['materiales'] >= 15),
        ('⭐', 'Bien valorado', 'Promedio de 4 o más con al menos 3 valoraciones',
         stats['valoraciones'] >= 3 and promedio >= 4),
        ('🎓', 'Tutor', 'Promedio de 4,5 o más con al menos 10 valoraciones',
         stats['valoraciones'] >= 10 and promedio >= 4.5),
        ('💬', 'Voz de la comunidad', 'Recibir 10 likes en tus comentarios', stats['likes'] >= 10),
        ('🗂️', 'Curador', 'Tener una colección pública con al menos 3 materiales', stats['curador']),
    ]
    return [
        {'emoji': emoji, 'nombre': nombre, 'descripcion': descripcion, 'obtenida': bool(obtenida)}
        for emoji, nombre, descripcion, obtenida in definiciones
    ]