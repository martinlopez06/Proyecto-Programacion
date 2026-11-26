from django.contrib import admin
from .models import Perfil, MovimientoMonedas


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'estudios', 'premium_hasta')
    search_fields = ('usuario__username', 'usuario__email')


@admin.register(MovimientoMonedas)
class MovimientoMonedasAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'cantidad', 'motivo', 'descripcion', 'fecha')
    list_filter = ('motivo',)
    search_fields = ('usuario__username',)