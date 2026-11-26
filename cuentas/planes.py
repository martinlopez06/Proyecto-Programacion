from django.db.models import Sum
from django.utils import timezone

from .models import Perfil

GB = 1024 ** 3

# Definí el precio mensual cuando lo tengas (por ejemplo 2500). Mientras sea None, se muestra "a definir".
PRECIO_PREMIUM = 5000

PLANES = {
    'gratis': {
        'clave': 'gratis',
        'nombre': 'Gratis',
        'almacenamiento_bytes': 10 * GB,
        'max_colecciones': 5,
        'max_materiales_por_coleccion': 20,
        'herramientas_avanzadas': False,
        'max_descripcion': 150,
        'personalizar_perfil': False,
        'max_miembros': 5,
        'renovar_codigo': False,
        'publicidad': True,
        'descargas_diarias': 3,
    },
    'premium': {
        'clave': 'premium',
        'nombre': 'Premium',
        'almacenamiento_bytes': 100 * GB,
        'max_colecciones': 50,
        'max_materiales_por_coleccion': 500,
        'herramientas_avanzadas': True,
        'max_descripcion': 500,
        'personalizar_perfil': True,
        'max_miembros': 100,
        'renovar_codigo': True,
        'publicidad': False,
        'descargas_diarias': None,  # sin límite
    },
}

def plan_de_perfil(perfil):
    if perfil is not None and perfil.es_premium:
        return PLANES['premium']
    return PLANES['gratis']


def obtener_plan(usuario):
    if usuario is not None and usuario.is_authenticated:
        return plan_de_perfil(Perfil.objects.filter(usuario=usuario).first())
    return PLANES['gratis']

def uso_almacenamiento(usuario, excluir_pk=None):
    from material.models import Material
    materiales = Material.objects.filter(autor=usuario)
    if excluir_pk:
        materiales = materiales.exclude(pk=excluir_pk)
    return materiales.aggregate(total=Sum('tamanio'))['total'] or 0


def descargas_usadas_hoy(usuario):
    from material.models import Descarga
    return Descarga.objects.filter(usuario=usuario, fecha__date=timezone.localdate()).count()


def formato_bytes(cantidad):
    valor = float(cantidad)
    for unidad in ('B', 'KB', 'MB'):
        if valor < 1024:
            return f'{valor:.0f} {unidad}' if unidad == 'B' else f'{valor:.1f} {unidad}'
        valor /= 1024
    return f'{valor:.1f}'.rstrip('0').rstrip('.') + ' GB'


def filas_comparacion():
    g, p = PLANES['gratis'], PLANES['premium']
    return [
        ('Espacio de almacenamiento',
         formato_bytes(g['almacenamiento_bytes']), formato_bytes(p['almacenamiento_bytes'])),
        ('Colecciones',
         f"Hasta {g['max_colecciones']}, con {g['max_materiales_por_coleccion']} materiales cada una",
         f"Hasta {p['max_colecciones']}, con {p['max_materiales_por_coleccion']} materiales cada una"),
        ('Herramientas de organización',
         'Básicas', 'Avanzadas: buscar y ordenar dentro de tus colecciones'),
        ('Personalización del perfil',
         f"Color de fondo (colores básicos) y descripción de hasta {g['max_descripcion']} caracteres",
         f"Color de fondo con toda la paleta, descripción de hasta {p['max_descripcion']} caracteres e insignia Premium"),
        ('Compartir contenido',
         f"Hasta {g['max_miembros']} miembros por colección",
         f"Hasta {p['max_miembros']} miembros por colección y código de invitación renovable"),
        ('Publicidad', 'De vez en cuando', 'Sin publicidad'),
        ('Descargas', f"{g['descargas_diarias']} por día", 'Sin límite'),
    ]