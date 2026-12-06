from django.contrib.auth.models import User
from django.db import models


class Alojamiento(models.Model):
    class Categoria(models.TextChoices):
        CABANA = "cabana", "Cabaña"
        CASA = "casa", "Casa de campo"
        LOFT = "loft", "Loft"
        DOMO = "domo", "Domo / Glamping"

    nombre = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    categoria = models.CharField(max_length=20, choices=Categoria.choices, default=Categoria.CABANA)
    descripcion = models.TextField()
    precio_noche = models.DecimalField(max_digits=8, decimal_places=2)
    capacidad = models.PositiveSmallIntegerField(default=2)
    habitaciones = models.PositiveSmallIntegerField(default=1)
    banos = models.PositiveSmallIntegerField(default=1)
    ubicacion = models.CharField(max_length=140, default="Villa de Allende, Edo. de México")
    imagen = models.CharField(
        max_length=200,
        default="img/alojamientos/cabana-lago.jpg",
        help_text="Ruta dentro de /static/, p. ej. img/alojamientos/cabana-lago.jpg",
    )
    destacado = models.BooleanField(default=False)
    anfitrion = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="alojamientos")
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-destacado", "precio_noche"]
        verbose_name = "Alojamiento"
        verbose_name_plural = "Alojamientos"

    def __str__(self):
        return self.nombre

    @property
    def imagen_url(self):
        return f"/static/{self.imagen}"


class Reserva(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        CONFIRMADA = "confirmada", "Confirmada"
        CANCELADA = "cancelada", "Cancelada"

    alojamiento = models.ForeignKey(Alojamiento, on_delete=models.CASCADE, related_name="reservas")
    huesped = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reservas")
    entrada = models.DateField()
    salida = models.DateField()
    personas = models.PositiveSmallIntegerField(default=2)
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.PENDIENTE)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado"]

    def __str__(self):
        return f"{self.alojamiento} · {self.huesped.username} · {self.entrada} → {self.salida}"

    @property
    def noches(self):
        return max((self.salida - self.entrada).days, 0)

    @property
    def total(self):
        return self.noches * self.alojamiento.precio_noche


class LugarTuristico(models.Model):
    nombre = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    categoria = models.CharField(max_length=60, default="Naturaleza")
    descripcion = models.TextField()
    imagen = models.CharField(max_length=200, default="img/turismo/lago-valle.jpg")
    destacado = models.BooleanField(default=False)
    lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, verbose_name="Latitud")
    lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, verbose_name="Longitud")

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Lugar turístico"
        verbose_name_plural = "Lugares turísticos"

    def __str__(self):
        return self.nombre

    @property
    def imagen_url(self):
        return f"/static/{self.imagen}"


class Artesania(models.Model):
    nombre = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    tecnica = models.CharField(max_length=120, blank=True)
    descripcion = models.TextField()
    imagen = models.CharField(max_length=200, default="img/artesanias/textiles.jpg")

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Artesanía"
        verbose_name_plural = "Artesanías"

    def __str__(self):
        return self.nombre

    @property
    def imagen_url(self):
        return f"/static/{self.imagen}"


class Tradicion(models.Model):
    MESES = [
        (1, "Enero"), (2, "Febrero"), (3, "Marzo"), (4, "Abril"),
        (5, "Mayo"), (6, "Junio"), (7, "Julio"), (8, "Agosto"),
        (9, "Septiembre"), (10, "Octubre"), (11, "Noviembre"), (12, "Diciembre"),
    ]
    nombre = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    mes = models.PositiveSmallIntegerField(choices=MESES, null=True, blank=True)
    descripcion = models.TextField()
    imagen = models.CharField(max_length=200, default="img/galeria/fiestas.jpg")

    class Meta:
        ordering = ["mes", "nombre"]
        verbose_name = "Tradición"
        verbose_name_plural = "Tradiciones"

    def __str__(self):
        return self.nombre

    @property
    def imagen_url(self):
        return f"/static/{self.imagen}"


class Foto(models.Model):
    titulo = models.CharField(max_length=120)
    descripcion = models.CharField(max_length=200, blank=True)
    imagen = models.CharField(max_length=200, default="img/galeria/pueblo.jpg")
    alto = models.CharField(
        max_length=10,
        choices=[("corta", "Corta"), ("media", "Media"), ("alta", "Alta")],
        default="media",
    )

    class Meta:
        ordering = ["titulo"]
        verbose_name = "Foto"
        verbose_name_plural = "Galería"

    def __str__(self):
        return self.titulo

    @property
    def imagen_url(self):
        return f"/static/{self.imagen}"


