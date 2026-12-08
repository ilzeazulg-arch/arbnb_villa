/* ==========================================================
   COMUNIDADES — lógica del explorador de tarjetas
   ========================================================== */
(function () {
  "use strict";

  var mazo = document.getElementById("com-mazo");
  if (!mazo) return;

  var tarjetas = Array.prototype.slice.call(mazo.querySelectorAll(".com-card"));
  var contPuntos = document.getElementById("com-puntos");
  var btnPrev = document.getElementById("com-prev");
  var btnNext = document.getElementById("com-next");
  var total = tarjetas.length;
  var actual = 0;

  // puntos
  var puntos = [];
  tarjetas.forEach(function (_, i) {
    var p = document.createElement("button");
    p.className = "com-punto";
    p.setAttribute("aria-label", "Ir a la comunidad " + (i + 1));
    p.addEventListener("click", function () { ir(i); });
    contPuntos.appendChild(p);
    puntos.push(p);
  });

  function diferencia(idx) {
    // distancia circular más corta (-total/2 .. total/2)
    var d = idx - actual;
    if (d > total / 2) d -= total;
    if (d < -total / 2) d += total;
    return d;
  }

  function pintar() {
    tarjetas.forEach(function (card, idx) {
      var d = diferencia(idx);
      var pos;
      if (d === 0) pos = "0";
      else if (d === -1) pos = "-1";
      else if (d === 1) pos = "1";
      else if (d === -2) pos = "-2";
      else if (d === 2) pos = "2";
      else pos = "far";
      card.dataset.pos = pos;
      card.setAttribute("aria-hidden", pos === "far" ? "true" : "false");
    });
    puntos.forEach(function (p, i) {
      p.classList.toggle("is-activo", i === actual);
    });
  }

  function ir(idx) {
    actual = ((idx % total) + total) % total;
    pintar();
    // avisar al mapa (y a otras escuchas) que cambió la comunidad activa
    document.dispatchEvent(new CustomEvent("com:cambio", { detail: { idx: actual } }));
  }

  // el mapa (u otros) pueden pedir traer una tarjeta al centro
  document.addEventListener("com:ir", function (e) {
    if (typeof (e.detail || {}).idx === "number") ir(e.detail.idx);
  });

  btnPrev.addEventListener("click", function () { ir(actual - 1); });
  btnNext.addEventListener("click", function () { ir(actual + 1); });

  // clic / teclado en tarjetas laterales para traerlas al centro
  tarjetas.forEach(function (card, idx) {
    card.addEventListener("click", function () { if (idx !== actual) ir(idx); });
    card.addEventListener("keydown", function (e) {
      if (e.key === "Enter" && idx !== actual) { e.preventDefault(); ir(idx); }
    });
  });

  // flechas del teclado en toda la escena
  document.addEventListener("keydown", function (e) {
    if (e.target.closest("input, textarea, select")) return;
    if (e.key === "ArrowLeft") ir(actual - 1);
    if (e.key === "ArrowRight") ir(actual + 1);
  });

  // swipe táctil
  var x0 = null;
  mazo.addEventListener("touchstart", function (e) { x0 = e.touches[0].clientX; }, { passive: true });
  mazo.addEventListener("touchend", function (e) {
    if (x0 === null) return;
    var dx = e.changedTouches[0].clientX - x0;
    if (Math.abs(dx) > 45) ir(actual + (dx < 0 ? 1 : -1));
    x0 = null;
  }, { passive: true });

  // rotación automática suave (se pausa al interactuar)
  var auto = setInterval(function () { ir(actual + 1); }, 6000);
  function pausarAuto() {
    clearInterval(auto);
    auto = setInterval(function () { ir(actual + 1); }, 10000);
  }
  [btnPrev, btnNext, mazo, contPuntos].forEach(function (el) {
    el.addEventListener("pointerdown", pausarAuto);
  });

  pintar();
})();
