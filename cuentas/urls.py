from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import LoginForm

urlpatterns = [
    path('registro/', views.registro, name='registro'),
    path('login/', auth_views.LoginView.as_view(
        template_name='cuentas/login.html',
        authentication_form=LoginForm,
    ), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('mi-perfil/', views.editar_perfil, name='editar_perfil'),
    path('planes/', views.planes, name='planes'),
    path('planes/activar-premium/', views.activar_premium, name='activar_premium'),
    path('planes/canjear-premium/', views.canjear_premium, name='canjear_premium'),
    path('perfil/<str:username>/', views.perfil, name='perfil'),
]