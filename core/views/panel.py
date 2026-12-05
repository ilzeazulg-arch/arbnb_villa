from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import UserPassesTestMixin
from django.db.models import Count, Sum
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import ListView


def mensajes_pendientes(request):
    """Contador de mensajes de contacto sin leer (badge del sidebar)."""
    if not request.user.is_staff:
        return {}
    return {"mensajes_nuevos": ContactoMensaje.objects.filter(estado=ContactoMensaje.Estado.NUEVO).count()}

from ..models import (Alojamiento, Artesania, Comentario, ContactoMensaje, Foto,
                      LugarTuristico, Notificacion, Reserva, Tradicion, User)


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
        "notificaciones": Notificacion.objects.order_by("-creado")[:8],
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


# ------------------------------------------------------------ estadisticas ----
def _mes_en_es(dt):
    MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
             "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
    return f"{MESES[dt.month - 1]} {str(dt.year)[2:]}"


def api_estadisticas(request):
    """JSON para las gráficas del dashboard (Chart.js)."""
    if not request.user.is_staff:
        return JsonResponse({"error": "forbidden"}, status=403)

    from django.db.models.functions import TruncMonth

    hoy = timezone.localdate()
    hace_6_meses = hoy - timedelta(days=183)

    # Reservas por mes (últimos 6 meses)
    por_mes = (
        Reserva.objects.filter(creado__date__gte=hace_6_meses)
        .annotate(mes=TruncMonth("creado"))
        .values("mes")
        .annotate(total=Count("id"))
        .order_by("mes")
    )
    etiquetas_mes, datos_mes = [], []
    mapa = {r["mes"].date(): r["total"] for r in por_mes if r["mes"]}
    # rellenar los 6 meses para que la gráfica no tenga huecos
    import datetime as _dt
    mes_cursor = _dt.date(hoy.year, hoy.month, 1)
    meses = []
    for _ in range(6):
        meses.insert(0, mes_cursor)
        mes_cursor = _dt.date(mes_cursor.year - 1, 12, 1) if mes_cursor.month == 1 else _dt.date(mes_cursor.year, mes_cursor.month - 1, 1)
    for m in meses:
        etiquetas_mes.append(_mes_en_es(_dt.datetime(m.year, m.month, 1)))
        datos_mes.append(mapa.get(m, 0))

    # Usuarios nuevos por mes
    por_mes_usr = (
        User.objects.filter(date_joined__date__gte=hace_6_meses)
        .annotate(mes=TruncMonth("date_joined"))
        .values("mes")
        .annotate(total=Count("id"))
        .order_by("mes")
    )
    mapa_usr = {r["mes"].date(): r["total"] for r in por_mes_usr if r["mes"]}
    datos_usr = [mapa_usr.get(m, 0) for m in meses]

    # Reservas por estado
    estados = (
        Reserva.objects.values("estado")
        .annotate(total=Count("id"))
        .order_by()
    )
    EST_LABEL = dict(Reserva.Estado.choices)
    datos_estados = [{"estado": EST_LABEL.get(e["estado"], e["estado"]), "total": e["total"]} for e in estados]

    # Top alojamientos por número de reservas
    top_aloj = (
        Alojamiento.objects.annotate(n_reservas=Count("reservas"))
        .filter(n_reservas__gt=0)
        .order_by("-n_reservas")[:5]
    )
    top = [{"nombre": a.nombre, "total": a.n_reservas} for a in top_aloj]

    # Comentarios por sección
    por_seccion = (
        Comentario.objects.values("seccion")
        .annotate(total=Count("id"))
        .order_by()
    )
    SEC_LABEL = dict(Comentario.Seccion.choices)
    comentarios = [{"seccion": SEC_LABEL.get(c["seccion"], c["seccion"]), "total": c["total"]} for c in por_seccion]

    resumen = {
        "usuarios": User.objects.count(),
        "usuarios_hoy": User.objects.filter(date_joined__date=hoy).count(),
        "reservas": Reserva.objects.count(),
        "reservas_hoy": Reserva.objects.filter(creado__date=hoy).count(),
        "comentarios": Comentario.objects.count(),
        "ingresos_confirmados": float(
            Reserva.objects.filter(estado=Reserva.Estado.CONFIRMADA).aggregate(
                n=Sum("alojamiento__precio_noche"))["n"] or 0
        ),
        "notificaciones_wa": Notificacion.objects.filter(canal=Notificacion.Canal.WHATSAPP).count(),
    }

    return JsonResponse({
        "meses": etiquetas_mes,
        "reservas_por_mes": datos_mes,
        "usuarios_por_mes": datos_usr,
        "reservas_por_estado": datos_estados,
        "top_alojamientos": top,
        "comentarios_por_seccion": comentarios,
        "resumen": resumen,
    })


# ------------------------------------------------------- mensajes contacto ----
class PanelMensajesView(StaffRequiredMixin, ListView):
    """Mensajes enviados desde la página de contacto."""
    template_name = "panel/mensajes.html"
    context_object_name = "mensajes"
    paginate_by = 15

    def get_queryset(self):
        from ..models import ContactoMensaje
        qs = ContactoMensaje.objects.all()
        estado = self.request.GET.get("estado", "")
        if estado in ("nuevo", "leido", "contest"):
            qs = qs.filter(estado=estado)
        return qs


@login_required
@require_POST
def panel_mensaje_estado(request, pk):
    """Marca un mensaje de contacto como leído o contestado."""
    from ..models import ContactoMensaje
    if not request.user.is_staff:
        return HttpResponseForbidden("Solo administradores")
    mensaje = get_object_or_404(ContactoMensaje, pk=pk)
    nuevo = request.POST.get("estado", "leido")
    if nuevo in ("nuevo", "leido", "contest"):
        mensaje.estado = nuevo
        mensaje.save(update_fields=["estado"])
        messages.success(request, f"Mensaje marcado como {mensaje.get_estado_display()}.")
    return redirect("panel-mensajes")
