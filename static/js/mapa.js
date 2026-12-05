/* ============================================================
   mapa.js — Mapa en tiempo real de Villa de Allende (Leaflet).
   Muestra los lugares turísticos con coordenadas y, si el
   visitante lo permite, su ubicación actual en vivo.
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

  const mapa = L.map(contenedor, { scrollWheelZoom: false }).setView(CENTRO, 12);
  // Carto/OpenStreetMap: servidores que sí permiten apps en la nube (los
  // tiles oficiales de OSM bloquean con 403 a Render/heroku/etc.)
  L.tileLayer("https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png", {
    maxZoom: 19,
    subdomains: "abcd",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
  }).addTo(mapa);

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
    const m = L.marker([l.lat, l.lng], { icon: iconoVerde }).addTo(grupo);
    m.bindPopup(
      "<strong>" + l.nombre + "</strong><br><small>" + l.categoria + "</small>"
    );
  });
  if (lugares.length) mapa.fitBounds(grupo.getBounds().pad(0.25));

  // recalcular tamaño cuando cambie el layout (animaciones, resize, pestañas)
  const recalcular = () => mapa.invalidateSize();
  window.addEventListener("load", recalcular);
  window.addEventListener("resize", recalcular);
  setTimeout(recalcular, 600);
  setTimeout(recalcular, 1200);

  const btn = document.getElementById("mapa-ubicacion");
  const estado = document.getElementById("mapa-estado");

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
})();
