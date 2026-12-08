/* ==========================================================
   COMUNIDADES — mapa interactivo (Leaflet) sincronizado con
   el carrusel de tarjetas: cambiar tarjeta viaja en el mapa y
   tocar un punto trae esa comunidad al centro del mazo.
   ========================================================== */
(function () {
  "use strict";

  var contenedor = document.getElementById("mapa-comunidades");
  if (!contenedor) return;
  if (typeof L === "undefined") {
    contenedor.innerHTML =
      '<p style="padding:2rem;text-align:center;color:#aebfb2">' +
      "No se pudo cargar el mapa (revisa tu conexión). \u{1F5FA}\uFE0F</p>";
    return;
  }

  var puntos = window.COMUNIDADES_MAPA || [];
  var CENTRO = [19.3733, -100.1272]; // Villa de Allende, Edo. de México
  var ZOOM_INICIO = 12; // todo el municipio a la vista

  var mapa = L.map(contenedor, {
    scrollWheelZoom: false,
    zoomControl: false,
  }).setView(CENTRO, ZOOM_INICIO);

  /* ---------- capas base (igual que el mapa de turismo) ---------- */
  var capaMapa = L.tileLayer("https://tile.openstreetmap.de/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> · <a href="https://fossgis.de">FOSSGIS</a>',
  });
  var capaSatelite = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    { maxZoom: 18, attribution: "Imágenes &copy; Esri, Maxar, Earthstar Geographics" }
  );
  var capaEtiquetas = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
    { maxZoom: 18 }
  );
  var capaHibrido = L.layerGroup([capaSatelite, capaEtiquetas]);
  capaMapa.addTo(mapa);

  L.control.zoom({ position: "bottomright" }).addTo(mapa);
  L.control.scale({ imperial: false, position: "bottomleft" }).addTo(mapa);
  L.control.layers(
    { "\u{1F5FA}\uFE0F Mapa": capaMapa, "\u{1F5F0}\uFE0F Satélite": capaSatelite, "\u{1F5F0}\uFE0F Híbrido": capaHibrido },
    {},
    { position: "topright", collapsed: false }
  ).addTo(mapa);

  /* ---------- pines de las comunidades ---------- */
  var marcadores = [];

  function icono(emoji) {
    return L.divIcon({
      className: "com-pin",
      html: '<span class="com-pin__punto">' + emoji + "</span>",
      iconSize: [34, 34],
      iconAnchor: [17, 30],
      popupAnchor: [0, -30],
    });
  }

  puntos.forEach(function (p, idx) {
    var marcador = L.marker([p.lat, p.lng], { icon: icono("\u{1F3D8}\uFE0F") }).addTo(mapa);
    marcador.bindPopup(
      '<div class="com-pop">' +
        "<strong>" + p.nombre + "</strong><br>" +
        "<span>" + p.tipo + "</span><br>" +
        "<span>\u{1F465} " + p.habitantes + " hab.</span>" +
        '<br><a href="#" class="com-pop__ver" data-idx="' + idx + '">Ver en las tarjetas \u{1F440}</a>' +
        "</div>"
    );
    marcador.on("click", function () {
      document.dispatchEvent(new CustomEvent("com:ir", { detail: { idx: idx } }));
    });
    marcadores.push(marcador);
  });

  // enlace dentro del popup también trae la tarjeta
  mapa.on("popupopen", function (e) {
    var enlace = e.popup.getElement().querySelector(".com-pop__ver");
    if (enlace) {
      enlace.addEventListener("click", function (ev) {
        ev.preventDefault();
        document.dispatchEvent(new CustomEvent("com:ir", { detail: { idx: parseInt(enlace.dataset.idx, 10) } }));
        mapa.closePopup();
      });
    }
  });

  /* ---------- sincronía carrusel → mapa ---------- */
  document.addEventListener("com:cambio", function (e) {
    var m = marcadores[e.detail.idx];
    if (!m) return;
    mapa.flyTo(m.getLatLng(), Math.max(mapa.getZoom(), 13), { duration: 0.9 });
    m.openPopup();
  });
})();
