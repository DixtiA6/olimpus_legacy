from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import connection
from .models import PerfilUsuario, Ejercicio, Rutina, RutinaEjercicio, SesionEntrenamiento, Meta, Progreso
from .forms import RegistroUsuarioForm, EjercicioForm


def registro(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"¡Bienvenido a Olympus Legacy, {user.first_name or user.username}!")
            return redirect('dashboard')
    else:
        form = RegistroUsuarioForm()
    return render(request, 'registro.html', {'form': form})


def cerrar_sesion(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    perfil, _ = PerfilUsuario.objects.get_or_create(user=request.user)
    rutinas = Rutina.objects.filter(usuario=request.user).prefetch_related('rutinaejercicio_set__ejercicio')
    sesiones = SesionEntrenamiento.objects.filter(usuario=request.user).select_related('rutina').order_by('-fecha_sesion')
    metas_qs = Meta.objects.filter(usuario=request.user, estado_meta='en_progreso')
    progresos = Progreso.objects.filter(usuario=request.user).order_by('-fecha_registro')

    ultimo_progreso = progresos.first()
    progreso_anterior = progresos[1] if progresos.count() > 1 else None
    diferencia_peso = None
    if ultimo_progreso and progreso_anterior and ultimo_progreso.peso_corporal and progreso_anterior.peso_corporal:
        diferencia_peso = round(float(ultimo_progreso.peso_corporal) - float(progreso_anterior.peso_corporal), 1)

    metas_con_porcentaje = []
    for m in metas_qs:
        try:
            porcentaje = min(100, max(0, round((float(m.valor_actual) / float(m.valor_objetivo)) * 100))) if m.valor_objetivo else 0
        except (ValueError, TypeError, ZeroDivisionError):
            porcentaje = 0
        metas_con_porcentaje.append({
            'meta': m,
            'porcentaje': porcentaje
        })

    total_horas = sum(s.duracion_horas for s in sesiones)

    context = {
        'perfil': perfil,
        'rutinas': rutinas,
        'sesiones_recientes': sesiones[:5],
        'total_sesiones': sesiones.count(),
        'total_horas': total_horas,
        'metas': metas_con_porcentaje,
        'ultimo_progreso': ultimo_progreso,
        'diferencia_peso': diferencia_peso,
    }
    return render(request, 'dashboard.html', context)


# --- CENTRO DE ADMINISTRACIÓN ---
@login_required
def panel_admin(request):
    perfil, _ = PerfilUsuario.objects.get_or_create(user=request.user)
    if perfil.rol != 'administrador' and not request.user.is_superuser:
        messages.error(request, "Acceso denegado: Se requieren privilegios de Administrador.")
        return redirect('dashboard')

    if request.method == 'POST':
        form_ejercicio = EjercicioForm(request.POST)
        if form_ejercicio.is_valid():
            ej = form_ejercicio.save()
            messages.success(request, f"Ejercicio '{ej.nombre_ejercicio}' agregado al catálogo maestro.")
            return redirect('panel_admin')
    else:
        form_ejercicio = EjercicioForm()

    usuarios = PerfilUsuario.objects.select_related('user').all().order_by('-fecha_registro')
    ejercicios = Ejercicio.objects.all().order_by('grupo_muscular', 'nombre_ejercicio')

    context = {
        'perfil': perfil,
        'usuarios': usuarios,
        'total_usuarios': usuarios.count(),
        'usuarios_activos': usuarios.filter(estado=True).count(),
        'ejercicios': ejercicios,
        'total_sesiones_global': SesionEntrenamiento.objects.count(),
        'form_ejercicio': form_ejercicio,
        'roles_disponibles': PerfilUsuario.ROLES,
    }
    return render(request, 'panel_admin.html', context)


@login_required
def cambiar_rol_usuario(request, perfil_id):
    if request.user.perfil.rol != 'administrador' and not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        objetivo = get_object_or_404(PerfilUsuario, id=perfil_id)
        nuevo_rol = request.POST.get('nuevo_rol')
        roles_validos = dict(PerfilUsuario.ROLES).keys()
        if nuevo_rol in roles_validos and objetivo.user != request.user:
            objetivo.rol = nuevo_rol
            objetivo.save()
            messages.success(request, f"Rol de @{objetivo.user.username} actualizado a {objetivo.get_rol_display()}.")
    return redirect('panel_admin')


@login_required
def toggle_estado_usuario(request, perfil_id):
    if request.user.perfil.rol != 'administrador' and not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        objetivo = get_object_or_404(PerfilUsuario, id=perfil_id)
        if objetivo.user != request.user:
            objetivo.estado = not objetivo.estado
            objetivo.user.is_active = objetivo.estado
            objetivo.save()
            objetivo.user.save()
            estado_txt = "reactivada" if objetivo.estado else "suspendida"
            messages.info(request, f"Cuenta @{objetivo.user.username} {estado_txt}.")
    return redirect('panel_admin')


@login_required
def eliminar_ejercicio(request, ejercicio_id):
    if request.user.perfil.rol != 'administrador' and not request.user.is_superuser:
        return redirect('dashboard')
    if request.method == 'POST':
        ej = get_object_or_404(Ejercicio, id=ejercicio_id)
        nombre = ej.nombre_ejercicio
        ej.delete()
        messages.warning(request, f"Ejercicio '{nombre}' eliminado del catálogo.")
    return redirect('panel_admin')


# --- ÁREA DE ENTRENADOR ---
@login_required
def panel_entrenador(request):
    perfil, _ = PerfilUsuario.objects.get_or_create(user=request.user)
    if perfil.rol not in ['entrenador', 'administrador'] and not request.user.is_superuser:
        messages.error(request, "Acceso restringido al personal de Entrenamiento.")
        return redirect('dashboard')

    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'crear_rutina':
            atleta_id = request.POST.get('atleta_id')
            nombre_rutina = request.POST.get('nombre_rutina')
            descripcion = request.POST.get('descripcion', '')
            if atleta_id and nombre_rutina:
                atleta = get_object_or_404(User, id=atleta_id)
                Rutina.objects.create(
                    usuario=atleta,
                    nombre_rutina=nombre_rutina,
                    descripcion=descripcion
                )
                messages.success(request, f"Rutina '{nombre_rutina}' asignada a @{atleta.username}.")
        elif accion == 'asignar_ejercicio':
            rutina_id = request.POST.get('rutina_id')
            ejercicio_id = request.POST.get('ejercicio_id')
            series = request.POST.get('series', 4)
            repeticiones = request.POST.get('repeticiones', 12)
            if rutina_id and ejercicio_id:
                rutina = get_object_or_404(Rutina, id=rutina_id)
                ejercicio = get_object_or_404(Ejercicio, id=ejercicio_id)
                RutinaEjercicio.objects.create(
                    rutina=rutina,
                    ejercicio=ejercicio,
                    series=series,
                    repeticiones=repeticiones
                )
                messages.success(request, f"Ejercicio '{ejercicio.nombre_ejercicio}' agregado a {rutina.nombre_rutina}.")
        return redirect('panel_entrenador')

    atletas = PerfilUsuario.objects.select_related('user').filter(rol='usuario', estado=True)
    rutinas = Rutina.objects.select_related('usuario').prefetch_related('rutinaejercicio_set__ejercicio').all().order_by('-id')
    ejercicios = Ejercicio.objects.all().order_by('grupo_muscular', 'nombre_ejercicio')
    metas_activas = Meta.objects.select_related('usuario').filter(estado_meta='en_progreso')

    context = {
        'perfil': perfil,
        'atletas': atletas,
        'rutinas': rutinas,
        'ejercicios': ejercicios,
        'metas_activas': metas_activas,
        'total_sesiones_hoy': SesionEntrenamiento.objects.count(),
    }
    return render(request, 'panel_entrenador.html', context)


# --- ÁREA DE RECEPCIONISTA ---
@login_required
def panel_recepcion(request):
    perfil, _ = PerfilUsuario.objects.get_or_create(user=request.user)
    if perfil.rol not in ['recepcionista', 'administrador'] and not request.user.is_superuser:
        messages.error(request, "Acceso restringido al módulo de Recepción.")
        return redirect('dashboard')

    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'toggle_acceso':
            perfil_id = request.POST.get('perfil_id')
            miembro = get_object_or_404(PerfilUsuario, id=perfil_id)
            if miembro.rol == 'usuario':
                miembro.estado = not miembro.estado
                miembro.user.is_active = miembro.estado
                miembro.save()
                miembro.user.save()
                estado_msg = "habilitado" if miembro.estado else "pausado por membresía"
                messages.info(request, f"Acceso de @{miembro.user.username} {estado_msg}.")
        elif accion == 'actualizar_contacto':
            perfil_id = request.POST.get('perfil_id')
            miembro = get_object_or_404(PerfilUsuario, id=perfil_id)
            miembro.telefono = request.POST.get('telefono', miembro.telefono)
            miembro.direccion = request.POST.get('direccion', miembro.direccion)
            miembro.save()
            messages.success(request, f"Datos de contacto de @{miembro.user.username} actualizados.")
        return redirect('panel_recepcion')

    miembros = PerfilUsuario.objects.select_related('user').filter(rol='usuario').order_by('-fecha_registro')
    context = {
        'perfil': perfil,
        'miembros': miembros,
        'activos': miembros.filter(estado=True).count(),
        'inactivos': miembros.filter(estado=False).count(),
    }
    return render(request, 'panel_recepcion.html', context)


# --- ÁREA DE SOPORTE TÉCNICO ---
@login_required
def panel_soporte(request):
    perfil, _ = PerfilUsuario.objects.get_or_create(user=request.user)
    if perfil.rol not in ['soporte', 'soporte_tecnico', 'administrador'] and not request.user.is_superuser:
        messages.error(request, "Acceso restringido a Soporte Técnico.")
        return redirect('dashboard')

    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'reparar_perfiles':
            usuarios_sin_perfil = User.objects.filter(perfil__isnull=True)
            creados = 0
            for u in usuarios_sin_perfil:
                PerfilUsuario.objects.create(user=u, rol='usuario')
                creados += 1
            messages.success(request, f"Auditoría completada: {creados} perfiles huérfanos sincronizados.")
        elif accion == 'desbloquear_usuario':
            user_id = request.POST.get('user_id')
            u = get_object_or_404(User, id=user_id)
            u.is_active = True
            u.save()
            if hasattr(u, 'perfil'):
                u.perfil.estado = True
                u.perfil.save()
            messages.success(request, f"Cuenta @{u.username} reactivada desde Soporte Técnico.")
        return redirect('panel_soporte')

    db_ok = True
    db_version = "MariaDB / MySQL"
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT VERSION()")
            db_version = cursor.fetchone()[0]
    except Exception:
        db_ok = False

    cuentas_inactivas = User.objects.filter(is_active=False)
    context = {
        'perfil': perfil,
        'db_ok': db_ok,
        'db_version': db_version,
        'conteo_tablas': {
            'Usuarios (auth_user)': User.objects.count(),
            'Perfiles (fitness_perfilusuario)': PerfilUsuario.objects.count(),
            'Ejercicios (fitness_ejercicio)': Ejercicio.objects.count(),
            'Rutinas (fitness_rutina)': Rutina.objects.count(),
            'Sesiones (fitness_sesionentrenamiento)': SesionEntrenamiento.objects.count(),
            'Metas (fitness_meta)': Meta.objects.count(),
            'Progresos (fitness_progreso)': Progreso.objects.count(),
        },
        'cuentas_inactivas': cuentas_inactivas,
    }
    return render(request, 'panel_soporte.html', context)
@login_required
def crear_rutina(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre_rutina', '').strip()
        descripcion = request.POST.get('descripcion', '').strip()
        if nombre:
            Rutina.objects.create(
                usuario=request.user,
                nombre_rutina=nombre,
                descripcion=descripcion
            )
            messages.success(request, f"Rutina '{nombre}' creada correctamente.")
    return redirect('dashboard')


@login_required
def agregar_ejercicio_rutina(request):
    if request.method == 'POST':
        rutina_id = request.POST.get('rutina_id')
        ejercicio_id = request.POST.get('ejercicio_id')
        series = request.POST.get('series', 4)
        repeticiones = request.POST.get('repeticiones', 12)

        rutina = get_object_or_404(Rutina, id=rutina_id, usuario=request.user)
        ejercicio = get_object_or_404(Ejercicio, id=ejercicio_id)

        RutinaEjercicio.objects.create(
            rutina=rutina,
            ejercicio=ejercicio,
            series=int(series),
            repeticiones=int(repeticiones)
        )
        messages.success(request, f"Se añadió {ejercicio.nombre_ejercicio} a '{rutina.nombre_rutina}'.")
    return redirect('dashboard')


@login_required
def registrar_sesion(request):
    if request.method == 'POST':
        rutina_id = request.POST.get('rutina_id')
        duracion = request.POST.get('duracion_minutos', 60)
        notas = request.POST.get('notas', '').strip()

        rutina = Rutina.objects.filter(id=rutina_id, usuario=request.user).first() if rutina_id else None

        SesionEntrenamiento.objects.create(
            usuario=request.user,
            rutina=rutina,
            duracion_minutos=int(duracion),
            notas=notas
        )
        messages.success(request, "Sesión de entrenamiento registrada en tu bitácora.")
    return redirect('dashboard')

