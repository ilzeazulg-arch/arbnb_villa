/* ============================================================
   chatbot.js — Temix, el leopardo guía de Villa de Allende 🐆
   Asistente basado en reglas (sin servidor), con datos vivos de
   /api/asistente/alojamientos/.
   ============================================================ */
(function () {
  "use strict";

  const raiz = document.getElementById("temix");
  if (!raiz) return;

  const btnAbrir = document.getElementById("temix-abrir");
  const btnCerrar = document.getElementById("temix-cerrar");
  const panel = document.getElementById("temix-panel");
  const caja = document.getElementById("temix-mensajes");
  const chipsCaja = document.getElementById("temix-chips");
  const form = document.getElementById("temix-form");
  const entrada = document.getElementById("temix-entrada");
  const burbuja = document.getElementById("temix-burbuja");

  const nombreUsuario = (raiz.dataset.usuario || "").trim();

  const SALUDOS_INICIALES =
    (nombreUsuario
      ? "¡Hola, <strong>" + escapar(nombreUsuario) + "</strong>! ¡Bienvenido a <strong>Villa de Allende</strong>! 🐆<br>"
      : "¡Hola! ¡Bienvenido a <strong>Villa de Allende</strong>! 🐆<br>" +
        "Soy <strong>Temix</strong>, el leopardo guía de la Villa.<br>") +
    (nombreUsuario ? "Soy <strong>Temix</strong>, tu guía en la Villa.<br>" : "") +
    "Pregúntame por <strong>alojamientos</strong>, <strong>precios</strong>, " +
    "<strong>qué hacer</strong>, <strong>artesanías</strong>, <strong>tradiciones</strong> o cómo <strong>reservar</strong>. ¡Estoy para ayudarte!";

  function escapar(t) {
    const d = document.createElement("div");
    d.textContent = t;
    return d.innerHTML;
  }

  const CHIPS = [
    "Ver alojamientos",
    "¿Cuánto cuesta?",
    "Qué puedo hacer",
    "Tradiciones y fiestas",
    "¿Cómo reservo?",
    "¿Dónde puedo comer?",
    "¿Qué clima hace?",
    "¿Puedo ir con niños?",
    "¿Aceptan mascotas?",
    "¿Cómo llego desde CDMX?",
    "¿Qué compro de recuerdo?",
    "¿Quién eres, Temix?",
  ];

  function normalizar(t) {
    return t.toLowerCase()
      .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
      .replace(/[¿?¡!.,;:]/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function tiene(t, palabras) {
    return palabras.some((p) => new RegExp("(^| )" + p + "( |$)|" + p).test(t));
  }

  /* ---------- render ---------- */
  function scrollAbajo() { caja.scrollTop = caja.scrollHeight; }

  function msgTemix(html) {
    const d = document.createElement("div");
    d.className = "temix__msg temix__msg--temix";
    d.innerHTML = html;
    caja.appendChild(d);
    scrollAbajo();
  }

  function msgHumano(texto) {
    const d = document.createElement("div");
    d.className = "temix__msg temix__msg--humano";
    d.textContent = texto;
    caja.appendChild(d);
    scrollAbajo();
  }

  function escribiendo(cb, retardo) {
    const d = document.createElement("div");
    d.className = "temix__msg temix__msg--temix";
    d.innerHTML = '<span class="temix__escribiendo"><i></i><i></i><i></i></span>';
    caja.appendChild(d);
    scrollAbajo();
    setTimeout(() => { d.remove(); cb(); }, retardo || 700);
  }

  function renderChips(lista) {
    chipsCaja.innerHTML = "";
    lista.forEach((txt) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "temix__chip";
      b.textContent = txt;
      b.addEventListener("click", () => { msgHumano(txt); responder(txt); });
      chipsCaja.appendChild(b);
    });
  }

  function link(url, texto) { return '<a href="' + url + '">' + texto + "</a>"; }

  /* ---------- respuestas ---------- */
  function responder(entradaTexto) {
    const t = normalizar(entradaTexto);
    renderChips(CHIPS);

    if (tiene(t, ["hola", "buenas", "saludos", "hey", "que tal"]) && t.length < 18) {
      return msgTemix("¡Hola, viajero! 🌲 ¿En qué te ayudo hoy? Puedo contarte de alojamientos, turismo, artesanías o fiestas de la Villa.");
    }
    if (tiene(t, ["quien eres", "que eres", "temix", "cecytem", "leopardo"])) {
      return msgTemix(
        "¡Soy <strong>Temix</strong>! 🐆 Un leopardo orgulloso de la sierra, vestido con mi playera verde <strong>CECyTEM</strong>. " +
        "Me dieron la misión de guiarte por Villa de Allende: estancias, laguna, bosques y cultura mazahua. ¡Pregúntame lo que quieras!"
      );
    }
    if (tiene(t, ["alojamiento", "alojamientos", "cabana", "cabaña", "donde dormir", "hospedaje", "cuartos", "cuarto"])) {
      return escribiendo(() => {
        fetch("/api/asistente/alojamientos/")
          .then((r) => r.json())
          .then((data) => {
            const items = data.alojamientos.slice(0, 4).map(
              (a) => "<li>" + link("/alojamientos/" + a.slug + "/", a.nombre) +
                     " — $" + a.precio + " MXN · " + a.categoria + " · hasta " + a.capacidad + " pax</li>"
            ).join("");
            msgTemix("Estas son nuestras estancias, de la más económica a la más premium:<ul>" + items + "</ul>" +
                     "¿Quieres ver todas? " + link("/alojamientos/", "Explorar alojamientos"));
          })
          .catch(() => msgTemix("Ups, no pude consultar el catálogo ahora. Inténtalo de nuevo o visita " + link("/alojamientos/", "Alojamientos")));
      }, 900);
    }
    if (tiene(t, ["precio", "cuesta", "costo", "barato", "tarifa", "cuanto"])) {
      return escribiendo(() => {
        fetch("/api/asistente/alojamientos/")
          .then((r) => r.json())
          .then((data) => {
            const masBarato = data.alojamientos[0];
            msgTemix(
              "Las tarifas van de <strong>$" + masBarato.precio + " MXN</strong> (la más accesible: " +
              masBarato.nombre + ") hasta cabañas premium de ~$2,400 MXN por noche. " +
              "Todas incluyen equipamiento completo y recomendaciones del anfitrión. " + link("/alojamientos/", "Compara precios aquí")
            );
          })
          .catch(() => msgTemix("No pude consultar precios ahorita, pero en " + link("/alojamientos/", "Alojamientos") + " los tienes todos."));
      }, 900);
    }
    if (tiene(t, ["reserv", "reserva", "reservar", "fecha", "fechas", "disponibilidad", "book"])) {
      return msgTemix(
        "Reservar es facilísimo: 🗓️<ul>" +
        "<li>Elige tu estancia en " + link("/alojamientos/", "Alojamientos") + "</li>" +
        "<li>Entra a tu cuenta (o " + link("/registro", "crea una gratis") + ")</li>" +
        "<li>Pick fechas y número de personas en el panel de reserva</li></ul>" +
        "El anfitrión confirmará tu solicitud. ¡Sin cargos por reservar!"
      );
    }
    if (tiene(t, ["turismo", "hacer", "actividad", "actividades", "lugar", "lugares", "visitar", "laguna", "lago", "mirador", "bosque", "cascada", "senderismo"])) {
      return msgTemix(
        "¡Hay de todo! 🏞️<ul>" +
        "<li><strong>Laguna de Villa Victoria</strong>: lanchas, kayak y pesca de trucha</li>" +
        "<li><strong>Mirador del Cerro de la Cruz</strong>: vista 360° al atardecer</li>" +
        "<li><strong>Sierra de Nanchititla</strong>: senderismo, campismo y estrellas</li>" +
        "<li><strong>Malecón</strong>: trucha ahumada y el mejor paseo</li></ul>" +
        "Guía completa: " + link("/turismo/", "Turismo en la Villa")
      );
    }
    if (tiene(t, ["artesania", "artesanias", "textil", "textiles", "barro", "ceramica", "taller", "mazahua", "souvenir", "recuerdo"])) {
      return msgTemix(
        "La artesanía mazahua es una joya 🧶<ul>" +
        "<li><strong>Textiles en telar de cintura</strong>: quexquémitl y morrales</li>" +
        "<li><strong>Alfarería de barro</strong> cocido en horno de leña</li>" +
        "<li><strong>Tallado en madera</strong> y joyería de chaquira</li></ul>" +
        "Puedes visitar los talleres en la cabecera: " + link("/artesanias/", "Artesanías")
      );
    }
    if (tiene(t, ["tradicion", "tradiciones", "fiesta", "fiestas", "celebracion", "patronal", "muertos", "feria"])) {
      return msgTemix(
        "El calendario de la Villa está vivo 🎉<ul>" +
        "<li><strong>Septiembre</strong>: Fiesta patronal de San Miguel Arcángel (danzas y castillos)</li>" +
        "<li><strong>Noviembre</strong>: Día de Muertos con cempasúchil en la sierra</li>" +
        "<li><strong>Diciembre</strong>: Feria de la Trucha</li></ul>" +
        "Más fechas: " + link("/tradiciones/", "Tradiciones")
      );
    }
    if (tiene(t, ["historia", "fundacion", "antiguo", "origen", "allende", "metepec"])) {
      return msgTemix(
        "¡La historia es fascinante! 📜 Nacimos como congregación de <strong>San Miguel Metepec (1534)</strong>, " +
        "y en 1868 tomamos el nombre de <strong>Ignacio Allende</strong>, héroe insurgente. En 1947 la presa " +
        "Alzate creó la laguna que transformó la región. Timeline completo: " + link("/historia/", "Historia")
      );
    }
    if (tiene(t, ["galeria", "foto", "fotos", "imagenes"])) {
      return msgTemix("Te invito a ver las postales de la Villa 📸 " + link("/galeria/", "Galería"));
    }
    if (tiene(t, ["como llego", "llegar", "distancia", "toluca", "cdmx", "ciudad de mexico", "valle de bravo", "carretera", "auto", "manejar"])) {
      return msgTemix(
        "🚗 <strong>Desde Toluca</strong>: ~1 h 40 min por Toluca–Valle de Bravo, desviándote en San Juan Atequezca. " +
        "<strong>Desde CDMX</strong>: ~2 h 30 min por la México–Toluca. " +
        "<strong>De Valle de Bravo</strong>: ¡solo 30 min! Más detalles en " + link("/turismo/", "Turismo")
      );
    }
    if (tiene(t, ["gracias", "genial", "excelente", "perfecto", " cool", "padre", "chido"])) {
      return msgTemix("¡Con gusto! 🐆 Si necesitas algo más, aquí ando ronroneando en la esquina. Buen viaje ✨");
    }
    if (tiene(t, ["adios", "bye", "nos vemos", "hasta luego"])) {
      return msgTemix("¡Hasta pronto, viajero! Que la sierra te acompañe 🌄 Puedes reservar cuando quieras: " + link("/reservar/", "Reservar"));
    }
    /* ---------- temas extra ---------- */
    if (tiene(t, ["comer", "comida", "restaurant", "restaurante", "dónde comer", "donde comer", "trucha", "comidas", "antojitos", "desayunar", "cenar"])) {
      return msgTemix(
        "¡Aquí se come riquísimo! 🍽️<ul>" +
        "<li><strong>Trucha ahumada y frita</strong> en el malecón, recién sacada de la laguna</li>" +
        "<li><strong>Quesadillas y sopes mazahuas</strong> en el mercado municipal</li>" +
        "<li><strong>Pulque curado y nieves artesanales</strong> cerca de la plaza</li></ul>" +
        "Pregunta por los puestos de doña Chole, son leyenda local 😄"
      );
    }
    if (tiene(t, ["clima", "tiempo", "llueve", "frio", "frío", "temperatura", "lleva", "maleta", "empacar", "vestir", "ropa"])) {
      return msgTemix(
        "En la Villa tenemos clima de montaña ⛰️<ul>" +
        "<li><strong>Días</strong>: templados (18–24 °C), ideales para caminar</li>" +
        "<li><strong>Noches</strong>: frescas todo el año (8–12 °C), lleva suéter o chamarra</li>" +
        "<li><strong>Nov–Feb</strong>: madrugadas heladas; <strong>Jun–Sep</strong>: lluvias por la tarde</li></ul>" +
        "Consejo de leopardo: impermeable ligero y Tenis cómodos siempre 🎒"
      );
    }
    if (tiene(t, ["niño", "niños", "ninos", "familia", "familiar", "peques", "hijos"])) {
      return msgTemix(
        "¡Los peques la pasan increíble! 👨‍👩‍👧‍👦<ul>" +
        "<li>Paseo en <strong>lancha por la laguna</strong> (con chaleco incluido)</li>" +
        "<li><strong>Malecón</strong> con juegos y espacio para correr</li>" +
        "<li>En la fiesta patronal: <strong>juegos mecánicos</strong> y dulces</li></ul>" +
        "Las cabañas tienen capacidad familiar de hasta 8 personas. " + link("/alojamientos/", "Ver cuáles")
      );
    }
    if (tiene(t, ["mascota", "mascotas", "perro", "gato", "pet friendly", "perrito"])) {
      return msgTemix(
        "¡Guau, claro que sí! 🐕 Varias cabañas son <strong>pet friendly</strong> " +
        "(pide confirmación al anfitrión al reservar). En el bosque y el malecón " +
        "tu peludito es bienvenido con correa. Yo, como buen gato grande, apruebo 🐆"
      );
    }
    if (tiene(t, ["comprar", "recuerdo", "souvenir", "regalo", "que compro", "que llevar", "mercado", "tianguis"])) {
      return msgTemix(
        "Souvenirs con alma mazahua 🎁<ul>" +
        "<li><strong>Quexquémitl tejido</strong> en telar de cintura</li>" +
        "<li><strong>Piezas de barro</strong> cocidas en horno de leña</li>" +
        "<li><strong>Joyería de chaquira</strong> hecha a mano</li></ul>" +
        "El <strong>tianguis dominical</strong> es el mejor lugar: " + link("/artesanias/", "Conoce las artesanías")
      );
    }
    if (tiene(t, ["cajero", "banco", "dinero", "efectivo", "tarjeta", "pago", "atm"])) {
      return msgTemix(
        "💳 En la cabecera hay cajeros (bancomer y mercado pagos) y tiendas que aceptan tarjeta, " +
        "pero en el malecón y los talleres <strong>recomiendo efectivo</strong>. " +
        "Las reservas del sitio no requieren pago en línea: pagas con tu anfitrión."
      );
    }
    if (tiene(t, ["gasolinera", "gasolina", "pemex", "hospital", "farmacia", "medico", "médico", "emergencia", "seguridad", "seguro"])) {
      return msgTemix(
        "🚑 Datos útiles:<ul>" +
        "<li><strong>Gasolinera</strong> sobre la carretera a Valle de Bravo</li>" +
        "<li><strong>Centro de salud</strong> en la cabecera; hospital cercano en Valle de Bravo (30 min)</li>" +
        "<li><strong>Emergencias</strong>: 911 en todo México</li></ul>" +
        "La Villa es tranquila, pero como siempre: cuida tus cosas y disfruta con calma 🌿"
      );
    }
    if (tiene(t, ["mapa", "ubicacion", "ubicación", "donde queda", "dónde queda", "ubicado"])) {
      return msgTemix(
        "📍 Tenemos un mapa interactivo con satélite y tu ubicación en vivo: " + link("/turismo/", "Míralo en Turismo") +
        ". Villa de Allende está al suroeste del Estado de México, entre Toluca y Valle de Bravo 🗺️"
      );
    }
    if (tiene(t, ["contacto", "telefono", "teléfono", "correo", "email", "duda", "ayuda humana", "hablar con alguien"])) {
      return msgTemix(
        "¡Claro! Escríbenos desde " + link("/contacto/", "Contacto") +
        " 📮 o al WhatsApp <strong>56 1553 5795</strong>. Respondemos en menos de 24 horas ⏱️"
      );
    }
    msgTemix(
      "Mmm, esa no me la sé todavía 😅 pero sí sé mucho de:<ul>" +
      "<li>" + link("/alojamientos/", "Alojamientos y precios") + "</li>" +
      "<li>" + link("/turismo/", "Qué hacer") + "</li>" +
      "<li>" + link("/artesanias/", "Artesanías") + "</li>" +
      "<li>" + link("/tradiciones/", "Fiestas y tradiciones") + "</li></ul>" +
      "¿De cuál te cuento?"
    );
  }

  /* ---------- interacción ---------- */
  function abrir() {
    panel.hidden = false;
    raiz.setAttribute("aria-abierto", "true");
    if (!caja.dataset.saludo) {
      msgTemix(SALUDOS_INICIALES);
      renderChips(CHIPS);
      caja.dataset.saludo = "1";
    }
    entrada.focus();
  }
  function cerrar() {
    panel.hidden = true;
    raiz.setAttribute("aria-abierto", "false");
    if (burbuja) burbuja.textContent = "¡Aquí estoy!";
  }

  btnAbrir.addEventListener("click", abrir);
  btnCerrar.addEventListener("click", cerrar);
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const texto = entrada.value.trim();
    if (!texto) return;
    msgHumano(texto);
    entrada.value = "";
    responder(texto);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !panel.hidden) cerrar();
  });

  // esconde la burbuja tras unos segundos
  setTimeout(() => { if (burbuja) burbuja.style.opacity = "0"; }, 9000);
})();
