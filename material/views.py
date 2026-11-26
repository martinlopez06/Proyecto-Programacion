import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.db.models import Avg, Count, F, Q
from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST

from cuentas.monedas import MONEDAS_POR_MATERIAL, premiar_publicacion
from cuentas.planes import descargas_usadas_hoy, obtener_plan
from .forms import MaterialForm, ComentarioForm, ColeccionForm, ReporteForm
from .models import (
    Material, Materia, Carrera, Universidad, Valoracion, Comentario, Coleccion,
    Reporte, Descarga, generar_codigo,
)
from .previews import generar_vista_previa


def _material_visible(request, pk):
    """Devuelve el material si el usuario puede verlo; si no, da error 404."""
    return get_object_or_404(Material.objects.visibles_para(request.user), pk=pk)


def lista(request):
    materiales = Material.objects.visibles_para(request.user).select_related(
        'materia__carrera__universidad', 'autor'
    ).annotate(
        promedio=Avg('valoraciones__puntaje'),
        cantidad_valoraciones=Count('valoraciones', distinct=True),
    )
    q = request.GET.get('q', '').strip()
    universidad = request.GET.get('universidad', '')
    carrera = request.GET.get('carrera', '')
    materia = request.GET.get('materia', '')
    orden = request.GET.get('orden', 'recientes')

    if q:
        materiales = materiales.filter(
            Q(titulo__icontains=q)
            | Q(descripcion__icontains=q)
            | Q(materia__nombre__icontains=q)
            | Q(materia__carrera__nombre__icontains=q)
        )
    if universidad.isdigit():
        materiales = materiales.filter(materia__carrera__universidad_id=universidad)
    if carrera:
        materiales = materiales.filter(materia__carrera__nombre=carrera)
    if materia:
        materiales = materiales.filter(materia__nombre=materia)

    if orden == 'valorados':
        materiales = materiales.order_by(
            F('promedio').desc(nulls_last=True), '-cantidad_valoraciones', '-fecha_subida'
        )
    else:
        materiales = materiales.order_by('-fecha_subida')

    return render(request, 'material/lista.html', {
        'materiales': materiales,
        'universidades': Universidad.objects.all(),
        'carreras': Carrera.objects.order_by('nombre').values_list('nombre', flat=True).distinct(),
        'materias': Materia.objects.order_by('nombre').values_list('nombre', flat=True).distinct(),
        'q': q,
        'universidad_sel': universidad,
        'carrera_sel': carrera,
        'materia_sel': materia,
        'orden': orden,
    })


@login_required
def subir(request):
    if request.method == 'POST':
        form = MaterialForm(request.POST, request.FILES, usuario=request.user)
        if form.is_valid():
            material = form.save(commit=False)
            material.autor = request.user
            material.save()
            if premiar_publicacion(request.user, material):
                messages.success(request, f'Material publicado. ¡Ganaste {MONEDAS_POR_MATERIAL} monedas! 🪙')
            elif material.privado:
                messages.success(request, 'Material publicado (los privados no dan monedas).')
            else:
                messages.success(request, 'Material publicado. Hoy ya alcanzaste el máximo de monedas por publicaciones.')
            return redirect('material_detalle', pk=material.pk)
    else:
        form = MaterialForm(usuario=request.user)
    return render(request, 'material/subir.html', {'form': form})


@login_required
def editar(request, pk):
    material = get_object_or_404(Material, pk=pk, autor=request.user)
    archivo_anterior = material.archivo.name

    if request.method == 'POST':
        form = MaterialForm(request.POST, request.FILES, instance=material, usuario=request.user)
        if form.is_valid():
            material = form.save()
            if archivo_anterior and archivo_anterior != material.archivo.name:
                material.archivo.storage.delete(archivo_anterior)
            if premiar_publicacion(request.user, material):
                messages.success(request, f'Material actualizado. ¡Ganaste {MONEDAS_POR_MATERIAL} monedas! 🪙')
            else:
                messages.success(request, 'Material actualizado.')
            return redirect('material_detalle', pk=material.pk)
    else:
        form = MaterialForm(instance=material, usuario=request.user)

    return render(request, 'material/subir.html', {
        'form': form,
        'titulo_pagina': 'Editar material',
        'texto_boton': 'Guardar cambios',
    })


