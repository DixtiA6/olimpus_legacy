from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', views.cerrar_sesion, name='logout'),
    path('registro/', views.registro, name='registro'),
    path('', views.dashboard, name='dashboard'),
    path('administracion/', views.panel_admin, name='panel_admin'),
    path('administracion/cambiar-rol/<int:perfil_id>/', views.cambiar_rol_usuario, name='cambiar_rol_usuario'),
    path('administracion/toggle-estado/<int:perfil_id>/', views.toggle_estado_usuario, name='toggle_estado_usuario'),
    path('administracion/eliminar-ejercicio/<int:ejercicio_id>/', views.eliminar_ejercicio, name='eliminar_ejercicio'),
    path('entrenador/', views.panel_entrenador, name='panel_entrenador'),
    path('recepcion/', views.panel_recepcion, name='panel_recepcion'),
    path('soporte/', views.panel_soporte, name='panel_soporte'),
    path('rutinas/crear/', views.crear_rutina, name='crear_rutina'),
    path('rutinas/agregar-ejercicio/', views.agregar_ejercicio_rutina, name='agregar_ejercicio_rutina'),
    path('sesiones/registrar/', views.registrar_sesion, name='registrar_sesion'),
] 


