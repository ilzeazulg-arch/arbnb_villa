from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import Alojamiento, Artesania, Comentario, Foto, LugarTuristico, Reserva, Tradicion

ALOJAMIENTOS = [
    ("Cabaña Mirador del Lago", "cabana-lago", "cabana", 1850, 4, 2, 1, True,
     "Cabaña de madera a orillas de la laguna, con terraza privadas hacia el agua, chimenea de leña y amaneceres que no se olvidan. Ideal para familias pequeñas que buscan desconexión sin renunciar a comodidades.",
     "img/alojamientos/cabana-lago.jpg"),
    ("Refugio del Bosque", "cabana-bosque", "cabana", 1450, 2, 1, 1, True,
     "Rodeada de pinos y oyameles, esta cabaña íntima es perfecta para parejas: tina exterior bajo las estrellas, fogatero y senderos privados por el bosque.",
     "img/alojamientos/cabana-bosque.jpg"),
    ("Loft Estrella Sierra", "loft-noche", "loft", 1250, 2, 1, 1, False,
     "Loft contemporáneo con techo de cristal para dormir mirando la Vía Láctea. Cocina equipada, escritorio con vista y silencio absoluto a diez minutos de la cabecera municipal.",
     "img/alojamientos/loft-noche.jpg"),
    ("Casa de Campo Metepec", "casa-sierra", "casa", 2400, 8, 3, 2, False,
     "Casa amplia para reuniones familiares, con asador, jardín de complejo y sala de juegos. A cinco minutos del malecón y de los talleres artesanales.",
     "img/alojamientos/casa-sierra.jpg"),
    ("Domo Glamping Altiplano", "glamping", "domo", 990, 2, 1, 1, False,
     "Domo geodésico con calefacción, cama king y ventana panorámica hacia la sierra. La forma más cómoda de acampar a 2,400 metros de altitud.",
     "img/alojamientos/glamping.jpg"),
    ("Cabaña Panorámica El Mirador", "cabana-panoramica", "cabana", 1690, 6, 2, 2, True,
     "En lo alto del cerro, con ventanal de piso a techo y una de las mejores vistas de la laguna. Desayuno de la región disponible bajo petición.",
     "img/alojamientos/cabana-panoramica.jpg"),
]