@login_required
@require_POST
def eliminar(request, pk):
    material = get_object_or_404(Material, pk=pk, autor=request.user)
    material.archivo.delete(save=False)
    material.delete()
    messages.success(request, 'Material eliminado.')
    return redirect('material_lista')


def material_archivo(request, pk):
    """Entrega el archivo. Descargar requiere cuenta y respeta el límite del plan."""
    material = _material_visible(request, pk)

    if request.GET.get('descargar') == '1':
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if material.autor != request.user:  # los materiales propios no cuentan
            limite = obtener_plan(request.user)['descargas_diarias']
            if limite is not None and descargas_usadas_hoy(request.user) >= limite:
                messages.error(
                    request,
                    f'Llegaste al límite de {limite} descargas por día del plan gratuito. '
                    'Pasate a Premium para descargar sin límites.',
                )
                return redirect('material_detalle', pk=pk)
            Descarga.objects.create(usuario=request.user, material=material)

    return FileResponse(
        material.archivo.open('rb'),
        as_attachment=request.GET.get('descargar') == '1',
        filename=os.path.basename(material.archivo.name),
    )


@login_required
def reportar(request, pk):
    material = _material_visible(request, pk)
    if material.autor == request.user:
        messages.info(request, 'No podés reportar tu propio material.')
        return redirect('material_detalle', pk=pk)
    if Reporte.objects.filter(material=material, usuario=request.user).exists():
        messages.info(request, 'Ya reportaste este material. Lo vamos a revisar.')
        return redirect('material_detalle', pk=pk)

    if request.method == 'POST':
        form = ReporteForm(request.POST)
        if form.is_valid():
            reporte = form.save(commit=False)
            reporte.material = material
            reporte.usuario = request.user
            reporte.save()
            messages.success(request, 'Gracias, recibimos tu reporte. Lo vamos a revisar.')
            return redirect('material_detalle', pk=pk)
    else:
        form = ReporteForm()
    return render(request, 'material/reportar.html', {'form': form, 'material': material})


def detalle(request, pk):
    material = get_object_or_404(
        Material.objects.visibles_para(request.user).select_related(
            'materia__carrera__universidad', 'autor'
        ),
        pk=pk,
    )

    tipo_previa, contenido_previa = None, None
    if not (material.es_imagen or material.es_pdf):
        tipo_previa, contenido_previa = generar_vista_previa(material.archivo)

    resumen = material.valoraciones.aggregate(promedio=Avg('puntaje'), cantidad=Count('id'))
    comentarios = material.comentarios.select_related('autor').annotate(total_likes=Count('likes'))

    mi_puntaje = None
    descargas_restantes = None
    mis_colecciones = []
    colecciones_con_material = set()
    likes_mios = set()
    if request.user.is_authenticated:
        mia = material.valoraciones.filter(usuario=request.user).first()
        mi_puntaje = mia.puntaje if mia else None
        mis_colecciones = request.user.colecciones.all()
        colecciones_con_material = set(
            material.colecciones.filter(propietario=request.user).values_list('id', flat=True)
        )
        likes_mios = set(
            request.user.comentarios_con_like.filter(material=material).values_list('id', flat=True)
        )
        if material.autor != request.user:
            limite = obtener_plan(request.user)['descargas_diarias']
            if limite is not None:
                descargas_restantes = max(0, limite - descargas_usadas_hoy(request.user))

    return render(request, 'material/detalle.html', {
        'material': material,
        'descargas_restantes': descargas_restantes,
        'tipo_previa': tipo_previa,
        'contenido_previa': contenido_previa,
        'promedio': resumen['promedio'],
        'cantidad': resumen['cantidad'],
        'mi_puntaje': mi_puntaje,
        'comentarios': comentarios,
        'form_comentario': ComentarioForm(),
        'mis_colecciones': mis_colecciones,
        'colecciones_con_material': colecciones_con_material,
        'likes_mios': likes_mios,
    })


@login_required
@require_POST
def valorar(request, pk):
    material = _material_visible(request, pk)
    try:
        puntaje = int(request.POST.get('puntaje', ''))
    except ValueError:
        puntaje = 0

    if 1 <= puntaje <= 5 and material.autor != request.user:
        Valoracion.objects.update_or_create(
            material=material,
            usuario=request.user,
            defaults={'puntaje': puntaje},
        )
    return redirect('material_detalle', pk=pk)


