/**
 * Comportamentos compartilhados pelas páginas de login e cadastro.
 * A validação do navegador é só uma ajuda rápida: a API é quem decide.
 */
import { GamesApi } from "../api.js";
import { coverImage, el } from "../ui.js";

const CLIENT_MESSAGES = {
  name: { valueMissing: "Informe seu nome." },
  email: {
    valueMissing: "Informe seu e-mail.",
    typeMismatch: "Digite um e-mail válido, como nome@exemplo.com.",
  },
  password: {
    valueMissing: "Informe sua senha.",
    tooShort: "A senha precisa ter pelo menos 8 caracteres.",
  },
  password_confirm: { valueMissing: "Repita a senha para confirmar." },
};

export function setFieldError(input, message) {
  const error = document.getElementById(`${input.id}-error`);
  if (error) error.textContent = message || "";
  if (message) input.setAttribute("aria-invalid", "true");
  else input.removeAttribute("aria-invalid");
}

export function clearErrors(form) {
  form.querySelectorAll(".input").forEach((input) => setFieldError(input, ""));
  hideAlert();
}

export function showAlert(message, type = "error") {
  const alert = document.getElementById("form-alert");
  if (!alert) return;
  alert.className = `alert alert--${type}`;
  alert.textContent = message;
  alert.hidden = false;
}

export function hideAlert() {
  const alert = document.getElementById("form-alert");
  if (alert) alert.hidden = true;
}

function messageFor(input) {
  const messages = CLIENT_MESSAGES[input.name] || {};
  const { validity } = input;
  for (const key of ["valueMissing", "typeMismatch", "tooShort", "tooLong", "customError"]) {
    if (validity[key]) return key === "customError" ? input.validationMessage : messages[key] || input.validationMessage;
  }
  return input.validationMessage;
}

/** Valida no navegador; marca os campos inválidos e foca o primeiro. */
export function validateForm(form) {
  let firstInvalid = null;
  form.querySelectorAll(".input").forEach((input) => {
    if (input.checkValidity()) {
      setFieldError(input, "");
    } else {
      setFieldError(input, messageFor(input));
      firstInvalid ??= input;
    }
  });
  firstInvalid?.focus();
  return firstInvalid === null;
}

/** Remove o erro de um campo assim que a pessoa o corrige. */
export function clearOnInput(form) {
  form.addEventListener("input", (event) => {
    const input = event.target;
    if (input.classList?.contains("input") && input.getAttribute("aria-invalid") === "true" && input.checkValidity()) {
      setFieldError(input, "");
    }
  });
}

/**
 * Associa uma mensagem de erro da API ao campo correspondente.
 * Se não for possível identificar o campo, mostra no alerta geral.
 */
export function showApiError(form, error, fieldMatchers) {
  for (const [fieldName, matches] of fieldMatchers) {
    const input = form.elements.namedItem(fieldName);
    if (input && matches(error)) {
      setFieldError(input, error.message);
      input.focus();
      return;
    }
  }
  showAlert(error.message);
}

export function setupPasswordToggles(root = document) {
  root.querySelectorAll("[data-toggle-password]").forEach((button) => {
    const input = document.getElementById(button.dataset.togglePassword);
    if (!input) return;
    button.addEventListener("click", () => {
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      button.textContent = show ? "Ocultar" : "Mostrar";
      button.setAttribute("aria-pressed", String(show));
    });
  });
}

/** Destino seguro após autenticar: apenas caminhos internos. */
export function nextUrl(form, fallback) {
  const next = form.dataset.next || "";
  // Só caminhos com uma barra inicial, sem "\" nem caracteres de controle
  if (!/^\/(?![\/\\])/.test(next) || /[\\\x00-\x1f\x7f]/.test(next)) return fallback;
  try {
    const url = new URL(next, window.location.origin);
    return url.origin === window.location.origin ? url.pathname + url.search + url.hash : fallback;
  } catch {
    return fallback;
  }
}

/** Mosaico decorativo com capas reais do catálogo (some se houver poucas). */
export async function renderCoverMosaic() {
  const art = document.getElementById("auth-art");
  if (!art) return;

  try {
    const games = await GamesApi.list();
    const withCovers = games.filter((game) => game.cover_url).sort((a, b) => b.id - a.id).slice(0, 6);
    if (withCovers.length < 3) return;

    art.replaceChildren(
      ...withCovers.map((game) => el("div", { class: "cover" }, coverImage(game)))
    );
    art.dataset.count = String(withCovers.length);
    art.hidden = false;
  } catch (error) {
    // Elemento puramente decorativo: a página funciona sem ele
    console.warn("Mosaico de capas indisponível:", error.message);
  }
}
