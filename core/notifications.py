"""
core/notifications.py — Envío de correos y WhatsApp.

* Correo: usa el SMTP configurado en variables de entorno (SMTP_HOST, etc.).
  Sin SMTP configurado, el backend de consola imprime el correo en los logs.
* WhatsApp: usa la API de Twilio si hay credenciales (TWILIO_ACCOUNT_SID,
  TWILIO_AUTH_TOKEN). Sin credenciales, queda registrado como "pendiente"
  con el enlace directo de wa.me para envío manual.
Todo intento queda guardado en el modelo Notificacion.
"""
import logging

import requests
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from .models import Notificacion

log = logging.getLogger(__name__)


def _registrar(canal, estado, destino, asunto, cuerpo, detalle=""):
    return Notificacion.objects.create(
        canal=canal, estado=estado, destino=destino,
        asunto=asunto[:200], cuerpo=cuerpo, detalle=detalle[:2000],
    )


# ---------------------------------------------------------------- correo ----
def enviar_correo(destino, asunto, contexto, plantilla_txt, plantilla_html=None):
    """Envía un correo de texto (y HTML opcional). Devuelve la Notificacion."""
    cuerpo_txt = render_to_string(plantilla_txt, contexto)
    msg = EmailMultiAlternatives(asunto, cuerpo_txt, settings.DEFAULT_FROM_EMAIL, [destino])
    if plantilla_html:
        msg.attach_alternative(render_to_string(plantilla_html, contexto), "text/html")
    detalle = ""
    try:
        msg.send(fail_silently=False)
        estado = Notificacion.Estado.ENVIADO
    except Exception as exc:  # SMTP mal configurado u offline
        estado = Notificacion.Estado.ERROR
        detalle = str(exc)
        log.warning("No se pudo enviar correo a %s: %s", destino, exc)
    return _registrar(Notificacion.Canal.CORREO, estado, destino, asunto, cuerpo_txt, detalle)


def enviar_correo_verificacion(usuario, request):
    """Envía el correo de verificación de cuenta."""
    from django.utils.crypto import get_random_string
    from .models import TokenVerificacion
    token_obj = TokenVerificacion.objects.filter(usuario=usuario).first()
    if token_obj is None:
        token_obj = TokenVerificacion.objects.create(
            usuario=usuario, token=get_random_string(48),
        )
    enlace = request.build_absolute_uri(f"/cuenta/verificar/{token_obj.token}/")
    return enviar_correo(
        destino=usuario.email,
        asunto="Verifica tu cuenta · Villa de Allende",
        contexto={"usuario": usuario, "enlace": enlace},
        plantilla_txt="emails/verificacion.txt",
        plantilla_html="emails/verificacion.html",
    )


def enviar_correo_reserva(reserva, request):
    """Confirmación de reserva por correo al usuario."""
    enlace = request.build_absolute_uri("/mis-reservas/")
    return enviar_correo(
        destino=reserva.huesped.email,
        asunto=f"Reserva confirmada · {reserva.alojamiento.nombre}",
        contexto={"reserva": reserva, "enlace": enlace},
        plantilla_txt="emails/reserva.txt",
        plantilla_html="emails/reserva.html",
    )


# -------------------------------------------------------------- whatsapp ----
def _enviar_green_api(texto, destino):
    """Green API: envía WhatsApp vinculando el número por QR (como WhatsApp
    Web). Solo requiere idInstance y apiTokenInstance de green-api.com."""
    numero = destino.replace("whatsapp:+", "")
    chat_id = f"{numero}@c.us"
    url = (
        f"https://api.green-api.com/waInstance{settings.GREENAPI_ID_INSTANCE}"
        f"/sendMessage/{settings.GREENAPI_API_TOKEN}"
    )
    try:
        resp = requests.post(url, json={"chatId": chat_id, "message": texto}, timeout=15)
        if resp.status_code == 200:
            return _registrar(Notificacion.Canal.WHATSAPP, Notificacion.Estado.ENVIADO, destino, "WhatsApp", texto)
        return _registrar(
            Notificacion.Canal.WHATSAPP, Notificacion.Estado.ERROR, destino,
            "WhatsApp", texto, f"Green API {resp.status_code}: {resp.text[:300]}",
        )
    except Exception as exc:
        return _registrar(Notificacion.Canal.WHATSAPP, Notificacion.Estado.ERROR, destino, "WhatsApp", texto, str(exc))


