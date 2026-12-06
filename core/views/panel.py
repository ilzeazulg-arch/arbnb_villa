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


# ============ Buscador del panel ============
def _panel_resultados(q, limite_por_grupo=5):
    """Busca en reservas, alojamientos, comentarios, mensajes y usuarios."""
    from django.db.models import Q
    from django.contrib.auth.models import User  # noqa: PLC0415

    q = (q or "").strip()
    if len(q) < 2:
        return {}
    grupos = {}

    reservas = Reserva.objects.filter(
        Q(huesped__username__icontains=q) | Q(huesped__first_name__icontains=q)
        | Q(huesped__last_name__icontains=q) | Q(alojamiento__nombre__icontains=q)
        | Q(estado__icontains=q)
    ).select_related("alojamiento", "huesped")[:limite_por_grupo]
    if reservas:
        grupos["Reservas"] = [
            {
                "titulo": f"{r.alojamiento.nombre} · {r.huesped.get_full_name() or r.huesped.username}",
                "detalle": f"{r.entrada:%d %b %Y} → {r.salida:%d %b %Y} · {r.get_estado_display()} · {r.personas} personas",
                "url": "/panel/reservas/",
                "icono": "🗓️",
            }
            for r in reservas
        ]

    alojamientos = Alojamiento.objects.filter(
        Q(nombre__icontains=q) | Q(ubicacion__icontains=q) | Q(categoria__icontains=q)
    )[:limite_por_grupo]
    if alojamientos:
        grupos["Alojamientos"] = [
            {
                "titulo": a.nombre,
                "detalle": f"{a.get_categoria_display()} · ${a.precio_noche}/noche · {a.ubicacion}",
                "url": "/panel/alojamientos/",
                "icono": "🏡",
            }
            for a in alojamientos
        ]

    comentarios = Comentario.objects.filter(
        Q(nombre__icontains=q) | Q(texto__icontains=q) | Q(seccion__icontains=q)
    )[:limite_por_grupo]
    if comentarios:
        grupos["Comentarios"] = [
            {
                "titulo": f"{c.nombre} en {c.get_seccion_display()}",
                "detalle": (c.texto[:80] + "…") if len(c.texto) > 80 else c.texto,
                "url": "/panel/comentarios/",
                "icono": "💬",
            }
            for c in comentarios
        ]

    mensajes = ContactoMensaje.objects.filter(
        Q(nombre__icontains=q) | Q(correo__icontains=q)
        | Q(asunto__icontains=q) | Q(mensaje__icontains=q)
    )[:limite_por_grupo]
    if mensajes:
        grupos["Mensajes de contacto"] = [
            {
                "titulo": f"{m.nombre} — {m.asunto}",
                "detalle": f"{m.correo} · {m.get_estado_display()}",
                "url": "/panel/mensajes/",
                "icono": "✉️",
            }
            for m in mensajes
        ]

    usuarios = User.objects.filter(
        Q(username__icontains=q) | Q(email__icontains=q)
        | Q(first_name__icontains=q) | Q(last_name__icontains=q)
    )[:limite_por_grupo]
    if usuarios:
        grupos["Usuarios"] = [
            {
                "titulo": u.get_full_name() or u.username,
                "detalle": f"@{u.username} · {u.email or 'sin correo'}"
                          + (" · staff" if u.is_staff else ""),
                "url": "/admin/auth/user/",
                "icono": "👤",
            }
            for u in usuarios
        ]

    return grupos


def _resumen_plano(grupos, limite=8):
    planos = []
    for grupo, items in grupos.items():
        for item in items:
            planos.append(dict(item, grupo=grupo))
    return planos[:limite]


def api_panel_buscar(request):
    """JSON para el dropdown del buscador del panel (solo staff)."""
    if not request.user.is_staff:
        return HttpResponseForbidden("Solo personal autorizado")
    q = request.GET.get("q", "").strip()
    return JsonResponse({"q": q, "resultados": _resumen_plano(_panel_resultados(q))})


def panel_buscar(request):
    """Página de resultados del buscador del panel."""
    if not request.user.is_staff:
        return HttpResponseForbidden("Solo personal autorizado")
    q = request.GET.get("q", "").strip()
    grupos = _panel_resultados(q)
    total = sum(len(v) for v in grupos.values())
    return render(request, "panel/buscar.html", {"q": q, "grupos": grupos, "total": total})


# ------------------------------------------------------- notificaciones ----
def panel_notificaciones(request):
    """Historial completo de correos y WhatsApp enviados por el sitio."""
    if not request.user.is_staff:
        messages.error(request, "Necesitas permisos de administrador para acceder al panel.")
        return redirect("home")

    canal = request.GET.get("canal", "")
    estado = request.GET.get("estado", "")
    qs = Notificacion.objects.order_by("-creado")
    if canal in ("correo", "whatsapp"):
        qs = qs.filter(canal=canal)
    if estado in ("enviado", "pendiente", "error"):
        qs = qs.filter(estado=estado)

    context = {
        "notificaciones": qs[:100],
        "total": Notificacion.objects.count(),
        "n_enviados": Notificacion.objects.filter(estado=Notificacion.Estado.ENVIADO).count(),
        "n_errores": Notificacion.objects.filter(estado=Notificacion.Estado.ERROR).count(),
        "n_pendientes": Notificacion.objects.filter(estado=Notificacion.Estado.PENDIENTE).count(),
        "f_canal": canal,
        "f_estado": estado,
        "correo_destino": request.user.email or "admin@villadeallende.mx",
    }
    return render(request, "panel/notificaciones.html", context)


@require_POST
def panel_probar_correo(request):
    """Envía un correo de prueba al admin para verificar la config SMTP."""
    if not request.user.is_staff:
        return HttpResponseForbidden("Solo personal autorizado")
    from ..notifications import enviar_correo

    destino = (request.POST.get("destino") or request.user.email or "").strip()
    if not destino:
        messages.error(request, "Escribe un correo de destino para la prueba.")
        return redirect("panel-notificaciones")

    notif = enviar_correo(
        destino=destino,
        asunto="Correo de prueba · Villa de Allende",
        contexto={"usuario": request.user},
        plantilla_txt="emails/prueba.txt",
        plantilla_html="emails/prueba.html",
    )
    if notif.estado == Notificacion.Estado.ENVIADO:
        messages.success(request, f"✅ Correo de prueba ENVIADO a {destino}. Revisa la bandeja (y el spam).")
    else:
        messages.error(request, f"❌ El correo NO salió. Motivo: {notif.detalle or 'desconocido'}")
    return redirect("panel-notificaciones")
