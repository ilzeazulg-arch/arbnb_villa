/* ==========================================================
   PERFIL — vista previa en vivo (avatar, color, nombre, bio)
   ========================================================== */
(function () {
  "use strict";

  var preview = document.getElementById("pf-preview");
  if (!preview) return;

  var pvAvatar = document.getElementById("pv-avatar");
  var pvNombre = document.getElementById("pv-nombre");
  var pvCiudad = document.getElementById("pv-ciudad");
  var pvBio = document.getElementById("pv-bio");
  var inputNombre = document.getElementById("id_first_name");
  var inputApellidos = document.getElementById("id_last_name");
  var inputCiudad = document.getElementById("id_ciudad");
  var inputBio = document.getElementById("id_bio");
  var contador = document.getElementById("pf-bio-contador");
  var form = document.querySelector(".pf-form");

  function texto(v, vacio) {
    v = (v || "").trim();
    return v ? v : vacio;
  }

  function actualizarNombre() {
    var nombre = texto(inputNombre && inputNombre.value, "") + " " + texto(inputApellidos && inputApellidos.value, "");
    nombre = nombre.trim();
    var username = preview.dataset.username || "";
    pvNombre.textContent = nombre || username;
  }

  function actualizarCiudad() {
    var c = texto(inputCiudad && inputCiudad.value, "");
    pvCiudad.textContent = c ? "📍 " + c : "";
  }

  function actualizarBio() {
    var b = texto(inputBio && inputBio.value, "");
    if (b) {
      pvBio.innerHTML = "";
      pvBio.textContent = "“" + b + "”";
    } else {
      pvBio.innerHTML = '<span class="pf-preview__bio-vacia">Aún no tienes bio… ¡escribe una! 🖊️</span>';
    }
    if (contador) contador.textContent = (inputBio ? inputBio.value.length : 0);
  }

  // avatares
  var avatares = document.querySelectorAll(".pf-avatar");
  avatares.forEach(function (label) {
    var radio = label.querySelector("input");
    radio.addEventListener("change", function () {
      avatares.forEach(function (l) { l.classList.remove("is-elegido"); });
      label.classList.add("is-elegido");
      pvAvatar.textContent = label.querySelector("span").textContent;
      pvAvatar.animate(
        [{ transform: "scale(.8)" }, { transform: "scale(1.15)" }, { transform: "scale(1)" }],
        { duration: 350, easing: "ease" }
      );
    });
  });

  // colores
  var colores = document.querySelectorAll(".pf-color");
  colores.forEach(function (label) {
    var radio = label.querySelector("input");
    radio.addEventListener("change", function () {
      colores.forEach(function (l) { l.classList.remove("is-elegido"); });
      label.classList.add("is-elegido");
      preview.dataset.color = radio.value;
    });
  });

  if (inputNombre) inputNombre.addEventListener("input", actualizarNombre);
  if (inputApellidos) inputApellidos.addEventListener("input", actualizarNombre);
  if (inputCiudad) inputCiudad.addEventListener("input", actualizarCiudad);
  if (inputBio) inputBio.addEventListener("input", actualizarBio);

  // feedback al guardar
  if (form) {
    form.addEventListener("submit", function () {
      var btn = form.querySelector(".pf-guardar");
      if (btn) {
        btn.textContent = "Guardando…";
        btn.disabled = true;
      }
    });
  }
})();
