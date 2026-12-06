from django.urls import path

from . import views
from .views import panel

urlpatterns = [
    path("", views.home, name="home"),
    path("alojamientos/", views.AlojamientoListView.as_view(), name="alojamientos"),
    path("alojamientos/<slug:slug>/", views.AlojamientoDetailView.as_view(), name="alojamiento-detalle"),
    path("turismo/", views.turismo, name="turismo"),
    path("artesanias/", views.artesanias, name="artesanias"),
    path("historia/", views.historia, name="historia"),
    path("tradiciones/", views.tradiciones, name="tradiciones"),
    path("galeria/", views.galeria, name="galeria"),
    path("comunidades/", views.comunidades, name="comunidades"),
    path("contacto/", views.contacto, name="contacto"),
    path("buscar/", views.buscar, name="buscar"),
    path("api/buscar/", views.api_buscar, name="api-buscar"),
    path("comentarios/", views.crear_comentario, name="crear-comentario"),
    path("api/asistente/alojamientos/", views.api_asistente_alojamientos, name="api-asistente-alojamientos"),
    path("reservar/", views.ReservaCreateView.as_view(), name="reservar"),
    path("mis-reservas/", views.mis_reservas, name="mis-reservas"),
    path("mis-reservas/<int:pk>/cancelar/", views.cancelar_reserva, name="cancelar-reserva"),
    path("cuenta/login/", views.login_view, name="login"),
    path("cuenta/registro/", views.RegistroView.as_view(), name="registro"),
    path("cuenta/logout/", views.logout_view, name="logout"),
    path("cuenta/verificacion-pendiente/", views.verificacion_pendiente, name="verificacion-pendiente"),
    path("cuenta/verificar/<str:token>/", views.verificar_correo, name="verificar-correo"),
    path("panel/", panel.panel_home, name="panel-home"),
    path("panel/api/estadisticas/", panel.api_estadisticas, name="panel-estadisticas"),
    path("panel/reservas/", panel.PanelReservasView.as_view(), name="panel-reservas"),
    path("panel/reservas/<int:pk>/estado/", panel.panel_reserva_estado, name="panel-reserva-estado"),
    path("panel/alojamientos/", panel.PanelAlojamientosView.as_view(), name="panel-alojamientos"),
    path("panel/comentarios/", panel.PanelComentariosView.as_view(), name="panel-comentarios"),
    path("panel/mensajes/", panel.PanelMensajesView.as_view(), name="panel-mensajes"),
    path("panel/mensajes/<int:pk>/estado/", panel.panel_mensaje_estado, name="panel-mensaje-estado"),
    path("panel/comentarios/<int:pk>/estado/", panel.panel_comentario_estado, name="panel-comentario-estado"),
    path("panel/<str:seccion>/", panel.PanelCatalogoView.as_view(), name="panel-catalogo"),
]
