from django import forms
from django.core.exceptions import ValidationError
from django.db.models.fields.files import FieldFile

from cuentas.planes import formato_bytes, obtener_plan, uso_almacenamiento
from inicio.forms import BootstrapMixin
from .models import Material, Comentario, Coleccion, Reporte
from .validators import EXTENSIONES_PERMITIDAS, TAMANIO_MAXIMO_MB


class MaterialForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Material
        fields = ['materia', 'titulo', 'tipo', 'anio', 'descripcion', 'archivo', 'privado']
        labels = {'privado': 'Material privado (solo vos podés verlo)'}
        help_texts = {
            'archivo': (
                f'Formatos permitidos: {", ".join(sorted(EXTENSIONES_PERMITIDAS))}. '
                f'Máximo {TAMANIO_MAXIMO_MB} MB.'
            ),
        }
        widgets = {'archivo': forms.FileInput}

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = usuario
        self.fields['materia'].empty_label = 'Elegí una materia'
        self.fields['archivo'].widget.attrs['accept'] = ','.join(sorted(EXTENSIONES_PERMITIDAS))
        if self.instance.pk:
            self.fields['archivo'].help_text += ' Si no elegís un archivo nuevo, se conserva el actual.'

    def clean_archivo(self):
        archivo = self.cleaned_data.get('archivo')
        if not archivo or isinstance(archivo, FieldFile) or self.usuario is None:
            return archivo

        plan = obtener_plan(self.usuario)
        usado = uso_almacenamiento(self.usuario, excluir_pk=self.instance.pk)
        limite = plan['almacenamiento_bytes']
        if usado + archivo.size > limite:
            mensaje = f'No te alcanza el espacio: usás {formato_bytes(usado)} de {formato_bytes(limite)}.'
            if plan['clave'] == 'gratis':
                mensaje += ' Con Premium tenés 100 GB.'
            raise ValidationError(mensaje)
        return archivo


class ComentarioForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Comentario
        fields = ['texto']
        labels = {'texto': 'Tu comentario'}
        widgets = {'texto': forms.Textarea(attrs={'rows': 3})}


class ColeccionForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Coleccion
        fields = ['nombre', 'descripcion', 'publica']
        labels = {
            'nombre': 'Nombre',
            'descripcion': 'Descripción (opcional)',
            'publica': 'Colección pública (visible para todos y se puede compartir con un enlace)',
        }


class ReporteForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Reporte
        fields = ['motivo', 'detalle']
        labels = {'motivo': 'Motivo', 'detalle': 'Detalles (opcional)'}
        widgets = {'detalle': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['motivo'].choices = [('', 'Elegí un motivo')] + list(Reporte.MOTIVOS)