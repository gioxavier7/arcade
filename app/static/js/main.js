/**
 * Ponto de entrada: comportamento global (menu, logout) e carregamento do
 * módulo da página atual, definido por <body data-page="...">.
 */
import { logout } from "./auth.js";

// Módulos de página registrados conforme forem implementados
const PAGE_MODULES = {
  home: () => import("./pages/home.js"),
  login: () => import("./pages/login.js"),
  register: () => import("./pages/register.js"),
  catalog: () => import("./pages/catalog.js"),
  game: () => import("./pages/game.js"),
  library: () => import("./pages/library.js"),
  profile: () => import("./pages/profile.js"),
  admin: () => import("./pages/admin.js"),
};

function setupNavToggle() {
  const toggle = document.querySelector(".nav-toggle");
  const nav = document.getElementById("main-nav");
  if (!toggle || !nav) return;

  const setOpen = (open) => {
    nav.classList.toggle("is-open", open);
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? "Fechar menu" : "Abrir menu");
  };

  toggle.addEventListener("click", () => setOpen(!nav.classList.contains("is-open")));

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && nav.classList.contains("is-open")) {
      setOpen(false);
      toggle.focus();
    }
  });

  // Ao voltar para desktop, garante o estado fechado do painel mobile
  window.matchMedia("(min-width: 960px)").addEventListener("change", (mq) => {
    if (mq.matches) setOpen(false);
  });
}

function setupLogout() {
  document.querySelectorAll('[data-action="logout"]').forEach((button) => {
    button.addEventListener("click", (event) => {
      event.preventDefault();
      button.disabled = true;
      logout().finally(() => {
        button.disabled = false;
      });
    });
  });
}

async function loadPage() {
  const loader = PAGE_MODULES[document.body.dataset.page];
  if (!loader) return;
  const module = await loader();
  await module.init?.();
}

setupNavToggle();
setupLogout();
loadPage().catch((error) => {
  console.error("Falha ao iniciar a página:", error);
});
