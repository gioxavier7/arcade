/**
 * Utilitários de interface: criação segura de elementos (sempre via
 * textContent, nunca innerHTML com dados da API), toasts, estados de
 * carregamento/vazio/erro e o card de jogo.
 */

const PLACEHOLDER_COVER = "/static/images/placeholder-cover.svg";

/* ---------- Criação de elementos ---------- */
export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);

  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "dataset") Object.assign(node.dataset, value);
    else if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }

  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }

  return node;
}

const SVG_NS = "http://www.w3.org/2000/svg";
const ICON_PATHS = {
  empty: "M4 7h16M4 12h16M4 17h10",
  error: "M12 8v5m0 3h.01M10.3 3.9 2.4 17.5A2 2 0 0 0 4.1 20.5h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z",
  search: "m21 21-4.3-4.3M10.5 18a7.5 7.5 0 1 1 0-15 7.5 7.5 0 0 1 0 15Z",
  library: "M5 4h3v16H5zM10 4h3v16h-3zM15.5 4.6l2.9-.8 3.6 15.4-2.9.8z",
};

export function icon(name, className = "") {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.6");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("aria-hidden", "true");
  if (className) svg.setAttribute("class", className);
  const path = document.createElementNS(SVG_NS, "path");
  path.setAttribute("d", ICON_PATHS[name] ?? ICON_PATHS.empty);
  svg.append(path);
  return svg;
}

/* ---------- Enums e rótulos (injetados pelo servidor) ---------- */
let enumsCache = null;

export function getEnums() {
  if (!enumsCache) {
    const script = document.getElementById("arcadia-enums");
    try {
      enumsCache = JSON.parse(script?.textContent || "{}");
    } catch {
      enumsCache = {};
    }
  }
  return enumsCache;
}

function labelFrom(listName, value) {
  const found = (getEnums()[listName] || []).find((option) => option.value === value);
  return found ? found.label : value;
}

export const genreLabel = (value) => labelFrom("genres", value);
export const platformLabel = (value) => labelFrom("platforms", value);
export const statusLabel = (value) => labelFrom("statuses", value);

/* ---------- Formatação ---------- */
export function formatDate(value, options = { day: "2-digit", month: "short", year: "numeric" }) {
  if (!value || value === "None") return null;
  // Datas "AAAA-MM-DD" são locais; evita deslocamento por fuso horário
  const date = /^\d{4}-\d{2}-\d{2}$/.test(value) ? new Date(`${value}T00:00:00`) : new Date(value);
  return Number.isNaN(date.getTime()) ? null : date.toLocaleDateString("pt-BR", options);
}

export function releaseYear(value) {
  return formatDate(value, { year: "numeric" });
}

export function formatHours(hours) {
  const number = Number(hours) || 0;
  return `${number.toLocaleString("pt-BR", { maximumFractionDigits: 1 })} h`;
}

/* ---------- Capa ---------- */
export function coverImage(game, { eager = false } = {}) {
  const img = el("img", {
    src: game?.cover_url || PLACEHOLDER_COVER,
    alt: game?.name ? `Capa de ${game.name}` : "",
    loading: eager ? "eager" : "lazy",
    decoding: "async",
  });
  img.addEventListener(
    "error",
    () => {
      img.src = PLACEHOLDER_COVER;
    },
    { once: true }
  );
  return img;
}

/* ---------- Card de jogo ---------- */
export function gameCard(game, { status = null, meta = null } = {}) {
  const year = releaseYear(game.release_date);
  const metaText = meta ?? [year, game.developer].filter(Boolean).join(", ");

  return el(
    "a",
    {
      class: "game-card",
      href: `/jogos/${game.id}`,
      dataset: status ? { status } : undefined,
    },
    el("div", { class: "cover" }, coverImage(game)),
    el(
      "div",
      {},
      el("h3", { class: "game-card__title" }, game.name),
      metaText ? el("p", { class: "game-card__meta" }, metaText) : null,
      status ? el("span", { class: "status-badge", dataset: { status } }, statusLabel(status)) : null
    )
  );
}

