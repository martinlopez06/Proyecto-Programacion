from django.contrib import admin
from .models import (
    Universidad, Carrera, Materia, Material, Valoracion, Comentario, Coleccion, Reporte, Descarga,
)

admin.site.register(Universidad)
admin.site.register(Carrera)
admin.site.register(Materia)
admin.site.register(Material)
admin.site.register(Valoracion)
admin.site.register(Comentario)
admin.site.register(Coleccion)
admin.site.register(Descarga)


@admin.register(Reporte)
class ReporteAdmin(admin.ModelAdmin):
    list_display = ('material', 'motivo', 'usuario', 'fecha', 'resuelto')
    list_filter = ('resuelto', 'motivo')
    actions = ['marcar_resuelto']

    @admin.action(description='Marcar como resueltos')
    def marcar_resuelto(self, request, queryset):
        queryset.update(resuelto=True)