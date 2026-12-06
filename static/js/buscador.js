/* ==========================================================
   BUSCADOR GLOBAL — dropdown en vivo en la navbar
   ========================================================== */
(function () {
  "use strict";

  var form = document.querySelector(".buscador");
  if (!form) return;

  var API = form.dataset.api || "/api/buscar/";
  var input = form.querySelector(".buscador__input");
  var panel = document.getElementById("buscador-panel");
  var timer = null;
  var items = [];
  var activo = -1;

  function cerrar() {
    panel.hidden = true;
    panel.innerHTML = "";
    items = [];
    activo = -1;
  }

  function resaltar(texto, q) {
    var i = texto.toLowerCase().indexOf(q.toLowerCase());
    if (i < 0) return texto;
    return texto.slice(0, i) + "<mark>" + texto.slice(i, i + q.length) + "</mark>" + texto.slice(i + q.length);
  }

  function render(resultados, q) {
    panel.innerHTML = "";
    items = [];
    activo = -1;
    if (!resultados.length) {
      panel.innerHTML =
        '<div class="buscador__vacio">Sin resultados para “' +
        q.replace(/[<>&]/g, "") + '”. Prueba con “cabaña”, “laguna” o “mazahua”.</div>';
      panel.hidden = false;
      return;
    }
    resultados.forEach(function (r) {
      var a = document.createElement("a");
      a.className = "buscador__item";
      a.href = r.url;
      a.innerHTML =
        '<span class="buscador__item-icono">' + r.icono + "</span>" +
        '<span class="buscador__item-texto">' +
          '<strong>' + resaltar(r.titulo, q) + "</strong>" +
          "<small>" + r.grupo + " · " + r.detalle.replace(/[<>&]/g, "") + "</small>" +
        "</span>";
      panel.appendChild(a);
      items.push(a);
    });
    panel.hidden = false;
  }

  function marcarActivo() {
    items.forEach(function (el, i) { el.classList.toggle("is-activo", i === activo); });
    if (activo >= 0) items[activo].scrollIntoView({ block: "nearest" });
  }

  function consultar() {
    var q = input.value.trim();
    if (q.length < 2) { cerrar(); return; }
    fetch(API + "?q=" + encodeURIComponent(q))
      .then(function (r) { return r.json(); })
      .then(function (data) { render(data.resultados || [], q); })
      .catch(cerrar);
  }

  input.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(consultar, 220);
  });

  input.addEventListener("focus", function () { if (input.value.trim().length >= 2) consultar(); });

  input.addEventListener("keydown", function (e) {
    if (panel.hidden) return;
    if (e.key === "ArrowDown") { e.preventDefault(); activo = Math.min(activo + 1, items.length - 1); marcarActivo(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); activo = Math.max(activo - 1, 0); marcarActivo(); }
    else if (e.key === "Enter" && activo >= 0) { e.preventDefault(); items[activo].click(); }
    else if (e.key === "Escape") { cerrar(); input.blur(); }
  });

  document.addEventListener("click", function (e) {
    if (!form.contains(e.target)) cerrar();
  });

  // atajo de teclado: "/" enfoca el buscador
  document.addEventListener("keydown", function (e) {
    var enCampo = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName);
    if (e.key === "/" && !enCampo) {
      e.preventDefault();
      input.focus();
      input.select();
    }
  });
})();
