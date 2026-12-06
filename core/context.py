NAV_LINKS = [
    {"url": "alojamientos", "label": "Alojamientos"},
    {"url": "turismo", "label": "Turismo"},
    {"url": "artesanias", "label": "Artesanías"},
    {"url": "historia", "label": "Historia"},
    {"url": "tradiciones", "label": "Tradiciones"},
    {"url": "galeria", "label": "Galería"},
    {"url": "comunidades", "label": "Comunidades"},
    {"url": "contacto", "label": "Contacto"},
]


def nav_links(request):
    return {"nav_links": NAV_LINKS}