# (nombre, slug, categoría, descripción, imagen, destacado, lat, lng)
LUGARES = [
    ("Laguna de la Villa", "laguna-de-la-villa", "Agua y deportes",
     "El embalse de 1947 que baña el municipio: pesca de trucha y lobina, paseos en lancha y kayaks al amanecer, con el reflejo de la sierra como telón.",
     "img/turismo/lago-valle.jpg", True),
    ("Mirador del Cerro de la Cruz", "mirador-cerro", "Miradores",
     "Caminata corta desde la cabecera hasta una explanada con vista de 360°: el pueblo entre pinos, la laguna al fondo y el Valle de Bravo en el horizonte.",
     "img/turismo/mirador-cerro.jpg", True),
    ("Bosque de la Sierra de Nanchititla", "sierra-nanchititla", "Naturaleza",
     "Un bosque templado profundo para senderismo, campismo y observación de aves; de noche, el cielo se llena de estrellas.",
     "img/turismo/bosque-noche.jpg", False),
    ("Malecón y muelle local", "malecon-local", "Paseo",
     "El corazón del pueblo junto al agua: puestos de trucha ahumada, lancheros locales y el mejor atardecer del municipio.",
     "img/turismo/malecon.jpg", True),
    ("Cascadas y pozas cercanas", "cascadas-cercanas", "Naturaleza",
     "En temporada de lluvias, arroyos y cascadas escondidas entre la vegetación, a pocos kilómetros del centro; pregunta por guías comunitarios.",
     "img/turismo/cascadas.jpg", False),
    ("Mirador La Cabaña", "mirador-la-cabana", "Miradores",
     "Un balcón natural sobre el valle: un sendero corto entre pinos lleva a una explanada con asientos donde el silencio y la vista de las montañas hacen olvidar el reloj. Perfecto para despedir el atardecer.",
     "img/turismo/mirador-la-cabana.jpg", False),
    ("Parque Nacional Bosencheve", "bosencheve", "Naturaleza",
     "El parque nacional que comparte la sierra de Villa de Allende: bosques protegidos de pino y oyamel con lagunas escondidas, áreas de campamento y senderos entre la neblina. Un refugio perfecto para caminar, acampar y observar aves.",
     "img/turismo/bosencheve.jpg", False),
    ("Parroquia de San Miguel Arcángel", "parroquia-san-miguel", "Cultura",
     "El templo histórico de la cabecera, punto de partida de la fiesta patronal en septiembre y testigo de cinco siglos del pueblo.",
     "img/turismo/parroquia.jpg", False),
    # --- Lugares incorporados desde el proyecto Raíces Allende ---
    ("Chalmita de San Ildefonso", "chalmita-san-ildefonso", "Naturaleza",
     "Comunidad de Villa de Allende que conserva intactos sus paisajes rurales, el aire puro y la tranquilidad del campo. Sus senderos invitan a caminar, convivir con las familias locales y conocer de cerca la vida tradicional de la sierra.",
     "img/turismo/chalmita.jpg", False),
    ("Plaza Principal de la Villa", "plaza-principal", "Paseo",
     "El corazón social y cultural del municipio: desde hace generaciones es punto de encuentro para fiestas patronales, eventos cívicos, bailes y convivencias. Sus árboles frondosos, el kiosco y los puestos de antojitos reciben a todo visitante con el ambiente cálido de la gente de Villa de Allende.",
     "img/turismo/plaza-principal.jpg", True),
    ("Santuario de la Mariposa Monarca · Santa Teresa", "monarca-santa-teresa", "Naturaleza",
     "Villa de Allende es parte de la Reserva Mundial de la Biosfera de la Mariposa Monarca. Entre noviembre y marzo, millones de monarcas viajan miles de kilómetros para refugiarse en los bosques de Santa Teresa: un espectáculo natural que atrae visitantes de todo el mundo y que se disfruta siempre con respeto y cuidado del ecosistema.",
     "img/turismo/monarca.jpg", True),
    ("Valle Escondido · Salitre del Cerro", "valle-escondido", "Naturaleza",
     "Uno de los tesoros naturales mejor guardados del municipio: vegetación abundante, senderos tranquilos y paisajes que quitan el aliento. Ideal para caminar, respirar aire puro y desconectarse por completo del ruido y el estrés de la ciudad.",
     "img/turismo/valle-escondido.jpg", False),
    ("Criadero de Truchas La Cascada", "truchas-la-cascada", "Naturaleza",
     "Criadero de trucha arcoíris en plena sierra: visita las estanques, alimenta a las truchas y llévate la tuya fresca o preparada. Un paseo delicioso para toda la familia.",
     "img/turismo/truchas-la-cascada.jpg", False),
    ("La Charca · Cabecera de Indígenas", "la-charca", "Paseo",
     "Un espejo de agua rodeado de árboles que ha sido punto de recreación y convivencia familiar por muchas generaciones. Perfecto para pasar la tarde en compañía de los seres queridos, disfrutar del clima de la sierra y admirar el paisaje.",
     "img/turismo/la-charca.jpg", False),
]

ARTESANIAS = [
    ("Textiles mazahuas", "textiles-mazahuas", "Telar de cintura",
     "Faldas, quexquémitl y morrales tejidos en telar de cintura con motivos en rojo, azul y verde que cuentan la cosmovisión mazahua. Los talleres de la cabecera venden directo a visitantes.",
     "img/artesanias/bordado.jpg"),
    ("Alfarería de barro", "alfareria-barro", "Modelado y cocimiento",
     "Ollas, cazuelas y figuras decorativas modeladas con barro de la región y cocidas en hornos de leña, una tradición familiar que pasa de madres a hijas.",
     "img/artesanias/barro.jpg"),
    ("Tallado en madera", "tallado-madera", "Talla y acabado",
     "Máscaras, juguetes y utensilios tallados en madera de pino por artesanos de las comunidades del municipio.",
     "img/artesanias/madera.jpg"),
    ("Joyería y chaquira", "joyeria-chaquira", "Enchaquirado",
     "Collares, aretes y pulseras de chaquira con diseños contemporáneos inspirados en los trajes de gala mazahuas.",
     "img/artesanias/chaquira.jpg"),
    ("Bordados mazahuas", "bordados-mazahuas", "Bordado a mano",
     "Morrales, bolsas y prendas bordadas a mano con flores y motivos mazahuas en hilos de colores vivos. Cada pieza tarda días de trabajo y ninguna es igual a otra.",
     "img/artesanias/bordados.jpg"),
]

