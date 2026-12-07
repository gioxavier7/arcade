/**
 * Cliente da API JSON do Arcadia.
 *
 * - Sessão: cookie HttpOnly gerenciado pelo Flask (nada é salvo no navegador via JS).
 * - CSRF: o token vive apenas na <meta name="csrf-token"> da página. Ele é
 *   enviado no header X-CSRFToken em métodos que alteram dados e substituído
 *   sempre que a API devolve um novo (login e logout limpam a sessão e
 *   invalidam o token anterior).
 */

const UNSAFE_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);
const CSRF_ERROR = "Token CSRF inválido ou ausente.";

const DEFAULT_MESSAGES = {
  0: "Não foi possível conectar ao servidor. Verifique sua conexão e tente novamente.",
  400: "Os dados enviados são inválidos.",
  401: "Sua sessão expirou. Entre novamente para continuar.",
  403: "Você não tem permissão para fazer isso.",
  404: "O conteúdo procurado não foi encontrado.",
  409: "Esse registro já existe.",
  413: "Os dados enviados são grandes demais.",
  502: "O serviço externo não respondeu. Tente novamente em instantes.",
};

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

const csrfMeta = () => document.querySelector('meta[name="csrf-token"]');

export function getCsrfToken() {
  return csrfMeta()?.content ?? "";
}

export function setCsrfToken(token) {
  const meta = csrfMeta();
  if (meta && typeof token === "string" && token) meta.content = token;
}

async function refreshCsrfToken() {
  const response = await fetch("/api/auth/csrf-token", {
    credentials: "same-origin",
    headers: { Accept: "application/json" },
  });
  const data = await readJson(response);
  setCsrfToken(data?.csrf_token);
}

async function readJson(response) {
  const type = response.headers.get("Content-Type") || "";
  if (!type.includes("application/json")) return null;
  try {
    return await response.json();
  } catch {
    return null;
  }
}

function errorMessage(status, data) {
  if (data && typeof data.error === "string" && data.error.trim()) return data.error;
  if (status >= 500) return "Ocorreu um erro inesperado no servidor. Tente novamente.";
  return DEFAULT_MESSAGES[status] ?? "Não foi possível concluir a operação.";
}

export async function request(path, { method = "GET", body, retryCsrf = true } = {}) {
  const verb = method.toUpperCase();
  const headers = { Accept: "application/json" };

  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (UNSAFE_METHODS.has(verb)) headers["X-CSRFToken"] = getCsrfToken();

  let response;
  try {
    response = await fetch(path, {
      method: verb,
      headers,
      credentials: "same-origin",
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(DEFAULT_MESSAGES[0], 0);
  }

  const data = await readJson(response);

  // Login/logout devolvem um token novo: substitui o antigo
  if (data && typeof data.csrf_token === "string") setCsrfToken(data.csrf_token);

  if (!response.ok) {
    // Token expirado/ausente: renova uma única vez e repete a requisição
    if (response.status === 400 && retryCsrf && UNSAFE_METHODS.has(verb) && data?.error === CSRF_ERROR) {
      await refreshCsrfToken();
      return request(path, { method: verb, body, retryCsrf: false });
    }
    throw new ApiError(errorMessage(response.status, data), response.status, data);
  }

  if (data === null && response.status !== 204) {
    throw new ApiError("O servidor enviou uma resposta inesperada.", response.status);
  }

  return data;
}

const q = encodeURIComponent;
const get = (path) => request(path);
const send = (method) => (path, body) => request(path, { method, body });
const post = send("POST");
const put = send("PUT");
const patch = send("PATCH");
const del = (path) => request(path, { method: "DELETE" });

export const AuthApi = {
  me: () => get("/api/auth/me"),
  register: (payload) => post("/api/auth/register", payload),
  login: (payload) => post("/api/auth/login", payload),
  logout: () => post("/api/auth/logout"),
};

export const GamesApi = {
  list: () => get("/api/games"),
  get: (id) => get(`/api/games/${q(id)}`),
  search: (term) => get(`/api/games/search?q=${q(term)}`),
  byGenre: (genre) => get(`/api/games/genre/${q(genre)}`),
  byPlatform: (platform) => get(`/api/games/platform/${q(platform)}`),
  create: (payload) => post("/api/games", payload),
  update: (id, payload) => put(`/api/games/${q(id)}`, payload),
  remove: (id) => del(`/api/games/${q(id)}`),
  searchExternal: (term) => get(`/api/games/external/search?q=${q(term)}`),
  importExternal: (rawgId) => post(`/api/games/external/import/${q(rawgId)}`),
};

export const LibraryApi = {
  list: () => get("/api/library"),
  add: (gameId) => post("/api/library", { game_id: gameId }),
  remove: (gameId) => del(`/api/library/${q(gameId)}`),
  setStatus: (gameId, status) => patch(`/api/library/${q(gameId)}/status`, { status }),
  addHours: (gameId, hours) => patch(`/api/library/${q(gameId)}/hours`, { hours }),
  setNote: (gameId, note) => patch(`/api/library/${q(gameId)}/note`, { note }),
  byStatus: (status) => get(`/api/library/status/${q(status)}`),
  stats: () => get("/api/library/stats"),
};

export const ReviewsApi = {
  forGame: (gameId) => get(`/api/reviews/game/${q(gameId)}`),
  average: (gameId) => get(`/api/reviews/game/${q(gameId)}/average`),
  create: (gameId, payload) => post(`/api/reviews/game/${q(gameId)}`, payload),
  get: (id) => get(`/api/reviews/${q(id)}`),
  update: (id, payload) => put(`/api/reviews/${q(id)}`, payload),
  remove: (id) => del(`/api/reviews/${q(id)}`),
  mine: () => get("/api/reviews/my"),
};
