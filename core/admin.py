from django.contrib import admin

from .models import (Alojamiento, Artesania, Comentario, ContactoMensaje, Foto,
                     LugarTuristico, Notificacion, Reserva, TokenVerificacion, Tradicion)

admin.site.site_header = "Villa de Allende — Administración"
admin.site.site_title = "Villa de Allende"
admin.site.index_title = "Panel de gestión"


@admin.register(Alojamiento)
class AlojamientoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "categoria", "precio_noche", "capacidad", "destacado")
    list_filter = ("categoria", "destacado")
    search_fields = ("nombre", "ubicacion", "descripcion")
    prepopulated_fields = {"slug": ("nombre",)}


@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = ("alojamiento", "huesped", "entrada", "salida", "personas", "estado", "total")
    list_filter = ("estado", "entrada")
    search_fields = ("alojamiento__nombre", "huesped__username")


@admin.register(LugarTuristico)
class LugarTuristicoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "categoria", "destacado")
    list_filter = ("categoria", "destacado")
    prepopulated_fields = {"slug": ("nombre",)}


@admin.register(Artesania)
class ArtesaniaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tecnica")
    prepopulated_fields = {"slug": ("nombre",)}


@admin.register(Tradicion)
class TradicionAdmin(admin.ModelAdmin):
    list_display = ("nombre", "mes")
    list_filter = ("mes",)
    prepopulated_fields = {"slug": ("nombre",)}


@admin.register(Foto)
class FotoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "alto")


@admin.register(Comentario)
class ComentarioAdmin(admin.ModelAdmin):
    list_display = ("seccion", "nombre", "visible", "creado")
    list_filter = ("seccion", "visible")
    search_fields = ("nombre", "texto")


@admin.register(Notificacion)
class NotificacionAdmin(admin.ModelAdmin):
    list_display = ("canal", "destino", "estado", "asunto", "creado")
    list_filter = ("canal", "estado")
    readonly_fields = ("canal", "estado", "destino", "asunto", "cuerpo", "detalle", "creado")


@admin.register(TokenVerificacion)
class TokenVerificacionAdmin(admin.ModelAdmin):
    list_display = ("usuario", "creado")


@admin.register(ContactoMensaje)
class ContactoMensajeAdmin(admin.ModelAdmin):
    list_display = ("asunto", "nombre", "correo", "estado", "creado")
    list_filter = ("estado",)
    readonly_fields = ("nombre", "correo", "asunto", "mensaje", "creado")
