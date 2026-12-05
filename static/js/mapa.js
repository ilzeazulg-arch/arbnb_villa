/* ============================================================
   mapa.js — Mapa de Villa de Allende, Edo. de México (Leaflet).
   Capas estilo Google: Mapa / Satélite / Híbrido, escala,
   popups personalizados y ubicación del visitante en vivo.
   Tiles: OpenStreetMap (mirror FOSSGIS) + Esri. Sin API keys.
   ============================================================ */
(function () {
  "use strict";
  const contenedor = document.getElementById("mapa-villa");
  if (!contenedor) return;
  if (typeof L === "undefined") {
    // el CDN no cargó (sin internet, bloqueador, etc.)
    contenedor.innerHTML =
      '<p style="padding:2rem;text-align:center;color:#5a6b60">' +
      "No se pudo cargar el mapa (revisa tu conexión). 🗺️</p>";
    return;
  }

  const lugares = window.LUGARES_MAPA || [];
  const CENTRO = [19.3733, -100.1272]; // pueblo de Villa de Allende, Edo. de México
  const ZOOM_INICIO = 14;

  const mapa = L.map(contenedor, {
    scrollWheelZoom: false,
    zoomControl: false, // lo agregamos abajo con posición Google
  }).setView(CENTRO, ZOOM_INICIO);

  /* ---------- capas base (estilo Google Maps, sin API key) ---------- */
  // Mapa: mirror de OpenStreetMap operado por FOSSGIS (permite apps web)
  const capaMapa = L.tileLayer("https://tile.openstreetmap.de/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> · <a href="https://fossgis.de">FOSSGIS</a>',
  });
  // Satélite: imágenes reales de Esri/Maxar
  const capaSatelite = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
      maxZoom: 18,
      attribution: "Imágenes &copy; Esri, Maxar, Earthstar Geographics",
    }
  );
  // Híbrido: satélite + nombres de calles y lugares
  const capaEtiquetas = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}", {
      maxZoom: 18,
    }
  );
  const capaHibrido = L.layerGroup([capaSatelite, capaEtiquetas]);

  capaMapa.addTo(mapa);

  /* ---------- controles estilo Google ---------- */
  L.control.zoom({ position: "bottomright" }).addTo(mapa);
  L.control.scale({ imperial: false, position: "bottomleft" }).addTo(mapa);
  L.control.layers(
    { "🗺️ Mapa": capaMapa, "🛰️ Satélite": capaSatelite, "🛰️ Híbrido": capaHibrido },
    {},
    { position: "topright", collapsed: false }
  ).addTo(mapa);

  /* ---------- letrero del municipio ---------- */
  const letrero = L.divIcon({
    className: "mapa-letrero",
    html: '<span class="mapa-letrero__txt">Villa de Allende · Edo. de México</span>',
    iconSize: [0, 0],
  });
  L.marker(CENTRO, { icon: letrero, interactive: false }).addTo(mapa);

  /* ---------- marcadores de lugares ---------- */
  const grupo = L.featureGroup().addTo(mapa);
  const iconoVerde = L.divIcon({
    className: "mapa-pin",
    html: '<span class="mapa-pin__punto"></span>',
    iconSize: [26, 26],
    iconAnchor: [13, 13],
  });

  let marcadorUsuario = null;
  let circuloPrecision = null;

  lugares.forEach((l) => {
    const m = L.marker([l.lat, l.lng], { icon: iconoVerde, riseOnHover: true }).addTo(grupo);
    m.bindPopup(
      "<div class='popup-lugar'>" +
      "<strong>" + l.nombre + "</strong>" +
      "<span class='popup-lugar__chip'>" + l.categoria + "</span>" +
      "</div>"
    );
  });

  /* ---------- ubicación en vivo ---------- */
  function pintarUsuario(lat, lng, precision) {
    if (marcadorUsuario) mapa.removeLayer(marcadorUsuario);
    if (circuloPrecision) mapa.removeLayer(circuloPrecision);
    marcadorUsuario = L.marker([lat, lng], {
      icon: L.divIcon({
        className: "mapa-pin mapa-pin--yo",
        html: '<span class="mapa-pin__punto mapa-pin__punto--yo"></span>',
        iconSize: [26, 26],
        iconAnchor: [13, 13],
      }),
    }).addTo(mapa);
    marcadorUsuario.bindPopup("¡Estás aquí! 📍").openPopup();
    circuloPrecision = L.circle([lat, lng], {
      radius: Math.min(precision || 50, 500),
      color: "#1f8a4c", weight: 1, fillColor: "#1f8a4c", fillOpacity: .12,
    }).addTo(mapa);
    mapa.setView([lat, lng], 14, { animate: true });
  }

  const btn = document.getElementById("mapa-ubicacion");
  const estado = document.getElementById("mapa-estado");

  if (btn) {
    btn.addEventListener("click", () => {
      if (!navigator.geolocation) {
        estado.textContent = "Tu navegador no soporta geolocalización.";
        return;
      }
      estado.textContent = "Buscando tu ubicación…";
      navigator.geolocation.watchPosition(
        (pos) => {
          pintarUsuario(pos.coords.latitude, pos.coords.longitude, pos.coords.accuracy);
          estado.textContent = "Ubicación en vivo activa 🟢 — muévete y el mapa te sigue.";
        },
        () => {
          estado.textContent = "No pudimos obtener tu ubicación (revisa los permisos).";
        },
        { enableHighAccuracy: true, maximumAge: 5000 }
      );
    });
  }

  // recalcular tamaño cuando cambie el layout (animaciones, resize, pestañas)
  const recalcular = () => mapa.invalidateSize();
  window.addEventListener("load", recalcular);
  window.addEventListener("resize", recalcular);
  setTimeout(recalcular, 600);
  setTimeout(recalcular, 1200);
})();
