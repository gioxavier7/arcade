/**
 * Sessão no frontend. O estado de login vem do servidor (cookie de sessão
 * HttpOnly); aqui só reagimos a ele. Nenhum dado de sessão é persistido
 * no navegador.
 */
import { AuthApi } from "./api.js";
import { toast } from "./ui.js";

export function isLoggedIn() {
  return document.body.dataset.authenticated === "true";
}

export function redirectToLogin() {
  const next = window.location.pathname + window.location.search;
  window.location.assign(`/entrar?next=${encodeURIComponent(next)}`);
}

/** Retorna true se o erro foi tratado (sessão expirada → login). */
export function handleAuthError(error) {
  if (error?.status === 401) {
    redirectToLogin();
    return true;
  }
  return false;
}

export async function logout() {
  try {
    await AuthApi.logout(); // a resposta já renova o token CSRF
    window.location.assign("/");
  } catch (error) {
    toast(error.message, "error");
  }
}
