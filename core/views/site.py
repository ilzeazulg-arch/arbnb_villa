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
            return redirect_to_login(request)
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        initial = super().get_initial()
        alojamiento = self.request.GET.get("alojamiento")
        if alojamiento:
            initial["alojamiento"] = alojamiento
        return initial

    def form_valid(self, form):
        form.instance.huesped = self.request.user
        messages.success(self.request, "¡Reserva registrada! El anfitrión la confirmará en breve.")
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
        self.object = form.save()
        login(self.request, self.object)
        messages.success(self.request, f"¡Bienvenido a Villa de Allende, {self.object.first_name or self.object.username}!")
        return redirect(self.get_success_url())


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