TRADICIONES = [
    ("Fiesta patronal de San Miguel Arcángel", "fiesta-san-miguel", 9,
     "La celebración más importante del municipio: procesiones, castillos, música de viento y danzas concheras que llenan la cabecera durante más de una semana.",
     "img/galeria/fiestas.jpg"),
    ("Día de Muertos en la sierra", "dia-de-muertos", 11,
     "Las comunidades adornan sus panteones con flores de cempasúchil, arcos de carrizo y pan de muerto; la noche del 1 de noviembre la sierra brilla con velas y el 2 de noviembre la feria de Loma de Juárez llena la calle de juegos y color.",
     "img/tradiciones/dia-de-muertos.jpg"),
    ("Feria de la Barbacoa", "feria-de-la-barbacoa", 11,
     "Cada 2 de noviembre el pueblo celebra su feria de la barbacoa: borrego cocido lento en horno de leña, consomé caldoso y artesanías, en una fiesta que reúne a toda la comunidad.",
     "img/tradiciones/feria-de-la-barbacoa.jpg"),
    ("Mercado y tianguis dominical", "tianguis-dominical", 1,
     "Cada domingo las familias mazahuas bajan al tianguis con textiles, fruta de la región, mole y dulces artesanales: el mejor lugar para escuchar mazahua y otomí.",
     "img/tradiciones/tianguis-dominical.jpg"),
    ("Semana Santa entre los pinos", "semana-santa", 4,
     "Representaciones de la pasión, visitas a los siete templos y convivios familiares en las casas de campo del municipio.",
     "img/galeria/pueblo.jpg"),
    ("Feria de la trucha", "feria-de-la-trucha", 12,
     "Celebración gastronómica en torno a la trucha criada en la región: ahumada, en papillote, al mojo de ajo y hasta en tacos.",
     "img/tradiciones/feria-de-la-trucha.jpg"),
]

FOTOS = [
    ("Entre pinos y musgo", "El bosque que rodea la Villa", "img/galeria/bosque-musgo.jpg", "alta"),
    ("El pinabete de la plaza", "Navidad en la Villa", "img/galeria/pinabete.jpg", "media"),
    ("Masa de maíz hecha a mano", "Tradición viva en la cocina", "img/galeria/masa.jpg", "media"),
    ("Ceremonia tradicional", "Las raíces mazahuas siguen vivas", "img/galeria/ceremonia.jpg", "alta"),
    ("Las pozas de la Villa", "Aguas naturales para chapuzear", "img/galeria/pozas.jpg", "media"),
    ("Truchas de la región", "Frescas de los criaderos", "img/galeria/truchas.jpg", "corta"),
    ("Fiestas de la Villa", "Comida comunitaria y convivio", "img/galeria/fiestas.jpg", "media"),
    ("Vistas del pueblo", "Los techos entre los pinos", "img/galeria/pueblo.jpg", "corta"),
    ("Dulces de la región", "Copitas con nuez y azúcar", "img/galeria/dulces-region.jpg", "corta"),
    ("Telar de cintura", "Manos que tejen la historia", "img/galeria/telar.jpg", "media"),
    ("El castillo artesanal", "Tradición pirotécnica de la fiesta", "img/galeria/castillo.jpg", "media"),
]