class Comentario(models.Model):
    class Seccion(models.TextChoices):
        ALOJAMIENTO = "alojamiento", "Alojamiento"
        TURISMO = "turismo", "Turismo"
        ARTESANIAS = "artesanias", "Artesanías"
        HISTORIA = "historia", "Historia"
        TRADICIONES = "tradiciones", "Tradiciones"
        GALERIA = "galeria", "Galería"

    seccion = models.CharField(max_length=20, choices=Seccion.choices)
    destino = models.CharField(max_length=140, blank=True)
    usuario = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="comentarios")
    nombre = models.CharField(max_length=80)
    texto = models.TextField(max_length=1000)
    visible = models.BooleanField(default=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado"]
        verbose_name = "Comentario"
        verbose_name_plural = "Comentarios"

    def __str__(self):
        return f"{self.get_seccion_display()} · {self.nombre}"


class TokenVerificacion(models.Model):
    """Token para verificar el correo electrónico de un usuario nuevo."""
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name="token_verificacion")
    token = models.CharField(max_length=64, unique=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Token de verificación"
        verbose_name_plural = "Tokens de verificación"

    def __str__(self):
        return f"{self.usuario.username} · {self.token[:8]}…"


class Notificacion(models.Model):
    """Registro de mensajes enviados (correo / WhatsApp)."""
    class Canal(models.TextChoices):
        CORREO = "correo", "Correo electrónico"
        WHATSAPP = "whatsapp", "WhatsApp"

    class Estado(models.TextChoices):
        ENVIADO = "enviado", "Enviado"
        PENDIENTE = "pendiente", "Pendiente (sin credenciales)"
        ERROR = "error", "Error"

    canal = models.CharField(max_length=12, choices=Canal.choices)
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.PENDIENTE)
    destino = models.CharField(max_length=160)
    asunto = models.CharField(max_length=200, blank=True)
    cuerpo = models.TextField(blank=True)
    detalle = models.TextField(blank=True)  # error o nota del servidor
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado"]
        verbose_name = "Notificación"
        verbose_name_plural = "Notificaciones"

    def __str__(self):
        return f"{self.canal} → {self.destino} ({self.estado})"


class ContactoMensaje(models.Model):
    """Mensajes enviados desde la página de contacto."""
    class Estado(models.TextChoices):
        NUEVO = "nuevo", "Nuevo"
        LEIDO = "leido", "Leído"
        CONTESTADO = "contest", "Contestado"

    nombre = models.CharField(max_length=80)
    correo = models.EmailField()
    asunto = models.CharField(max_length=140)
    mensaje = models.TextField(max_length=2000)
    estado = models.CharField(max_length=8, choices=Estado.choices, default=Estado.NUEVO)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado"]
        verbose_name = "Mensaje de contacto"
        verbose_name_plural = "Mensajes de contacto"

    def __str__(self):
        return f"{self.asunto} · {self.nombre}"


class Perfil(models.Model):
    """Personalización del perfil de usuario (avatar, bio y color)."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="perfil")

    class Avatar(models.TextChoices):
        MONTANA = "🏔️", "Montaña"
        LAGO = "🏞️", "Lago"
        PINE = "🌲", "Pino"
        MARIPOSA = "🦋", "Mariposa"
        SOL = "🌞", "Sol"
        LUNA = "🌙", "Luna"
        FIRE = "🔥", "Fuego"
        CACTUS = "🌵", "Cactus"
        AGUILA = "🦅", "Águila"
        LOBO = "🐺", "Lobo"
        CAFE = "☕", "Café"
        GUITARRA = "🎸", "Guitarra"

    class Color(models.TextChoices):
        ESMERALDA = "esmeralda", "Esmeralda"
        JADE = "jade", "Jade"
        OCEANO = "oceano", "Océano"
        ATARDECER = "atardecer", "Atardecer"
        LAVANDA = "lavanda", "Lavanda"
        CORAL = "coral", "Coral"

    avatar = models.CharField(max_length=8, choices=Avatar.choices, default=Avatar.MONTANA)
    color = models.CharField(max_length=12, choices=Color.choices, default=Color.ESMERALDA)
    bio = models.TextField(max_length=240, blank=True)
    ciudad = models.CharField("Ciudad de origen", max_length=80, blank=True)
    actualizado = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Perfil de {self.user.username}"

    @property
    def iniciales(self):
        nombre = (self.user.get_full_name() or self.user.username).strip()
        partes = nombre.split()
        return (partes[0][0] + (partes[-1][0] if len(partes) > 1 else "")).upper()
