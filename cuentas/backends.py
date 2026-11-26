from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class UsuarioOCorreoBackend(ModelBackend):
    """Permite iniciar sesión con el nombre de usuario o con el correo."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        Usuario = get_user_model()
        if username is None:
            username = kwargs.get(Usuario.USERNAME_FIELD)
        username = (username or '').strip()
        if not username or password is None:
            return None

        usuario = Usuario.objects.filter(username=username).first()
        if usuario is None:
            usuario = Usuario.objects.filter(email__iexact=username).order_by('pk').first()

        if usuario is None:
            Usuario().set_password(password)  # evita diferencias de tiempo de respuesta
            return None
        if usuario.check_password(password) and self.user_can_authenticate(usuario):
            return usuario
        return None