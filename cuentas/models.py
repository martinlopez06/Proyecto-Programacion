from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from .colores import COLOR_PREDETERMINADO, colores_permitidos


class Perfil(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='perfil')
    estudios = models.CharField('universidad o carrera', max_length=150, blank=True)
    edad = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(13), MaxValueValidator(120)]
    )
    descripcion = models.CharField('descripción', max_length=500, blank=True)
    color = models.CharField(max_length=15, default=COLOR_PREDETERMINADO)
    premium_hasta = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'Perfil de {self.usuario}'

    @property
    def es_premium(self):
        return bool(self.premium_hasta and self.premium_hasta > timezone.now())

    @property
    def fondo_hex(self):
        """Color de fondo de las páginas para este usuario (blanco si el guardado ya no corresponde)."""
        color = (self.color or '').upper()
        if color in colores_permitidos(self.es_premium):
            return color
        return COLOR_PREDETERMINADO


class MovimientoMonedas(models.Model):
    PUBLICACION = 'publicacion'
    CANJE = 'canje'
    MOTIVOS = [
        (PUBLICACION, 'Publicación de material'),
        (CANJE, 'Canje por Premium'),
    ]

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='movimientos_monedas')
    cantidad = models.IntegerField(help_text='Positivo si gana monedas, negativo si las gasta.')
    motivo = models.CharField(max_length=20, choices=MOTIVOS)
    descripcion = models.CharField(max_length=100, blank=True)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-fecha']
        verbose_name_plural = 'movimientos de monedas'

    def __str__(self):
        return f'{self.usuario}: {self.cantidad:+d} ({self.get_motivo_display()})'