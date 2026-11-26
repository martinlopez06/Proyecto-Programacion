from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('inicio.urls')),
    path('cuentas/', include('cuentas.urls')),
    path('material/', include('material.urls')),
]