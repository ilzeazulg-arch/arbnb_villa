from django.conf import settings
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import HttpResponseForbidden, JsonResponse
from django.urls import reverse_lazy
from django.contrib.auth.views import redirect_to_login
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.generic import ListView, DetailView
from django.views.generic.edit import CreateView

from ..forms import RegistroForm, ReservaForm, BusquedaAlojamientoForm
from ..models import Alojamiento, Artesania, Comentario, Foto, LugarTuristico, Reserva, Tradicion
from ..notifications import enviar_correo_verificacion, notificar_reserva_nueva

SECCIONES_HISTORIA = [
    {
        "titulo": "Raíces mazahuas y matlatzincas",
        "texto": (
            "Antes de la llegada de los españoles, las laderas que hoy forman Villa de Allende "
            "estaban habitadas por pueblos mazahuas y matlatzincas, quienes cultivaban maíz y frijol "
            "en las laderas de la Sierra de Nanchititla y comerciaban a lo largo del valle."
        ),
    },
    {
        "titulo": "Fundación virreinal (1534)",
        "texto": (
            "En 1534 se fundó la congregación de San Miguel Metepec —hoy cabecera municipal— con "
            "tierras de estancia otorgadas por la corona. La parroquia y el trazado de su plaza "
            "todavía conservan ese esquema virreinal."
        ),
    },
    {
        "titulo": "El nombre de Ignacio Allende",
        "texto": (
            "En 1868 el Congreso del Estado de México rebautizó el pueblo como Villa de Allende, en "
            "honor al insurgente Ignacio Allende, héroe de la independencia de México."
        ),
    },
    {
        "titulo": "El embalse de Valle de Bravo (1947)",
        "texto": (
            "La construcción de la presa Ing. José Antonio Alzate, concluida en 1947, inundó gran "
            "parte del valle agrícola y transformó para siempre la región: nació la Laguna de "
            "Villa Victoria y con ella el turismo de lago que hoy define a Villa de Allende."
        ),
    },
    {
        "titulo": "La Villa hoy",
        "texto": (
            "A pocos minutos de Valle de Bravo, Villa de Allende conserva un ritmo tranquilo: bosques "
            "de pino y oyamel, talleres artesanales, gastronomía mazahua y comunidades que guardan "
            "vivas sus fiestas patronales y sus tradiciones."
        ),
    },
]


def home(request):
    destacados = Alojamiento.objects.filter(destacado=True)[:3]
    lugares = LugarTuristico.objects.filter(destacado=True)[:3]
    fotos = Foto.objects.all()[:6]
    return render(request, "core/home.html", {
        "destacados": destacados,
        "lugares": lugares,
        "fotos": fotos,
    })


class AlojamientoListView(ListView):
    model = Alojamiento
    template_name = "core/alojamientos.html"
    context_object_name = "alojamientos"
    paginate_by = 6

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get("q", "").strip()
        categoria = self.request.GET.get("categoria", "")
        personas = self.request.GET.get("personas", "")
        if q:
            qs = qs.filter(Q(nombre__icontains=q) | Q(descripcion__icontains=q) | Q(ubicacion__icontains=q))
        if categoria:
            qs = qs.filter(categoria=categoria)
        if personas.isdigit():
            qs = qs.filter(capacidad__gte=int(personas))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["form"] = BusquedaAlojamientoForm(self.request.GET or None)
        return ctx


class AlojamientoDetailView(DetailView):
    model = Alojamiento
    template_name = "core/alojamiento_detalle.html"
    context_object_name = "alojamiento"
    slug_field = "slug"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["form_reserva"] = ReservaForm()
        ctx["similares"] = Alojamiento.objects.exclude(pk=self.object.pk)[:3]
        ctx["comentarios"] = _comentarios_para("alojamiento", self.object.slug)
        ctx["comentario_seccion"] = "alojamiento"
        ctx["comentario_destino"] = self.object.slug
        return ctx


def turismo(request):
    lugares = LugarTuristico.objects.all()
    return render(request, "core/turismo.html", {
        "lugares": lugares,
        "comentarios": _comentarios_para("turismo"),
        "comentario_seccion": "turismo",
        "comentario_destino": "",
    })


def artesanias(request):
    piezas = Artesania.objects.all()
    return render(request, "core/artesanias.html", {
        "piezas": piezas,
        "comentarios": _comentarios_para("artesanias"),
        "comentario_seccion": "artesanias",
        "comentario_destino": "",
    })


