// Villa de Allende — interacciones del sitio público
document.addEventListener("DOMContentLoaded", () => {
  // Menú móvil
  const toggle = document.querySelector(".nav__toggle");
  const nav = document.querySelector(".nav");
  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const abierto = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", abierto ? "true" : "false");
    });
  }

  // Cerrar avisos
  document.querySelectorAll(".flash__close").forEach((btn) => {
    btn.addEventListener("click", () => btn.closest(".flash")?.remove());
  });

  // Navbar sólido al hacer scroll sobre el hero
  const heroNav = document.querySelector(".navbar--hero");
  if (heroNav) {
    const onScroll = () => {
      heroNav.classList.toggle("navbar--solid", window.scrollY > 40);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  // Galería: lightbox simple
  const lightbox = document.createElement("div");
  lightbox.className = "lightbox";
  lightbox.innerHTML = '<button class="lightbox__close" aria-label="Cerrar">&times;</button><img alt="">';
  document.body.appendChild(lightbox);
  const lbImg = lightbox.querySelector("img");

  document.querySelectorAll(".gallery-item--zoom img").forEach((img) => {
    img.addEventListener("click", () => {
      lbImg.src = img.currentSrc || img.src;
      lbImg.alt = img.alt;
      lightbox.classList.add("is-open");
    });
  });
  lightbox.addEventListener("click", () => lightbox.classList.remove("is-open"));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") lightbox.classList.remove("is-open");
  });
});
