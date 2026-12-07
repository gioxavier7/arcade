import { AuthApi } from "../api.js";
import { withBusy } from "../ui.js";
import {
  clearErrors,
  clearOnInput,
  nextUrl,
  renderCoverMosaic,
  setupPasswordToggles,
  showAlert,
  showApiError,
  validateForm,
} from "./auth-form.js";

export function init() {
  const form = document.getElementById("login-form");
  if (!form) return;

  setupPasswordToggles(form);
  clearOnInput(form);
  renderCoverMosaic();

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearErrors(form);
    if (!validateForm(form)) return;

    const submit = form.querySelector('[type="submit"]');
    const payload = {
      email: form.elements.email.value.trim(),
      password: form.elements.password.value,
    };

    try {
      await withBusy(submit, () => AuthApi.login(payload));
      // A sessão agora está no cookie; o servidor renderiza a próxima página já autenticada
      window.location.assign(nextUrl(form, "/"));
    } catch (error) {
      if (error.status === 401) {
        // Não indica qual campo está errado, como a própria API
        showAlert(error.message);
        form.elements.password.value = "";
        form.elements.password.focus();
        return;
      }
      showApiError(form, error, [
        ["email", (e) => /e-mail/i.test(e.message)],
        ["password", (e) => /senha/i.test(e.message)],
      ]);
    }
  });
}
