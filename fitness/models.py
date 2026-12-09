from django.db import models
from django.contrib.auth.models import User

# 1. Tabla Usuario (extiende al usuario de Django con los campos de tu Fase 3)
class PerfilUsuario(models.Model):
    ROLES = [
        ('usuario', 'Usuario'),
        ('entrenador', 'Entrenador'),
        ('administrador', 'Administrador'),
        ('recepcionista', 'Recepcionista'),
        ('soporte', 'Soporte Técnico'),
    ]
    NIVELES = [
        ('principiante', 'Principiante'),
        ('intermedio', 'Intermedio'),
        ('avanzado', 'Avanzado'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    direccion = models.CharField(max_length=255, blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    rol = models.CharField(max_length=20, choices=ROLES, default='usuario')
    estado = models.BooleanField(default=True)
    nivel_fisico = models.CharField(max_length=20, choices=NIVELES, default='principiante')
    fecha_registro = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.rol})"


# 2. Tabla Ejercicio (RF-01, RF-08)
class Ejercicio(models.Model):
    GRUPOS_MUSCULARES = [
        ('pecho', 'Pecho'),
        ('espalda', 'Espalda'),
        ('pierna', 'Pierna'),
        ('hombro', 'Hombro'),
        ('brazos', 'Brazos'),
        ('abdomen', 'Abdomen'),
        ('cardio', 'Cardio / Full Body'),
    ]

    nombre_ejercicio = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    grupo_muscular = models.CharField(max_length=30, choices=GRUPOS_MUSCULARES)

    def __str__(self):
        return f"{self.nombre_ejercicio} ({self.get_grupo_muscular_display()})"


# 3. Tabla Rutina (RF-02)
class Rutina(models.Model):
    nombre_rutina = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='rutinas')

    def __str__(self):
        return self.nombre_rutina


# 4. Tabla Rutina_Ejercicio (RF-02, RF-10)
class RutinaEjercicio(models.Model):
    rutina = models.ForeignKey(Rutina, on_delete=models.CASCADE, related_name='detalles')
    ejercicio = models.ForeignKey(Ejercicio, on_delete=models.CASCADE)
    series = models.PositiveIntegerField(default=3)
    repeticiones = models.PositiveIntegerField(default=12)
    tiempo_previsto_seg = models.PositiveIntegerField(default=60, help_text="Tiempo en segundos")

    def __str__(self):
        return f"{self.rutina.nombre_rutina} - {self.ejercicio.nombre_ejercicio} ({self.series}x{self.repeticiones})"


# 5. Tabla Sesion_Entrenamiento (RF-03, RF-04, RF-11, RF-12)
class SesionEntrenamiento(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sesiones')
    rutina = models.ForeignKey(Rutina, on_delete=models.SET_NULL, null=True, blank=True)
    fecha_sesion = models.DateField()
    duracion_horas = models.DecimalField(max_digits=4, decimal_places=2, help_text="Ej: 1.50 para 1h 30m")
    observaciones = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Sesión de {self.usuario.username} - {self.fecha_sesion}"


# Detalle de peso y repeticiones por ejercicio en una sesión (RF-11)
class DetalleSesionEjercicio(models.Model):
    sesion = models.ForeignKey(SesionEntrenamiento, on_delete=models.CASCADE, related_name='ejercicios_realizados')
    ejercicio = models.ForeignKey(Ejercicio, on_delete=models.CASCADE)
    peso_kg = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    repeticiones_realizadas = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.ejercicio.nombre_ejercicio}: {self.peso_kg}kg x {self.repeticiones_realizadas}"


# 6. Tabla Meta (RF-05, RF-14)
class Meta(models.Model):
    ESTADOS_META = [
        ('en_progreso', 'En progreso'),
        ('completada', 'Completada'),
        ('pausada', 'Pausada'),
    ]

    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='metas')
    descripcion_meta = models.CharField(max_length=200)
    valor_objetivo = models.DecimalField(max_digits=7, decimal_places=2)
    valor_actual = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    fecha_limite = models.DateField()
    estado_meta = models.CharField(max_length=20, choices=ESTADOS_META, default='en_progreso')

    @property
    def porcentaje_avance(self):
        if self.valor_objetivo > 0:
            avance = (self.valor_actual / self.valor_objetivo) * 100
            return min(round(avance, 1), 100)
        return 0

    def __str__(self):
        return f"{self.descripcion_meta} ({self.porcentaje_avance}%)"


# 7. Tabla Progreso (Medidas corporales y rendimiento - Fase 1 y 3)
class Progreso(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='progresos')
    peso_kg = models.DecimalField(max_digits=5, decimal_places=2)
    medidas_corporales = models.TextField(help_text="Ej: Pecho 100cm, Cintura 82cm, Brazo 36cm")
    rendimiento_fisico = models.CharField(max_length=200, blank=True, null=True)
    fecha_registro = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"Progreso {self.usuario.username} - {self.fecha_registro} ({self.peso_kg} kg)"