@login_required
@require_POST
def comentar(request, pk):
    material = _material_visible(request, pk)
    form = ComentarioForm(request.POST)
    if form.is_valid():
        comentario = form.save(commit=False)
        comentario.material = material
        comentario.autor = request.user
        comentario.save()
    return redirect(reverse('material_detalle', args=[pk]) + '#comentarios')


@login_required
@require_POST
def like_comentario(request, pk):
    comentario = get_object_or_404(Comentario.objects.select_related('material'), pk=pk)
    if not comentario.material.puede_ver(request.user):
        raise Http404
    if comentario.autor != request.user:
        if comentario.likes.filter(pk=request.user.pk).exists():
            comentario.likes.remove(request.user)
        else:
            comentario.likes.add(request.user)
    return redirect(reverse('material_detalle', args=[comentario.material_id]) + '#comentarios')


# ---------- Colecciones ----------

@login_required
def mis_colecciones(request):
    plan = obtener_plan(request.user)
    cantidad = request.user.colecciones.count()

    if request.method == 'POST':
        form = ColeccionForm(request.POST)
        if form.is_valid():
            nombre = form.cleaned_data['nombre']
            if cantidad >= plan['max_colecciones']:
                mensaje = f'Llegaste al máximo de {plan["max_colecciones"]} colecciones de tu plan.'
                if plan['clave'] == 'gratis':
                    mensaje += ' Pasate a Premium para tener más.'
                form.add_error(None, mensaje)
            elif Coleccion.objects.filter(propietario=request.user, nombre__iexact=nombre).exists():
                form.add_error('nombre', 'Ya tenés una colección con ese nombre.')
            else:
                coleccion = form.save(commit=False)
                coleccion.propietario = request.user
                coleccion.save()
                return redirect('coleccion_detalle', pk=coleccion.pk)
    else:
        form = ColeccionForm()

    return render(request, 'material/colecciones.html', {
        'form': form,
        'cantidad': cantidad,
        'colecciones': request.user.colecciones.annotate(total=Count('materiales')),
        'unidas': request.user.colecciones_unidas.select_related('propietario').annotate(total=Count('materiales')),
    })


def colecciones_publicas(request):
    colecciones = (
        Coleccion.objects.filter(publica=True)
        .select_related('propietario')
        .annotate(total=Count('materiales'))
        .order_by('-fecha_creacion')
    )
    return render(request, 'material/colecciones_publicas.html', {'colecciones': colecciones})


@login_required
def unirse_coleccion(request, codigo=None):
    if request.method == 'POST':
        texto = request.POST.get('codigo', '').strip()
        # Acepta el código solo o el enlace completo pegado
        codigo = texto.rstrip('/').split('/')[-1].upper()
        coleccion = None
        if codigo:
            coleccion = Coleccion.objects.filter(codigo=codigo).select_related('propietario').first()
        if coleccion is None:
            messages.error(request, 'No encontramos ninguna colección con ese código o enlace.')
            return redirect('coleccion_unirse')

        if coleccion.propietario_id == request.user.id:
            messages.info(request, 'Esa colección es tuya.')
        elif coleccion.miembros.filter(pk=request.user.pk).exists():
            messages.info(request, 'Ya sos parte de esa colección.')
        elif coleccion.miembros.count() >= obtener_plan(coleccion.propietario)['max_miembros']:
            messages.error(request, 'Esa colección alcanzó el máximo de miembros.')
            return redirect('coleccion_unirse')
        else:
            coleccion.miembros.add(request.user)
            messages.success(request, f'Te uniste a «{coleccion.nombre}».')
        return redirect('coleccion_detalle', pk=coleccion.pk)

    coleccion = None
    if codigo:
        coleccion = get_object_or_404(
            Coleccion.objects.select_related('propietario'), codigo=codigo.upper()
        )
    return render(request, 'material/unirse.html', {'coleccion': coleccion})


