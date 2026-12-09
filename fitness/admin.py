from django.contrib import admin
from .models import (
    PerfilUsuario, Ejercicio, Rutina, RutinaEjercicio,
    SesionEntrenamiento, DetalleSesionEjercicio, Meta, Progreso
)

@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ('user', 'rol', 'nivel_fisico', 'telefono', 'estado', 'fecha_registro')
    list_filter = ('rol', 'nivel_fisico', 'estado')
    search_fields = ('user__username', 'user__first_name', 'user__email')

@admin.register(Ejercicio)
class EjercicioAdmin(admin.ModelAdmin):
    list_display = ('nombre_ejercicio', 'grupo_muscular')
    list_filter = ('grupo_muscular',)
    search_fields = ('nombre_ejercicio',)

@admin.register(Rutina)
class RutinaAdmin(admin.ModelAdmin):
    list_display = ('nombre_rutina', 'usuario', 'fecha_creacion')
    search_fields = ('nombre_rutina', 'usuario__username')

@admin.register(SesionEntrenamiento)
class SesionEntrenamientoAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'rutina', 'fecha_sesion', 'duracion_horas')
    list_filter = ('fecha_sesion',)

@admin.register(Meta)
class MetaAdmin(admin.ModelAdmin):
    list_display = ('descripcion_meta', 'usuario', 'valor_actual', 'valor_objetivo', 'estado_meta', 'fecha_limite')
    list_filter = ('estado_meta',)

admin.site.register(RutinaEjercicio)
admin.site.register(DetalleSesionEjercicio)
admin.site.register(Progreso)