/* ---------- Estados ---------- */
export function skeletonGrid(count = 10) {
  const grid = el("div", { class: "game-grid", "aria-hidden": "true" });
  for (let i = 0; i < count; i += 1) {
    grid.append(
      el(
        "div",
        {},
        el("div", { class: "skeleton skeleton--cover" }),
        el("div", { class: "skeleton skeleton--line" }),
        el("div", { class: "skeleton skeleton--line is-short" })
      )
    );
  }
  return el("div", { role: "status" }, el("span", { class: "visually-hidden" }, "Carregando…"), grid);
}

export function emptyState({ title, text = "", action = null, iconName = "empty" }) {
  return el(
    "div",
    { class: "state" },
    icon(iconName, "state__icon"),
    el("p", { class: "state__title" }, title),
    text ? el("p", { class: "state__text" }, text) : null,
    action ? el("a", { class: "btn btn--primary", href: action.href }, action.label) : null
  );
}

export function errorState({ title = "Não foi possível carregar", text = "", onRetry = null }) {
  return el(
    "div",
    { class: "state state--error", role: "alert" },
    icon("error", "state__icon"),
    el("p", { class: "state__title" }, title),
    text ? el("p", { class: "state__text" }, text) : null,
    onRetry ? el("button", { type: "button", class: "btn btn--secondary", onclick: onRetry }, "Tentar novamente") : null
  );
}

export function render(container, ...nodes) {
  container.replaceChildren(...nodes.flat().filter(Boolean));
}

/* ---------- Botões com carregamento ---------- */
export async function withBusy(button, task) {
  if (!button) return task();
  const original = button.textContent;
  button.disabled = true;
  button.setAttribute("aria-busy", "true");
  button.replaceChildren(el("span", { class: "spinner", "aria-hidden": "true" }), original);
  try {
    return await task();
  } finally {
    button.disabled = false;
    button.removeAttribute("aria-busy");
    button.textContent = original;
  }
}

/* ---------- Toasts ---------- */
export function toast(message, type = "info", { timeout = 4500 } = {}) {
  const region = document.getElementById("toasts");
  if (!region) return;

  const close = el("button", { type: "button", class: "toast__close", "aria-label": "Fechar aviso" }, "×");
  const node = el(
    "div",
    { class: `toast toast--${type}`, role: type === "error" ? "alert" : "status" },
    el("span", {}, message),
    close
  );

  const dismiss = () => node.remove();
  close.addEventListener("click", dismiss);
  region.append(node);

  // Mantém no máximo 3 avisos visíveis
  while (region.children.length > 3) region.firstElementChild.remove();
  if (timeout) setTimeout(dismiss, timeout);
}

/* ---------- Nota ---------- */
export function formatScore(value) {
  const number = Number(value) || 0;
  return number.toLocaleString("pt-BR", { minimumFractionDigits: number % 1 ? 1 : 0, maximumFractionDigits: 1 });
}

/* ---------- Sessão (somente leitura do que o servidor renderizou) ---------- */
export function currentUserId() {
  const id = Number(document.body.dataset.userId);
  return Number.isInteger(id) && id > 0 ? id : null;
}

/* ---------- Diálogo de confirmação ---------- */
export function confirmDialog({ title, text = "", confirmLabel = "Confirmar", danger = false }) {
  return new Promise((resolve) => {
    const cancel = el("button", { type: "button", class: "btn btn--ghost" }, "Cancelar");
    const confirm = el(
      "button",
      { type: "button", class: `btn ${danger ? "btn--danger" : "btn--primary"}` },
      confirmLabel
    );
    const titleId = `dialog-title-${Date.now()}`;
    const dialog = el(
      "dialog",
      { class: "modal", "aria-labelledby": titleId },
      el("div", { class: "modal__head" }, el("h2", { id: titleId, class: "modal__title" }, title)),
      text ? el("div", { class: "modal__body" }, el("p", {}, text)) : null,
      el("div", { class: "modal__foot" }, cancel, confirm)
    );

    let result = false;
    cancel.addEventListener("click", () => dialog.close());
    confirm.addEventListener("click", () => {
      result = true;
      dialog.close();
    });
    dialog.addEventListener("close", () => {
      dialog.remove();
      resolve(result);
    });

    document.body.append(dialog);
    dialog.showModal();
    cancel.focus();
  });
}