def historia(request):
    return render(request, "core/historia.html", {
        "secciones": SECCIONES_HISTORIA,
        "comentarios": _comentarios_para("historia"),
        "comentario_seccion": "historia",
        "comentario_destino": "",
    })


def tradiciones(request):
    celebraciones = Tradicion.objects.all()
    return render(request, "core/tradiciones.html", {
        "celebraciones": celebraciones,
        "comentarios": _comentarios_para("tradiciones"),
        "comentario_seccion": "tradiciones",
        "comentario_destino": "",
    })


def galeria(request):
    fotos = Foto.objects.all()
    return render(request, "core/galeria.html", {"fotos": fotos})


class ReservaCreateView(CreateView):
    model = Reserva
    form_class = ReservaForm
    template_name = "core/reserva_nueva.html"
    success_url = reverse_lazy("mis-reservas")

    def get_success_url(self):
        from django.urls import reverse
        return reverse("mis-reservas") + "?despegue=1"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.info(request, "Inicia sesión para reservar tu estancia.")
            return redirect_to_login(request.get_full_path())
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        initial = super().get_initial()
        alojamiento = self.request.GET.get("alojamiento")
        if alojamiento:
            initial["alojamiento"] = alojamiento
        return initial

    def form_valid(self, form):
        form.instance.huesped = self.request.user
        respuesta = super().form_valid(form)
        messages.success(self.request, "¡Reserva registrada! El anfitrión la confirmará en breve.")
        # Aviso por WhatsApp al administrador + correo al huésped
        try:
            notificar_reserva_nueva(self.object, self.request)
        except Exception:
            pass  # nunca romper la reserva por un fallo de notificación
        return super().form_valid(form)


@login_required
def mis_reservas(request):
    reservas = Reserva.objects.filter(huesped=request.user)
    return render(request, "core/mis_reservas.html", {"reservas": reservas})


@require_POST
@login_required
def cancelar_reserva(request, pk):
    reserva = get_object_or_404(Reserva, pk=pk, huesped=request.user)
    if reserva.estado == Reserva.Estado.CONFIRMADA:
        return HttpResponseForbidden("No puedes cancelar una reserva confirmada; contacta a tu anfitrión.")
    reserva.estado = Reserva.Estado.CANCELADA
    reserva.save()
    messages.info(request, "Reserva cancelada.")
    return redirect("mis-reservas")


