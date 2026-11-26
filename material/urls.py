from django.urls import path
from . import views

urlpatterns = [
    path('', views.lista, name='material_lista'),
    path('subir/', views.subir, name='material_subir'),
    path('<int:pk>/', views.detalle, name='material_detalle'),
    path('<int:pk>/archivo/', views.material_archivo, name='material_archivo'),
    path('<int:pk>/editar/', views.editar, name='material_editar'),
    path('<int:pk>/eliminar/', views.eliminar, name='material_eliminar'),
    path('<int:pk>/reportar/', views.reportar, name='material_reportar'),
    path('<int:pk>/valorar/', views.valorar, name='material_valorar'),
    path('<int:pk>/comentar/', views.comentar, name='material_comentar'),
    path('<int:pk>/guardar/', views.guardar_en_coleccion, name='material_guardar'),
    path('comentarios/<int:pk>/like/', views.like_comentario, name='comentario_like'),
    path('colecciones/', views.mis_colecciones, name='colecciones'),
    path('colecciones/publicas/', views.colecciones_publicas, name='colecciones_publicas'),
    path('colecciones/unirse/', views.unirse_coleccion, name='coleccion_unirse'),
    path('colecciones/unirse/<str:codigo>/', views.unirse_coleccion, name='coleccion_unirse_codigo'),
    path('colecciones/<int:pk>/', views.coleccion_detalle, name='coleccion_detalle'),
    path('colecciones/<int:pk>/visibilidad/', views.coleccion_visibilidad, name='coleccion_visibilidad'),
    path('colecciones/<int:pk>/nuevo-codigo/', views.coleccion_nuevo_codigo, name='coleccion_nuevo_codigo'),
    path('colecciones/<int:pk>/salir/', views.coleccion_salir, name='coleccion_salir'),
    path('colecciones/<int:pk>/eliminar/', views.coleccion_eliminar, name='coleccion_eliminar'),
    path('colecciones/<int:pk>/quitar/<int:material_pk>/', views.coleccion_quitar, name='coleccion_quitar'),
]