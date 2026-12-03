from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import UserPassesTestMixin
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.generic import ListView

from ..models import Alojamiento, Artesania, Comentario, Foto, LugarTuristico, Reserva, Tradicion, User


class StaffRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_staff

    def handle_no_permission(self):
        messages.error(self.request, "Necesitas permisos de administrador para acceder al panel.")
        return redirect("home")


@login_required
def panel_home(request):
    if not request.user.is_staff:
        messages.error(request, "Necesitas permisos de administrador para acceder al panel.")
        return redirect("home")
    reservas = Reserva.objects.select_related("alojamiento", "huesped")
    confirmadas = reservas.filter(estado=Reserva.Estado.CONFIRMADA)
    context = {
        "total_reservas": reservas.count(),
        "total_pendientes": reservas.filter(estado=Reserva.Estado.PENDIENTE).count(),
        "total_confirmadas": confirmadas.count(),
        "noches_confirmadas": confirmadas.aggregate(n=Sum("alojamiento__precio_noche"))["n"] or 0,
        "total_alojamientos": Alojamiento.objects.count(),
        "total_usuarios": User.objects.count(),
        "ultimas_reservas": reservas.order_by("-creado")[:8],
        "por_categoria": Alojamiento.objects.values("categoria").annotate(total=Count("id")).order_by("-total"),
    }
    return render(request, "panel/dashboard.html", context)


class PanelReservasView(StaffRequiredMixin, ListView):
    template_name = "panel/reservas.html"
    context_object_name = "reservas"
    paginate_by = 15

    def get_queryset(self):
        qs = Reserva.objects.select_related("alojamiento", "huesped")
        estado = self.request.GET.get("estado", "")
        return qs.filter(estado=estado) if estado else qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["estado_actual"] = self.request.GET.get("estado", "")
        return ctx


@require_POST
def panel_reserva_estado(request, pk):
    if not request.user.is_staff:
        messages.error(request, "No autorizado.")
        return redirect("home")
    reserva = get_object_or_404(Reserva, pk=pk)
    nuevo = request.POST.get("estado", "")
    if nuevo in (Reserva.Estado.PENDIENTE, Reserva.Estado.CONFIRMADA, Reserva.Estado.CANCELADA):
        reserva.estado = nuevo
        reserva.save()
        messages.success(request, f"Reserva #{reserva.pk} actualizada a «{reserva.get_estado_display()}».")
    return redirect("panel-reservas")


class PanelAlojamientosView(StaffRequiredMixin, ListView):
    model = Alojamiento
    template_name = "panel/alojamientos.html"
    context_object_name = "alojamientos"
    paginate_by = 12


class PanelCatalogoView(StaffRequiredMixin, ListView):
    template_name = "panel/catalogo.html"
    context_object_name = "items"

    def dispatch(self, request, *args, **kwargs):
        self.modelo = {
            "turismo": LugarTuristico,
            "artesanias": Artesania,
            "tradiciones": Tradicion,
            "galeria": Foto,
        }.get(kwargs.get("seccion"))
        if self.modelo is None:
            messages.error(request, "Sección de catálogo no válida.")
            return redirect("panel-home")
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return self.modelo.objects.all()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["seccion"] = self.kwargs["seccion"]
        ctx["titulo"] = self.modelo._meta.verbose_name_plural
        return ctx


class PanelComentariosView(StaffRequiredMixin, ListView):
    template_name = "panel/comentarios.html"
    context_object_name = "comentarios"
    paginate_by = 20

    def get_queryset(self):
        qs = Comentario.objects.select_related("usuario").order_by("-creado")
        seccion = self.request.GET.get("seccion", "")
        visibilidad = self.request.GET.get("visibilidad", "")
        if seccion:
            qs = qs.filter(seccion=seccion)
        if visibilidad == "ocultos":
            qs = qs.filter(visible=False)
        elif visibilidad == "visibles":
            qs = qs.filter(visible=True)
        return qs


@require_POST
def panel_comentario_estado(request, pk):
    if not request.user.is_staff:
        messages.error(request, "No autorizado.")
        return redirect("home")
    comentario = get_object_or_404(Comentario, pk=pk)
    comentario.visible = not comentario.visible
    comentario.save()
    estado = "visible" if comentario.visible else "oculto"
    messages.success(request, f"Comentario #{comentario.pk} ahora es {estado}.")
    return redirect("panel-comentarios")