class RegistroView(CreateView):
    form_class = RegistroForm
    template_name = "core/auth/registro.html"
    success_url = reverse_lazy("home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        from django.contrib.auth import login
        from ..models import Notificacion, TokenVerificacion
        from ..notifications import enviar_correo_bienvenida, enviar_correo_verificacion

        self.object = form.save()

        # correo de bienvenida (si falla, no bloquea el registro)
        try:
            enviar_correo_bienvenida(self.object, self.request)
        except Exception:
            pass

        # correo de verificación: si el SMTP falla, NO atrapamos al usuario
        verificacion_enviada = False
        try:
            notif = enviar_correo_verificacion(self.object, self.request)
            verificacion_enviada = bool(
                notif and notif.estado == Notificacion.Estado.ENVIADO
            )
        except Exception:
            verificacion_enviada = False

        if verificacion_enviada:
            messages.info(
                self.request,
                f"¡Cuenta creada, {self.object.first_name or self.object.username}! "
                "Te enviamos un correo para verificar tu cuenta.",
            )
            return redirect("verificacion-pendiente")

        # el correo no se pudo enviar: activamos la cuenta y entramos directo
        TokenVerificacion.objects.filter(usuario=self.object).delete()
        login(self.request, self.object, backend="django.contrib.auth.backends.ModelBackend")
        messages.warning(
            self.request,
            f"¡Cuenta creada, {self.object.first_name or self.object.username}! "
            "No pudimos enviarte el correo de verificación en este momento, "
            "así que activamos tu cuenta directamente. ¡Bienvenido a la Villa! 🎉",
        )
        return redirect("perfil")


def _cuenta_sin_verificar(user):
    from ..models import TokenVerificacion
    return (
        bool(user.email) and not user.is_staff
        and TokenVerificacion.objects.filter(usuario=user).exists()
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")
    error = ""
    if request.method == "POST":
        from django.contrib.auth import authenticate
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if _cuenta_sin_verificar(user):
                messages.warning(
                    request,
                    "Tu cuenta aún no está verificada. Revisa tu correo "
                    "electrónico y sigue el enlace de verificación.",
                )
                return redirect("verificacion-pendiente")
            login(request, user)
            next_url = request.POST.get("next", "")
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("home")
        error = "Usuario o contraseña incorrectos."
    return render(request, "core/auth/login.html", {
        "error": error,
        "next": request.GET.get("next", ""),
    })


def logout_view(request):
    from django.contrib.auth import logout
    logout(request)
    messages.info(request, "Sesión cerrada. ¡Vuelve pronto!")
    return redirect("home")


def _comentarios_para(seccion, destino=""):
    return (
        Comentario.objects.filter(seccion=seccion, destino=destino, visible=True)
        .select_related("usuario")[:20]
    )


@require_POST
def crear_comentario(request):
    if not request.user.is_authenticated:
        messages.info(request, "Inicia sesión para comentar.")
        return redirect_to_login(request.META.get("HTTP_REFERER") or "/")
    seccion = request.POST.get("seccion", "")
    destino = request.POST.get("destino", "").strip()
    texto = request.POST.get("texto", "").strip()
    validas = [s[0] for s in Comentario.Seccion.choices]
    if seccion not in validas or not texto:
        messages.error(request, "No pudimos publicar tu comentario. Revisa los datos.")
    else:
        Comentario.objects.create(
            seccion=seccion,
            destino=destino,
            usuario=request.user,
            nombre=request.user.get_full_name() or request.user.username,
            texto=texto[:1000],
        )
        messages.success(request, "¡Gracias por tu comentario! Ya está publicado.")
    origen = request.META.get("HTTP_REFERER") or "/"
    if url_has_allowed_host_and_scheme(origen, allowed_hosts={request.get_host()}):
        return redirect(origen)
    return redirect("home")


def api_asistente_alojamientos(request):
    data = [
        {
            "nombre": a.nombre,
            "slug": a.slug,
            "categoria": a.get_categoria_display(),
            "precio": int(a.precio_noche),
            "capacidad": a.capacidad,
        }
        for a in Alojamiento.objects.order_by("precio_noche")[:6]
    ]
    return JsonResponse({"alojamientos": data})


# ------------------------------------------------- verificación de correo ----
def verificacion_pendiente(request):
    """Pantalla 'revisa tu correo' con opción de reenviar."""
    usuario = request.user if request.user.is_authenticated else None
    reenviado = False
    if request.method == "POST" and usuario:
        from ..notifications import enviar_correo_verificacion as _ev
        _ev(usuario, request)
        reenviado = True
        messages.info(request, "Reenviamos el correo de verificación.")
    return render(request, "core/auth/verificacion_pendiente.html", {
        "usuario": usuario,
        "reenviado": reenviado,
    })


def verificar_correo(request, token):
    """Activa la cuenta cuyo token coincide e inicia sesión."""
    from django.contrib.auth import logout as django_logout
    from ..models import TokenVerificacion

    token_obj = TokenVerificacion.objects.filter(token=token).select_related("usuario").first()
    if token_obj is None:
        messages.error(request, "Ese enlace de verificación no es válido o ya fue usado.")
        return redirect("login")

    usuario = token_obj.usuario
    # si otro usuario está logueado, lo sacamos para evitar confusiones
    if request.user.is_authenticated and request.user.pk != usuario.pk:
        django_logout(request)
    token_obj.delete()
    if not usuario.is_staff:
        usuario.is_active = True
        usuario.save(update_fields=["is_active"])
    login(request, usuario, backend="django.contrib.auth.backends.ModelBackend")
    messages.success(
        request,
        f"¡Correo verificado! Bienvenido a Villa de Allende, "
        f"{usuario.first_name or usuario.username} 🎉",
    )
    return redirect("home")


# --------------------------------------------------------------- contacto ----
def contacto(request):
    """Página de contacto con información del municipio y formulario."""
    from ..forms import ContactoForm
    from ..models import ContactoMensaje
    from ..notifications import enviar_correo_contacto

    enviado = False
    if request.method == "POST":
        form = ContactoForm(request.POST)
        if form.is_valid():
            m = ContactoMensaje.objects.create(**form.cleaned_data)
            try:
                enviar_correo_contacto(m, request)
            except Exception:
                pass  # el mensaje queda guardado aunque falle el correo
            enviado = True
            form = ContactoForm()
    else:
        inicial = {}
        if request.user.is_authenticated:
            inicial = {
                "nombre": request.user.get_full_name() or request.user.username,
                "correo": request.user.email,
            }
        form = ContactoForm(initial=inicial)
    return render(request, "core/contacto.html", {"form": form, "enviado": enviado})


# ============ Comunidades del municipio ============
COMUNIDADES = [
    {
        "slug": "san-jose",
        "nombre": "San José Villa de Allende",
        "tipo": "Cabecera municipal",
        "habitantes": "1,547",
        "altitud": "2,540 m",
        "coords": "19.3655° N, 100.1292° O",
        "descripcion": (
            "El corazón del municipio. Aquí está la parroquia de San José, cuyo templo "
            "se comenzó a construir en 1554, la plaza principal, la presidencia municipal "
            "y el mercado donde converge todo el valle. Sus calles empedradas guardan "
            "más de cuatro siglos de historia mazahua."
        ),
    },
    {
        "slug": "san-felipe",
        "nombre": "San Felipe Santiago",
        "tipo": "Pueblo mazahua",
        "habitantes": "3,773",
        "altitud": "2,491 m",
        "coords": "19.4100° N, 100.1030° O",
        "descripcion": (
            "La localidad más grande del municipio. Es famoso por sus tejedores mazahuas: "
            "en sus patios se tiñe lana con tintes naturales y se tejen quexquémitles en "
            "telar de cintura, una tradición que se hereda de abuelas a nietas."
        ),
    },
    {
        "slug": "el-jacal",
        "nombre": "El Jacal",
        "tipo": "Pueblo",
        "habitantes": "2,521",
        "altitud": "2,520 m",
        "coords": "19.3850° N, 100.0820° O",
        "descripcion": (
            "Tierra de milpas y de lecherías. En El Jacal la vida gira en torno al maíz: "
            "sus laderas se cubren de milpas en temporal y sus hornos de pan campirano "
            "despiertan antes que el sol. Ideal para caminatas entre campos y arroyos."
        ),
    },
    {
        "slug": "vare-chiquichuca",
        "nombre": "Vare Chiquichuca",
        "tipo": "Comunidad",
        "habitantes": "1,899",
        "altitud": "2,580 m",
        "coords": "19.3520° N, 100.1560° O",
        "descripcion": (
            "Una de las comunidades más altas del municipio, con vistas abiertas a la "
            "sierra. Sus bosques de pino-encino son corredor de la mariposa monarca en "
            "invierno y sus festividades de mayo juntan a las familias de toda la zona."
        ),
    },
    {
        "slug": "loma-juarez",
        "nombre": "Loma de Juárez",
        "tipo": "Comunidad",
        "habitantes": "1,659",
        "altitud": "2,470 m",
        "coords": "19.3990° N, 100.1210° O",
        "descripcion": (
            "Asentada sobre una loma con panorámica de todo el valle de Quencio. Es un "
            "pueblo comercial y emprendedor: sus tienditas, herrerías y talleres abastecen "
            "a las comunidades vecinas. Cada 2 de noviembre su feria de Día de Muertos "
            "llena la calle de color, música y juegos mecánicos."
        ),
    },
    {
        "slug": "sabana-rosario",
        "nombre": "Sabana del Rosario",
        "tipo": "Pueblo histórico",
        "habitantes": "1,614",
        "altitud": "2,530 m",
        "coords": "19.3410° N, 100.1100° O",
        "descripcion": (
            "Nació como hacienda colonial —la hacienda de Sabana del Rosario— y hoy es un "
            "pueblo tranquilo de casonas antiguas y trojes. Sus habitantes conservan el "
            "mazahua como lengua de casa y celebran al Señor del Rosario cada octubre."
        ),
    },
    {
        "slug": "san-jeronimo",
        "nombre": "San Jerónimo Totoltepec",
        "tipo": "Pueblo",
        "habitantes": "1,581",
        "altitud": "2,500 m",
        "coords": "19.4230° N, 100.1420° O",
        "descripcion": (
            "Pueblo de raíz mazahua profunda, cuyo nombre en náhuatl significa 'cerro de "
            "las guajolotas'. Sus aperos agrícolas y sus bandas de viento animan las "
            "fiestas de San Jerónimo a finales de septiembre."
        ),
    },
    {
        "slug": "los-berros",
        "nombre": "Los Berros",
        "tipo": "Comunidad",
        "habitantes": "1,551",
        "altitud": "2,610 m",
        "coords": "19.3280° N, 100.1740° O",
        "descripcion": (
            "En las faldas del Bosque de Bosencheve, es la puerta a los parajes más "
            "silvestres del municipio. De aquí parten las caminatas a las lagunas de "
            "Laguna Verde y Laguna Seca, santuario temporal de aves acuáticas."
        ),
    },
    {
        "slug": "san-ildefonso",
        "nombre": "San Ildefonso",
        "tipo": "Pueblo",
        "habitantes": "1,316",
        "altitud": "2,555 m",
        "coords": "19.3100° N, 100.1450° O",
        "descripcion": (
            "Su templo de San Ildefonso es uno de los más fotogénicos de la región, "
            "enmarcado por oyameles. La comunidad vive del campo y de la lechería, y su "
            "sabor insignia es la barbacoa de borrego preparada en horno de pozo."
        ),
    },
    {
        "slug": "la-joya",
        "nombre": "La Joya",
        "tipo": "Comunidad",
        "habitantes": "1,469",
        "altitud": "2,480 m",
        "coords": "19.3720° N, 100.0650° O",
        "descripcion": (
            "La comunidad más oriental, rumbo a Villa Victoria. Su nombre no es casualidad: "
            "desde su mirador natural, el valle se ve como una joya verde rodeada de "
            "montañas. Es zona de invernaderos de tomate y flor de cempasúchil."
        ),
    },
]

COMUNIDADES_OTRAS = [
    "Santa Cruz", "El Boncho", "Los Tules", "Salitre del Cerro",
    "Cabecera de Indígenas", "San Cayetano", "Batán Chico", "Bosencheve",
    "Cerro de Guadalupe", "Cuesta del Carmen", "Mesas de San Martín",
    "Sabana de la Peña", "Las Dalias", "Filiberto Gómez", "El Aventurero",
    "Mesas de Zacango", "Sabana del Madroño", "La Piedra",
    "Sabana del Refugio", "Buenavista Veintitrés",
]


def comunidades(request):
    """Explorador de comunidades del municipio de Villa de Allende."""
    import json
    import re

    puntos = []
    for c in COMUNIDADES:
        m = re.match(r"([\d.]+)°\s*([NS]),\s*([\d.]+)°\s*([EO])", c.get("coords", ""))
        if not m:
            continue
        lat = float(m.group(1)) * (1 if m.group(2) == "N" else -1)
        lng = float(m.group(3)) * (1 if m.group(4) == "E" else -1)
        puntos.append({
            "slug": c["slug"], "nombre": c["nombre"], "tipo": c["tipo"],
            "habitantes": c["habitantes"], "lat": lat, "lng": lng,
        })

    return render(request, "core/comunidades.html", {
        "comunidades": COMUNIDADES,
        "otras": COMUNIDADES_OTRAS,
        "comunidades_mapa_json": json.dumps(puntos),
    })


# ============ Buscador global ============
def buscar(request):
    """Página de resultados del buscador global."""
    from ..buscador import buscar_contenido, SECCIONES
    q = request.GET.get("q", "").strip()
    grupos = buscar_contenido(q) if q else {}
    total = sum(len(v) for v in grupos.values())
    return render(request, "core/buscar.html", {
        "q": q,
        "grupos": grupos,
        "total": total,
        "sugerencias": SECCIONES[:6],
    })


def api_buscar(request):
    """JSON para el dropdown del buscador en la navbar."""
    from django.http import JsonResponse
    from ..buscador import resultados_planos
    q = request.GET.get("q", "").strip()
    return JsonResponse({"q": q, "resultados": resultados_planos(q)})


# ============ Perfil de usuario ============
@login_required
def perfil(request):
    """Página para personalizar el perfil (avatar, color, bio)."""
    from ..forms import PerfilForm
    from ..models import Perfil, Comentario, Reserva

    perfil_obj, _ = Perfil.objects.get_or_create(user=request.user)
    guardado = False
    if request.method == "POST":
        form = PerfilForm(request.POST, instance=perfil_obj, user=request.user)
        if form.is_valid():
            form.save()
            return redirect("perfil")
    else:
        form = PerfilForm(instance=perfil_obj, user=request.user)

    stats = {
        "reservas": Reserva.objects.filter(huesped=request.user).count(),
        "comentarios": Comentario.objects.filter(usuario=request.user).count(),
        "miembro_desde": request.user.date_joined,
    }
    return render(request, "core/perfil.html", {
        "form": form,
        "perfil": perfil_obj,
        "stats": stats,
        "guardado": guardado,
    })