def _enviar_callmebot(texto, destino):
    """CallMeBot: API gratuita para WhatsApp personal.

    Solo requiere la apikey que CallMeBot te da por WhatsApp una vez que
    autorizas tu número. Muy fácil, sin cuentas empresariales.
    """
    numero = destino.replace("whatsapp:+", "")
    try:
        resp = requests.get(
            "https://api.callmebot.com/whatsapp.php",
            params={"phone": numero, "text": texto, "apikey": settings.CALLMEBOT_APIKEY},
            timeout=10,
        )
        if resp.status_code == 200:
            return _registrar(Notificacion.Canal.WHATSAPP, Notificacion.Estado.ENVIADO, destino, "WhatsApp", texto)
        return _registrar(
            Notificacion.Canal.WHATSAPP, Notificacion.Estado.ERROR, destino,
            "WhatsApp", texto, f"CallMeBot {resp.status_code}: {resp.text[:300]}",
        )
    except Exception as exc:
        return _registrar(Notificacion.Canal.WHATSAPP, Notificacion.Estado.ERROR, destino, "WhatsApp", texto, str(exc))


def enviar_whatsapp(texto):
    """Envía un mensaje de WhatsApp al número configurado (WHATSAPP_DESTINO).

    Orden de métodos: Green API (QR, recomendado) → CallMeBot (apikey) →
    Twilio (credenciales) → "pendiente" con enlace wa.me para envío manual.
    """
    destino = settings.WHATSAPP_DESTINO
    if settings.GREENAPI_ID_INSTANCE and settings.GREENAPI_API_TOKEN:
        return _enviar_green_api(texto, destino)
    if settings.CALLMEBOT_APIKEY:
        return _enviar_callmebot(texto, destino)
    if settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN:
        try:
            resp = requests.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json",
                auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
                data={
                    "From": settings.TWILIO_WHATSAPP_FROM,
                    "To": destino,
                    "Body": texto,
                },
                timeout=10,
            )
            if resp.status_code in (200, 201):
                return _registrar(Notificacion.Canal.WHATSAPP, Notificacion.Estado.ENVIADO, destino, "WhatsApp", texto)
            return _registrar(
                Notificacion.Canal.WHATSAPP, Notificacion.Estado.ERROR, destino,
                "WhatsApp", texto, f"Twilio {resp.status_code}: {resp.text[:500]}",
            )
        except Exception as exc:
            return _registrar(Notificacion.Canal.WHATSAPP, Notificacion.Estado.ERROR, destino, "WhatsApp", texto, str(exc))
    # sin credenciales: enlace directo para envío manual
    numero = destino.replace("whatsapp:+", "").replace("whatsapp:+52", "+52")
    wa = "https://wa.me/" + destino.replace("whatsapp:+", "").replace("+", "")
    detalle = f"Sin credenciales Twilio. Envío manual: {wa}"
    log.info("WhatsApp pendiente → %s :: %s", destino, texto)
    return _registrar(Notificacion.Canal.WHATSAPP, Notificacion.Estado.PENDIENTE, destino, "WhatsApp", texto, detalle)


def notificar_reserva_nueva(reserva, request):
    """Al crear una reserva: WhatsApp al administrador + correo al usuario."""
    texto = (
        f"🏨 *Nueva reserva · Villa de Allende*\n"
        f"Cabaña: {reserva.alojamiento.nombre}\n"
        f"Huésped: {reserva.huesped.get_full_name() or reserva.huesped.username}\n"
        f"Fechas: {reserva.entrada:%d/%m/%Y} → {reserva.salida:%d/%m/%Y}\n"
        f"Personas: {reserva.personas}\n"
        f"Total: ${reserva.total:,.0f} MXN"
    )
    wa = enviar_whatsapp(texto)
    correo = None
    if reserva.huesped.email:
        try:
            correo = enviar_correo_reserva(reserva, request)
        except Exception as exc:
            log.warning("No se pudo enviar correo de reserva: %s", exc)
    return wa, correo


def enviar_correo_contacto(mensaje_contacto, request):
    """Avisa al administrador que llegó un mensaje de contacto."""
    destino = (
        getattr(settings, "CONTACTO_EMAIL", "")
        or settings.EMAIL_HOST_USER
        or settings.DEFAULT_FROM_EMAIL
    )
    texto = (
        f"Nuevo mensaje de contacto del sitio:\n\n"
        f"Nombre: {mensaje_contacto.nombre}\n"
        f"Correo: {mensaje_contacto.correo}\n"
        f"Asunto: {mensaje_contacto.asunto}\n\n"
        f"{mensaje_contacto.mensaje}\n"
    )
    return enviar_correo(
        destino=destino,
        asunto=f"[Contacto] {mensaje_contacto.asunto}",
        contexto={"m": mensaje_contacto},
        plantilla_txt="emails/contacto.txt",
        plantilla_html="emails/contacto.html",
    )


def enviar_correo_bienvenida(usuario, request):
    """Correo de bienvenida al crear una cuenta."""
    enlace_perfil = request.build_absolute_uri("/cuenta/perfil/")
    return enviar_correo(
        destino=usuario.email,
        asunto="¡Bienvenido a Villa de Allende! 🎉",
        contexto={"usuario": usuario, "enlace_perfil": enlace_perfil},
        plantilla_txt="emails/bienvenida.txt",
        plantilla_html="emails/bienvenida.html",
    )
