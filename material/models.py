import os
import secrets

from django.conf import settings
from django.db import models
from django.db.models import Q

from .validators import validar_archivo

ALFABETO_CODIGO = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'


def generar_codigo():
    while True:
        codigo = ''.join(secrets.choice(ALFABETO_CODIGO) for _ in range(8))
        if not Coleccion.objects.filter(codigo=codigo).exists():
            return codigo


class Universidad(models.Model):
    nombre = models.CharField(max_length=150, unique=True)

    class Meta:
        verbose_name_plural = 'universidades'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Carrera(models.Model):
    universidad = models.ForeignKey(Universidad, on_delete=models.CASCADE, related_name='carreras')
    nombre = models.CharField(max_length=150)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return f'{self.nombre} ({self.universidad})'


class Materia(models.Model):
    carrera = models.ForeignKey(Carrera, on_delete=models.CASCADE, related_name='materias')
    nombre = models.CharField(max_length=150)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class MaterialQuerySet(models.QuerySet):
    def visibles_para(self, usuario):
        """Materiales públicos, más los privados si el usuario es su autor."""
        if usuario.is_authenticated:
            return self.filter(Q(privado=False) | Q(autor=usuario))
        return self.filter(privado=False)


class Material(models.Model):
    TIPOS = [
        ('resumen', 'Resumen'),
        ('apunte', 'Apunte'),
        ('parcial', 'Modelo de parcial'),
        ('ejercicios', 'Ejercicios'),
        ('guia', 'Guía práctica'),
        ('presentacion', 'Presentación'),
        ('otro', 'Otro'),
    ]

    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='materiales')
    materia = models.ForeignKey(Materia, on_delete=models.CASCADE, related_name='materiales')
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    anio = models.PositiveSmallIntegerField('año', null=True, blank=True)
    tipo = models.CharField(max_length=20, choices=TIPOS, default='apunte')
    archivo = models.FileField(upload_to='materiales/%Y/%m/', validators=[validar_archivo])
    tamanio = models.PositiveBigIntegerField(default=0, editable=False)
    privado = models.BooleanField('privado', default=False)
    monedas_otorgadas = models.BooleanField(default=False, editable=False)
    fecha_subida = models.DateTimeField(auto_now_add=True)

    objects = MaterialQuerySet.as_manager()

    class Meta:
        verbose_name_plural = 'materiales'
        ordering = ['-fecha_subida']

    def __str__(self):
        return self.titulo

    def save(self, *args, **kwargs):
        if self.archivo:
            try:
                self.tamanio = self.archivo.size
            except (OSError, ValueError):
                pass
        super().save(*args, **kwargs)

    @property
    def extension(self):
        return os.path.splitext(self.archivo.name)[1].lower()

    @property
    def es_imagen(self):
        return self.extension in ('.jpg', '.jpeg', '.png', '.gif', '.webp')

    @property
    def es_pdf(self):
        return self.extension == '.pdf'

    def puede_ver(self, usuario):
        if not self.privado:
            return True
        return usuario.is_authenticated and usuario.pk == self.autor_id


class Valoracion(models.Model):
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='valoraciones')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    puntaje = models.PositiveSmallIntegerField(choices=[(i, i) for i in range(1, 6)])
    fecha = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'valoraciones'
        constraints = [
            models.UniqueConstraint(fields=['material', 'usuario'], name='una_valoracion_por_usuario'),
        ]

    def __str__(self):
        return f'{self.usuario} → {self.material} ({self.puntaje})'


class Comentario(models.Model):
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='comentarios')
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    texto = models.TextField(max_length=1000)
    fecha = models.DateTimeField(auto_now_add=True)
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='comentarios_con_like', blank=True)

    class Meta:
        ordering = ['-fecha']

    def __str__(self):
        return f'{self.autor}: {self.texto[:40]}'


class Coleccion(models.Model):
    propietario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='colecciones')
    nombre = models.CharField(max_length=100)
    descripcion = models.CharField(max_length=300, blank=True)
    publica = models.BooleanField('pública', default=False)
    codigo = models.CharField(max_length=12, blank=True, default='', db_index=True, editable=False)
    miembros = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='colecciones_unidas', blank=True)
    materiales = models.ManyToManyField(Material, related_name='colecciones', blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'colecciones'
        ordering = ['-fecha_creacion']

    def __str__(self):
        return f'{self.nombre} ({self.propietario})'

    def save(self, *args, **kwargs):
        if not self.codigo and kwargs.get('update_fields') is None:
            self.codigo = generar_codigo()
        super().save(*args, **kwargs)

    def asegurar_codigo(self):
        """Las colecciones creadas antes de esta función no tienen código: se les genera acá."""
        if not self.codigo:
            self.codigo = generar_codigo()
            self.save(update_fields=['codigo'])
        return self.codigo


class Reporte(models.Model):
    MOTIVOS = [
        ('inapropiado', 'Contenido inapropiado'),
        ('derechos', 'Infringe derechos de autor'),
        ('error', 'Archivo equivocado, dañado o spam'),
        ('otro', 'Otro motivo'),
    ]

    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='reportes')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reportes_enviados')
    motivo = models.CharField(max_length=20, choices=MOTIVOS)
    detalle = models.TextField(max_length=500, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)
    resuelto = models.BooleanField(default=False)

    class Meta:
        ordering = ['resuelto', '-fecha']
        constraints = [
            models.UniqueConstraint(fields=['material', 'usuario'], name='un_reporte_por_usuario'),
        ]

    def __str__(self):
        return f'{self.get_motivo_display()} - {self.material}'


class Descarga(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='descargas')
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='descargas')
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return f'{self.usuario} descargó {self.material}'