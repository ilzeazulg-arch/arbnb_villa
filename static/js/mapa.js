/* ============================================================
   mapa.js — Mapa de Villa de Allende (Leaflet), estilo Google.
   Capas: mapa / satélite / noche, control de escala, popups
   personalizados y ubicación del visitante en tiempo real.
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
  const CENTRO = [19.3733, -100.1272]; // Villa de Allende, Edo. de México

  const mapa = L.map(contenedor, {
    scrollWheelZoom: false,
    zoomControl: false, // lo agregamos abajo con posición Google
  }).setView(CENTRO, 12);

  /* ---------- capas base (estilo Google Maps) ---------- */
  const capaMapa = L.tileLayer(
    "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png", {
      maxZoom: 19, subdomains: "abcd",
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
    }
  );
  const capaSatelite = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
      maxZoom: 19,
      attribution: "Imágenes &copy; Esri, Maxar, Earthstar Geographics",
    }
  );
  const capaNoche = L.tileLayer(
    "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
      maxZoom: 19, subdomains: "abcd",
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
    }
  );
  capaMapa.addTo(mapa);

  /* ---------- controles estilo Google ---------- */
  L.control.zoom({ position: "bottomright" }).addTo(mapa);
  L.control.scale({ imperial: false, position: "bottomleft" }).addTo(mapa);
  L.control.layers(
    { "🗺️ Mapa": capaMapa, "🛰️ Satélite": capaSatelite, "🌙 Noche": capaNoche },
    {},
    { position: "topright", collapsed: false }
  ).addTo(mapa);

  /* ---------- marcadores ---------- */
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
  if (lugares.length) mapa.fitBounds(grupo.getBounds().pad(0.25));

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
    mapa.setView([lat, lng], 13, { animate: true });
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
