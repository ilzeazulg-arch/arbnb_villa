"""
Buscador global del sitio: busca en alojamientos, lugares turísticos,
comunidades, artesanías, tradiciones y secciones fijas.
"""
from django.urls import reverse

from django.db.models import Q

from .models import Alojamiento, Artesania, LugarTuristico, Tradicion
from .views.site import COMUNIDADES


SECCIONES = [
    {"titulo": "Alojamientos", "detalle": "Cabañas y hospedaje en la Villa", "url": "/alojamientos/", "icono": "🏡"},
    {"titulo": "Turismo", "detalle": "Lugares turísticos y mapa interactivo", "url": "/turismo/", "icono": "🗺️"},
    {"titulo": "Comunidades", "detalle": "Los pueblos del municipio", "url": "/comunidades/", "icono": "🏘️"},
    {"titulo": "Artesanías", "detalle": "Tejidos mazahuas y artesanías locales", "url": "/artesanias/", "icono": "🧶"},
    {"titulo": "Historia", "detalle": "La historia de San José Villa de Allende", "url": "/historia/", "icono": "📜"},
    {"titulo": "Tradiciones", "detalle": "Fiestas, ferias y tradiciones del calendario", "url": "/tradiciones/", "icono": "🎉"},
    {"titulo": "Galería", "detalle": "Fotos del municipio", "url": "/galeria/", "icono": "📷"},
    {"titulo": "Contacto", "detalle": "Escríbenos, teléfono y WhatsApp", "url": "/contacto/", "icono": "✉️"},
]

_MAX_GRUPO = 4


def _recortar(texto, n=110):
    texto = " ".join((texto or "").split())
    return texto[: n - 1] + "…" if len(texto) > n else texto


def buscar_contenido(q):
    """Devuelve un dict {grupo: [resultados]} para la consulta dada."""
    q = (q or "").strip()
    if len(q) < 2:
        return {}
    grupos = {}

    # ---- alojamientos ----
    alojamientos = Alojamiento.objects.filter(
        Q(nombre__icontains=q) | Q(descripcion__icontains=q)
        | Q(ubicacion__icontains=q) | Q(categoria__icontains=q)
    )[:_MAX_GRUPO]
    if alojamientos:
        grupos["Alojamientos"] = [
            {
                "titulo": a.nombre,
                "detalle": f"{a.get_categoria_display()} · {_recortar(a.descripcion, 80)}",
                "url": reverse("alojamiento-detalle", args=[a.slug]),
                "icono": "🏡",
            }
            for a in alojamientos
        ]

    # ---- lugares turísticos ----
    lugares = LugarTuristico.objects.filter(
        Q(nombre__icontains=q) | Q(descripcion__icontains=q) | Q(categoria__icontains=q)
    )[:_MAX_GRUPO]
    if lugares:
        grupos["Lugares turísticos"] = [
            {
                "titulo": l.nombre,
                "detalle": f"{l.categoria} · {_recortar(l.descripcion, 80)}",
                "url": "/turismo/",
                "icono": "📍",
            }
            for l in lugares
        ]

    # ---- comunidades ----
    comunidades = [
        c for c in COMUNIDADES
        if q.lower() in c["nombre"].lower()
        or q.lower() in c["tipo"].lower()
        or q.lower() in c["descripcion"].lower()
    ][:_MAX_GRUPO]
    if comunidades:
        grupos["Comunidades"] = [
            {
                "titulo": c["nombre"],
                "detalle": f"{c['tipo']} · {c['habitantes']} habitantes",
                "url": "/comunidades/",
                "icono": "🏘️",
            }
            for c in comunidades
        ]

    # ---- artesanías ----
    artesanias = Artesania.objects.filter(
        Q(nombre__icontains=q) | Q(descripcion__icontains=q)
    )[:_MAX_GRUPO]
    if artesanias:
        grupos["Artesanías"] = [
            {
                "titulo": a.nombre,
                "detalle": _recortar(a.descripcion),
                "url": "/artesanias/",
                "icono": "🧶",
            }
            for a in artesanias
        ]

    # ---- tradiciones ----
    tradiciones = Tradicion.objects.filter(
        Q(nombre__icontains=q) | Q(descripcion__icontains=q)
    )[:_MAX_GRUPO]
    if tradiciones:
        grupos["Tradiciones"] = [
            {
                "titulo": t.nombre,
                "detalle": _recortar(t.descripcion),
                "url": "/tradiciones/",
                "icono": "🎉",
            }
            for t in tradiciones
        ]

    # ---- secciones fijas ----
    secciones = [
        s for s in SECCIONES
        if q.lower() in s["titulo"].lower() or q.lower() in s["detalle"].lower()
    ][:_MAX_GRUPO]
    if secciones:
        grupos["Secciones"] = [
            {
                "titulo": s["titulo"],
                "detalle": s["detalle"],
                "url": s["url"],
                "icono": s["icono"],
            }
            for s in secciones
        ]

    return grupos


def resultados_planos(q, limite=8):
    """Lista plana de resultados (para el dropdown del buscador)."""
    grupos = buscar_contenido(q)
    planos = []
    for grupo, items in grupos.items():
        for item in items:
            item = dict(item, grupo=grupo)
            planos.append(item)
    return planos[:limite]
