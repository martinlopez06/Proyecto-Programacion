import os

from django.core.exceptions import ValidationError

TAMANIO_MAXIMO_MB = 20

EXTENSIONES_PERMITIDAS = {
    '.pdf', '.doc', '.docx', '.odt', '.ppt', '.pptx', '.odp',
    '.xls', '.xlsx', '.ods', '.txt', '.csv', '.md',
    '.jpg', '.jpeg', '.png', '.gif', '.webp',
}


def validar_archivo(archivo):
    extension = os.path.splitext(archivo.name)[1].lower()
    if extension not in EXTENSIONES_PERMITIDAS:
        permitidas = ', '.join(sorted(EXTENSIONES_PERMITIDAS))
        raise ValidationError(
            f'El formato «{extension or "sin extensión"}» no está permitido. Formatos válidos: {permitidas}.'
        )

    try:
        tamanio = archivo.size
    except OSError:
        return
    if tamanio > TAMANIO_MAXIMO_MB * 1024 * 1024:
        raise ValidationError(
            f'El archivo pesa {tamanio / 1024 / 1024:.1f} MB y el máximo es {TAMANIO_MAXIMO_MB} MB.'
        )