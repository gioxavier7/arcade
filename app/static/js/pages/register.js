import { AuthApi } from "../api.js";
import { withBusy } from "../ui.js";
import {
  clearErrors,
  clearOnInput,
  nextUrl,
  renderCoverMosaic,
  setFieldError,
  setupPasswordToggles,
  showAlert,
  showApiError,
  validateForm,
} from "./auth-form.js";

export function init() {
  const form = document.getElementById("register-form");
  if (!form) return;

  const { password, password_confirm: confirm } = form.elements;

  setupPasswordToggles(form);
  clearOnInput(form);
  renderCoverMosaic();

  // Confirmação de senha: verificação apenas de digitação, não enviada à API
  const syncConfirm = () => {
    confirm.setCustomValidity(confirm.value && confirm.value !== password.value ? "As senhas não coincidem." : "");
  };
  password.addEventListener("input", syncConfirm);
  confirm.addEventListener("input", syncConfirm);

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearErrors(form);
    syncConfirm();
    if (!validateForm(form)) return;

    const submit = form.querySelector('[type="submit"]');
    const credentials = {
      email: form.elements.email.value.trim(),
      password: password.value,
    };

    await withBusy(submit, async () => {
      try {
        await AuthApi.register({ name: form.elements.name.value.trim(), ...credentials });
      } catch (error) {
        showApiError(form, error, [
          ["email", (e) => e.status === 409 || /e-mail/i.test(e.message)],
          ["password", (e) => /senha/i.test(e.message)],
          ["name", (e) => /nome/i.test(e.message)],
        ]);
        return;
      }

      // Conta criada: entra automaticamente com os mesmos dados
      try {
        await AuthApi.login(credentials);
        window.location.assign(nextUrl(form, "/catalogo"));
      } catch {
        form.reset();
        showAlert("Conta criada, mas não foi possível entrar automaticamente. Use a página de login para acessar.", "success");
        setFieldError(password, "");
      }
    });
  });
}
