from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.exceptions import ValidationError

from inicio.forms import BootstrapMixin
from .colores import colores_permitidos
from .models import Perfil
from .planes import PLANES

User = get_user_model()


class EmailUnicoMixin:
    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError('Ya existe una cuenta con ese Gmail.')
        return email


class RegistroForm(EmailUnicoMixin, BootstrapMixin, UserCreationForm):
    email = forms.EmailField(label='Gmail', required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')
        labels = {'username': 'Nombre de usuario'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].label = 'Contraseña'
        self.fields['password2'].label = 'Repetir contraseña'


class LoginForm(BootstrapMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Nombre de usuario o Gmail'
        self.fields['password'].label = 'Contraseña'


class UsuarioForm(EmailUnicoMixin, BootstrapMixin, forms.ModelForm):
    email = forms.EmailField(label='Gmail', required=True)

    class Meta:
        model = User
        fields = ['first_name', 'username', 'email']
        labels = {'first_name': 'Nombre', 'username': 'Nombre de usuario'}


class PerfilForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Perfil
        fields = ['estudios', 'edad', 'descripcion', 'color']
        labels = {
            'estudios': 'Universidad o carrera',
            'edad': 'Edad',
            'descripcion': 'Descripción',
        }
        help_texts = {
            'edad': 'Solo la ves vos, no se muestra a otros usuarios.',
        }
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 3}),
            'color': forms.HiddenInput,
        }

    def __init__(self, *args, es_premium=False, **kwargs):
        super().__init__(*args, **kwargs)
        plan = PLANES['premium' if es_premium else 'gratis']
        self.max_descripcion = plan['max_descripcion']
        self.colores_permitidos = colores_permitidos(es_premium)
        self.fields['descripcion'].help_text = f'Hasta {self.max_descripcion} caracteres.'

    def clean_descripcion(self):
        texto = self.cleaned_data['descripcion'].strip()
        if len(texto) > self.max_descripcion:
            raise ValidationError(f'La descripción puede tener hasta {self.max_descripcion} caracteres.')
        return texto

    def clean_color(self):
        color = (self.cleaned_data.get('color') or '').strip().upper()
        if color not in self.colores_permitidos:
            raise ValidationError('Elegí uno de los colores disponibles.')
        return color