class Command(BaseCommand):
    help = "Pobla la base de datos con contenido demostrativo de Villa de Allende."

    def handle(self, *args, **options):
        anfitrion, _ = User.objects.get_or_create(
            username="anfitrion",
            defaults={"first_name": "María", "last_name": "Hernández", "email": "anfitrion@demo.mx"},
        )
        anfitrion.set_password("villa2024")
        anfitrion.save()

        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={"first_name": "Admin", "email": "admin@demo.mx", "is_staff": True, "is_superuser": True},
        )
        admin.set_password("villa2024")
        admin.is_staff = True
        admin.is_superuser = True
        admin.save()

        for nombre, slug, cat, precio, cap, hab, banos, dest, desc, img in ALOJAMIENTOS:
            Alojamiento.objects.update_or_create(
                slug=slug,
                defaults={
                    "nombre": nombre, "categoria": cat, "descripcion": desc,
                    "precio_noche": precio, "capacidad": cap, "habitaciones": hab,
                    "banos": banos, "imagen": img, "destacado": dest, "anfitrion": anfitrion,
                },
            )

        COORDENADAS = {
            "laguna-de-la-villa": (19.3405, -100.2118),
            "mirador-cerro": (19.3722, -100.1285),
            "sierra-nanchititla": (18.9831, -100.2822),
            "malecon-local": (19.3712, -100.1265),
            "cascadas-cercanas": (19.2988, -100.1788),
            "parroquia-san-miguel": (19.3739, -100.1249),
            # --- lugares del proyecto Raíces Allende ---
            "chalmita-san-ildefonso": (19.3420, -100.0980),
            "plaza-principal": (19.3745, -100.1332),
            "monarca-santa-teresa": (19.3340, -100.1750),
            "valle-escondido": (19.3870, -100.1180),
            "la-charca": (19.3900, -100.1580),
        }
        # limpiar el registro con el nombre/slug anterior de la laguna
        LugarTuristico.objects.filter(slug="laguna-de-villa-victoria").delete()

        for nombre, slug, cat, desc, img, dest in LUGARES:
            lat, lng = COORDENADAS.get(slug, (None, None))
            LugarTuristico.objects.update_or_create(
                slug=slug,
                defaults={"nombre": nombre, "categoria": cat, "descripcion": desc, "imagen": img,
                          "destacado": dest, "lat": lat, "lng": lng},
            )

        # asegura coordenadas también en bases ya sembradas
        for slug, (lat, lng) in COORDENADAS.items():
            LugarTuristico.objects.filter(slug=slug).update(lat=lat, lng=lng)

        for nombre, slug, tecnica, desc, img in ARTESANIAS:
            Artesania.objects.update_or_create(
                slug=slug,
                defaults={"nombre": nombre, "tecnica": tecnica, "descripcion": desc, "imagen": img},
            )

        for nombre, slug, mes, desc, img in TRADICIONES:
            Tradicion.objects.update_or_create(
                slug=slug,
                defaults={"nombre": nombre, "mes": mes, "descripcion": desc, "imagen": img},
            )

        # limpiar fotos ilustradas viejas y entradas renombradas
        Foto.objects.filter(imagen__in=[
            "img/galeria/atardecer.jpg", "img/galeria/mercado.jpg",
            "img/galeria/selva-noche.jpg", "img/galeria/deporte-acuatico.jpg",
            "img/galeria/dulces.jpg",
        ]).delete()
        Foto.objects.filter(titulo="Pinar bajo la bruma").delete()

        for titulo, desc, img, alto in FOTOS:
            Foto.objects.update_or_create(
                titulo=titulo,
                defaults={"descripcion": desc, "imagen": img, "alto": alto},
            )

        if not Reserva.objects.exists():
            viajero, _ = User.objects.get_or_create(
                username="viajero",
                defaults={"first_name": "Luis", "email": "viajero@demo.mx"},
            )
            viajero.set_password("villa2024")
            viajero.save()
            c1 = Alojamiento.objects.get(slug="cabana-lago")
            c2 = Alojamiento.objects.get(slug="cabana-bosque")
            hoy = timezone.localdate()
            Reserva.objects.create(
                alojamiento=c1, huesped=viajero,
                entrada=hoy + timedelta(days=10), salida=hoy + timedelta(days=14),
                personas=4, estado=Reserva.Estado.CONFIRMADA,
            )
            Reserva.objects.create(
                alojamiento=c2, huesped=viajero,
                entrada=hoy + timedelta(days=30), salida=hoy + timedelta(days=32),
                personas=2, estado=Reserva.Estado.PENDIENTE,
            )

        usuario_demo = User.objects.filter(username="viajero").first()
        from django.utils import timezone as _tz
        import datetime as _dt
        for seccion, destino, nombre, texto, dias_atras in COMENTARIOS_DEMO:
            existente = Comentario.objects.filter(
                seccion=seccion, destino=destino, nombre=nombre,
            ).first()
            if existente is None:
                comentario = Comentario.objects.create(
                    seccion=seccion, destino=destino, nombre=nombre,
                    texto=texto,
                    usuario=usuario_demo if nombre == "Luis" else None,
                    visible=True,
                )
                # fecha de publicación realista (auto_now_add pone "hoy")
                fecha = _tz.now() - _dt.timedelta(days=dias_atras, hours=dias_atras % 7)
                Comentario.objects.filter(pk=comentario.pk).update(creado=fecha)

        self.stdout.write(self.style.SUCCESS(
            f"Datos demo listos · usuarios: admin / villa2024 · viajero / villa2024 · anfitrion / villa2024"
        ))


# (sección, destino, nombre, texto, días hacia atrás de la publicación)
COMENTARIOS_DEMO = [
    ("turismo", "", "Luis", "El mirador al atardecer es otro nivel, lleven cámara y suéter.", 92),
    ("turismo", "", "Marifer", "La trucha ahumada del malecón… no la supera nada. 🔥", 61),
    ("artesanias", "", "Carlos", "Compré un quexquémitl directo con las artesanas, calidad hermosa.", 45),
    ("historia", "", "Ana", "Me encantó la línea del tiempo, la historia del embalse es fascinante.", 30),
    ("tradiciones", "", "Diego", "Fui a la fiesta patronal en septiembre, las danzas son impresionantes.", 17),
    ("alojamiento", "cabana-lago", "Sofía", "La terraza al amanecer no tiene precio. Repetimos seguro. 🐆", 9),
    ("alojamiento", "cabana-bosque", "Mariana", "Perfecta para desconectar; la tina exterior es mágica.", 3),
]