def coleccion_detalle(request, pk):
    coleccion = get_object_or_404(Coleccion.objects.select_related('propietario'), pk=pk)
    autenticado = request.user.is_authenticated
    es_propietario = autenticado and coleccion.propietario_id == request.user.id
    es_miembro = autenticado and coleccion.miembros.filter(pk=request.user.pk).exists()
    if not (es_propietario or es_miembro or coleccion.publica):
        raise Http404

    plan = obtener_plan(request.user)
    herramientas = es_propietario and plan['herramientas_avanzadas']

    materiales = (
        Material.objects.visibles_para(request.user)
        .filter(colecciones=coleccion)
        .select_related('materia__carrera', 'autor')
    )
    q = request.GET.get('q', '').strip() if herramientas else ''
    orden = request.GET.get('orden', 'recientes') if herramientas else 'recientes'
    if q:
        materiales = materiales.filter(Q(titulo__icontains=q) | Q(materia__nombre__icontains=q))
    ordenes = {
        'titulo': ['titulo'],
        'tipo': ['tipo', 'titulo'],
        'materia': ['materia__nombre', 'titulo'],
    }
    if orden in ordenes:
        materiales = materiales.order_by(*ordenes[orden])

    contexto = {
        'coleccion': coleccion,
        'materiales': materiales,
        'es_propietario': es_propietario,
        'es_miembro': es_miembro,
        'herramientas': herramientas,
        'q': q,
        'orden': orden,
    }
    if es_propietario:
        codigo = coleccion.asegurar_codigo()
        contexto.update({
            'codigo': codigo,
            'enlace_invitacion': request.build_absolute_uri(reverse('coleccion_unirse_codigo', args=[codigo])),
            'miembros': coleccion.miembros.all(),
            'max_miembros': plan['max_miembros'],
        })
    return render(request, 'material/coleccion_detalle.html', contexto)


@login_required
@require_POST
def coleccion_visibilidad(request, pk):
    coleccion = get_object_or_404(Coleccion, pk=pk, propietario=request.user)
    coleccion.publica = not coleccion.publica
    coleccion.save(update_fields=['publica'])
    return redirect('coleccion_detalle', pk=pk)


@login_required
@require_POST
def coleccion_nuevo_codigo(request, pk):
    coleccion = get_object_or_404(Coleccion, pk=pk, propietario=request.user)
    if not obtener_plan(request.user)['renovar_codigo']:
        messages.info(request, 'Cambiar el código de invitación es una función Premium.')
    else:
        coleccion.codigo = generar_codigo()
        coleccion.save(update_fields=['codigo'])
        messages.success(request, 'Generamos un código nuevo. El anterior ya no funciona.')
    return redirect('coleccion_detalle', pk=pk)


@login_required
@require_POST
def coleccion_salir(request, pk):
    coleccion = get_object_or_404(Coleccion, pk=pk)
    coleccion.miembros.remove(request.user)
    messages.success(request, f'Saliste de «{coleccion.nombre}».')
    return redirect('colecciones')


@login_required
@require_POST
def coleccion_eliminar(request, pk):
    coleccion = get_object_or_404(Coleccion, pk=pk, propietario=request.user)
    coleccion.delete()
    return redirect('colecciones')


@login_required
@require_POST
def coleccion_quitar(request, pk, material_pk):
    coleccion = get_object_or_404(Coleccion, pk=pk, propietario=request.user)
    coleccion.materiales.remove(material_pk)
    return redirect('coleccion_detalle', pk=pk)


@login_required
@require_POST
def guardar_en_coleccion(request, pk):
    material = _material_visible(request, pk)
    try:
        coleccion_id = int(request.POST.get('coleccion', ''))
    except ValueError:
        return redirect('material_detalle', pk=pk)
    coleccion = get_object_or_404(Coleccion, pk=coleccion_id, propietario=request.user)

    plan = obtener_plan(request.user)
    ya_esta = coleccion.materiales.filter(pk=material.pk).exists()
    if not ya_esta and coleccion.materiales.count() >= plan['max_materiales_por_coleccion']:
        mensaje = f'Esa colección llegó al máximo de {plan["max_materiales_por_coleccion"]} materiales de tu plan.'
        if plan['clave'] == 'gratis':
            mensaje += ' Con Premium podés guardar muchos más.'
        messages.error(request, mensaje)
        return redirect('material_detalle', pk=pk)

    coleccion.materiales.add(material)
    return redirect('material_detalle', pk=pk)