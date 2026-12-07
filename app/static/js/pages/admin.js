/**
 * Administração do catálogo: cadastro, edição, remoção e importação RAWG.
 * A permissão é sempre verificada pela API (403 para não administradores).
 */
import { GamesApi } from "../api.js";
import { handleAuthError } from "../auth.js";
import {
  confirmDialog,
  coverImage,
  el,
  emptyState,
  errorState,
  formatScore,
  genreLabel,
  releaseYear,
  render,
  skeletonGrid,
  toast,
  withBusy,
} from "../ui.js";

const PAGE_STEP = 20;

const dom = {};
let games = [];
let visible = PAGE_STEP;
let editingId = null;
let formTrigger = null;

/* ---------- Abas ---------- */
function selectTab(tab, { focus = false } = {}) {
  dom.tabs.forEach((candidate) => {
    const selected = candidate === tab;
    candidate.setAttribute("aria-selected", String(selected));
    candidate.tabIndex = selected ? 0 : -1;
    document.getElementById(candidate.getAttribute("aria-controls")).hidden = !selected;
  });
  if (focus) tab.focus();
}

function setupTabs() {
  dom.tabs.forEach((tab) => tab.addEventListener("click", () => selectTab(tab)));
  dom.tabs[0].parentElement.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
    event.preventDefault();
    const index = dom.tabs.findIndex((tab) => tab.getAttribute("aria-selected") === "true");
    selectTab(dom.tabs[(index + 1) % dom.tabs.length], { focus: true });
  });
}

/* ---------- Lista de jogos ---------- */
async function loadGames() {
  render(dom.list, skeletonGrid(6));
  try {
    games = await GamesApi.list();
    renderGames();
  } catch (error) {
    if (handleAuthError(error)) return;
    render(dom.list, errorState({ title: "Não foi possível carregar o catálogo", text: error.message, onRetry: loadGames }));
  }
}

function normalize(text) {
  return String(text || "")
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase();
}

function renderGames() {
  dom.total.textContent = String(games.length);

  if (!games.length) {
    render(
      dom.list,
      emptyState({
        title: "Nenhum jogo cadastrado",
        text: "Cadastre o primeiro jogo manualmente ou importe da RAWG.",
      })
    );
    return;
  }

  const term = normalize(dom.filter.value.trim());
  const filtered = term
    ? games.filter((game) => normalize(game.name).includes(term) || normalize(game.developer).includes(term))
    : games;

  if (!filtered.length) {
    render(dom.list, emptyState({ title: "Nenhum jogo corresponde ao filtro", text: "Tente outro nome ou desenvolvedora.", iconName: "search" }));
    return;
  }

  const shown = filtered.slice(0, visible);
  const list = el("ul", { class: "admin-list", role: "list" }, shown.map(gameRow));
  const remaining = filtered.length - shown.length;
  const more =
    remaining > 0
      ? el(
          "button",
          {
            type: "button",
            class: "btn btn--secondary admin-list__more",
            onclick: () => {
              visible += PAGE_STEP;
              renderGames();
            },
          },
          `Mostrar mais (${remaining})`
        )
      : null;

  render(dom.list, el("p", { class: "admin-list__count" }, `${filtered.length} de ${games.length} jogos`), list, more);
}

function gameRow(game) {
  const meta = [releaseYear(game.release_date), game.developer].filter(Boolean).join(", ");
  return el(
    "li",
    { class: "admin-row", dataset: { gameId: String(game.id) } },
    el("div", { class: "cover admin-row__cover" }, coverImage(game)),
    el(
      "div",
      { class: "admin-row__info" },
      el("a", { class: "admin-row__name", href: `/jogos/${game.id}` }, game.name),
      el("p", { class: "admin-row__meta" }, meta),
      game.genres.length ? el("p", { class: "admin-row__genres" }, game.genres.map(genreLabel).join(", ")) : null
    ),
    el(
      "div",
      { class: "admin-row__actions" },
      el("button", { type: "button", class: "btn btn--secondary", "aria-label": `Editar ${game.name}`, onclick: () => openForm(game) }, "Editar"),
      el("button", { type: "button", class: "btn btn--danger", "aria-label": `Remover ${game.name}`, onclick: (event) => removeGame(game, event.currentTarget) }, "Remover")
    )
  );
}

async function removeGame(game, button) {
  const confirmed = await confirmDialog({
    title: `Remover ${game.name} do catálogo?`,
    text: "O jogo também sai da biblioteca de todos os usuários e as avaliações dele são apagadas. Essa ação não pode ser desfeita.",
    confirmLabel: "Remover jogo",
    danger: true,
  });
  if (!confirmed) return;

  try {
    await withBusy(button, () => GamesApi.remove(game.id));
    games = games.filter((candidate) => candidate.id !== game.id);
    renderGames();
    toast(`${game.name} foi removido do catálogo.`, "success");
  } catch (error) {
    if (handleAuthError(error)) return;
    toast(error.message, "error");
  }
}

/* ---------- Formulário (cadastro/edição) ---------- */
const FIELD_MESSAGES = {
  name: { valueMissing: "Informe o nome do jogo." },
  developer: { valueMissing: "Informe a desenvolvedora." },
  release_date: { valueMissing: "Informe a data de lançamento.", badInput: "Data inválida." },
};

// Aceita endereço absoluto http(s) ou caminho do próprio site (ex.: /static/...)
const COVER_PATTERN = /^(https?:\/\/\S+|\/(?!\/)\S*)$/i;
const COVER_MESSAGE = "Use um endereço que comece com https:// ou um caminho do site, como /static/….";

function checkCover() {
  const input = dom.form.elements.cover_url;
  const value = input.value.trim();
  input.setCustomValidity(value && !COVER_PATTERN.test(value) ? COVER_MESSAGE : "");
}

function setError(input, message) {
  const target = document.getElementById(`${input.id}-error`);
  if (target) target.textContent = message || "";
  if (message) input.setAttribute("aria-invalid", "true");
  else input.removeAttribute("aria-invalid");
}

function clearFormErrors() {
  dom.form.querySelectorAll(".input").forEach((input) => setError(input, ""));
  dom.formAlert.hidden = true;
}

function validate() {
  checkCover();
  let first = null;
  dom.form.querySelectorAll(".input").forEach((input) => {
    if (input.checkValidity()) return setError(input, "");
    const messages = FIELD_MESSAGES[input.name] || {};
    const key = Object.keys(messages).find((k) => input.validity[k]);
    setError(input, input.validity.customError ? input.validationMessage : key ? messages[key] : input.validationMessage);
    first ??= input;
  });
  first?.focus();
  return !first;
}

function openForm(game = null) {
  formTrigger = document.activeElement;
  editingId = game?.id ?? null;
  dom.form.reset();
  clearFormErrors();

  const title = game ? `Editar ${game.name}` : "Cadastrar jogo";
  dom.dialogTitle.textContent = title;
  dom.submit.textContent = game ? "Salvar alterações" : "Cadastrar jogo";

  if (game) {
    const f = dom.form.elements;
    f.name.value = game.name;
    f.developer.value = game.developer;
    f.release_date.value = /^\d{4}-\d{2}-\d{2}$/.test(game.release_date) ? game.release_date : "";
    f.cover_url.value = game.cover_url ?? "";
    f.description.value = game.description ?? "";
    dom.form.querySelectorAll('input[name="genres"]').forEach((box) => (box.checked = game.genres.includes(box.value)));
    dom.form.querySelectorAll('input[name="platforms"]').forEach((box) => (box.checked = game.platforms.includes(box.value)));
  }

  dom.dialog.showModal();
  dom.form.elements.name.focus();
}

function payloadFromForm() {
  const f = dom.form.elements;
  const checked = (name) => [...dom.form.querySelectorAll(`input[name="${name}"]:checked`)].map((box) => box.value);
  return {
    name: f.name.value.trim(),
    developer: f.developer.value.trim(),
    release_date: f.release_date.value,
    cover_url: f.cover_url.value.trim() || null,
    description: f.description.value.trim(), // sempre texto: a API não aceita ausência
    genres: checked("genres"),
    platforms: checked("platforms"),
  };
}

function showFormError(error) {
  const f = dom.form.elements;
  const matchers = [
    [f.name, (e) => e.status === 409 || /nome/i.test(e.message)],
    [f.developer, (e) => /desenvolvedora/i.test(e.message)],
    [f.release_date, (e) => /data/i.test(e.message)],
  ];
  const match = matchers.find(([, test]) => test(error));
  if (match) {
    setError(match[0], error.message);
    match[0].focus();
    return;
  }
  dom.formAlert.textContent = error.message;
  dom.formAlert.hidden = false;
}

async function submitForm(event) {
  event.preventDefault();
  clearFormErrors();
  if (!validate()) return;

  const payload = payloadFromForm();
  const editing = editingId !== null;

  try {
    const saved = await withBusy(dom.submit, () => (editing ? GamesApi.update(editingId, payload) : GamesApi.create(payload)));
    games = editing ? games.map((game) => (game.id === saved.id ? saved : game)) : [...games, saved];
    games.sort((a, b) => a.name.localeCompare(b.name, "pt-BR"));
    dom.dialog.close();
    renderGames();
    toast(editing ? `${saved.name} foi atualizado.` : `${saved.name} foi cadastrado.`, "success");
  } catch (error) {
    if (handleAuthError(error)) return;
    showFormError(error);
  }
}

/* ---------- Importação RAWG ---------- */
function isInCatalog(name) {
  const key = normalize(name).trim();
  return games.some((game) => normalize(game.name).trim() === key);
}

function importErrorMessage(error) {
  if (error.status >= 500 && error.status !== 502) {
    return "O servidor não conseguiu importar este jogo. Isso acontece quando a RAWG não informa desenvolvedora ou data de lançamento. Tente outro resultado ou cadastre manualmente.";
  }
  return error.message;
}

function searchErrorMessage(error) {
  if (error.status >= 500 && error.status !== 502) {
    return "A busca na RAWG falhou no servidor. Verifique se a variável RAWG_API_KEY está configurada.";
  }
  return error.message;
}

function importRow(result) {
  const already = isInCatalog(result.name);
  const button = el("button", { type: "button", class: `btn ${already ? "btn--secondary" : "btn--primary"}`, disabled: already }, already ? "Já no catálogo" : "Importar");
  // Botão concluído/indisponível deixa de parecer uma ação principal
  const settle = (label) => {
    button.textContent = label;
    button.disabled = true;
    button.className = "btn btn--secondary";
  };
  const status = el("p", { class: "import-row__status", role: "status" });

  button.addEventListener("click", async () => {
    status.textContent = "";
    status.classList.remove("is-error");
    try {
      const response = await withBusy(button, () => GamesApi.importExternal(result.rawg_id));
      const game = response.game;
      games = [...games, game].sort((a, b) => a.name.localeCompare(b.name, "pt-BR"));
      renderGames();
      settle("Importado");
      status.replaceChildren("Importado como ", el("a", { href: `/jogos/${game.id}` }, game.name), ".");
      toast(`${game.name} foi importado.`, "success");
    } catch (error) {
      if (handleAuthError(error)) return;
      if (error.status === 409) settle("Já no catálogo");
      status.textContent = importErrorMessage(error);
      status.classList.add("is-error");
    }
  });

  const details = [
    releaseYear(result.released),
    typeof result.rating === "number" && result.rating > 0 ? `nota RAWG ${formatScore(result.rating)} de 5` : null,
  ].filter(Boolean);

  return el(
    "li",
    { class: "import-row" },
    el("div", { class: "import-row__cover" }, coverImage({ cover_url: result.cover_url, name: result.name })),
    el(
      "div",
      { class: "import-row__info" },
      el("p", { class: "import-row__name" }, result.name || "Sem nome"),
      details.length ? el("p", { class: "admin-row__meta" }, details.join(", ")) : null,
      result.genres?.length ? el("p", { class: "admin-row__genres" }, result.genres.join(", ")) : null,
      status
    ),
    el("div", { class: "import-row__action" }, button)
  );
}

async function searchRawg(event) {
  event.preventDefault();
  const input = dom.importQ;
  const term = input.value.trim();
  setError(input, "");
  if (!term) {
    setError(input, "Digite o nome do jogo para buscar.");
    input.focus();
    return;
  }

  const submit = dom.importForm.querySelector('[type="submit"]');
  render(dom.importResults, el("p", { class: "muted", role: "status" }, "Buscando na RAWG…"));

  try {
    const data = await withBusy(submit, () => GamesApi.searchExternal(term));
    const results = Array.isArray(data?.results) ? data.results.filter((item) => item && item.rawg_id) : [];
    if (!results.length) {
      render(dom.importResults, emptyState({ title: "Nenhum resultado na RAWG", text: "Confira a grafia ou tente um nome mais curto.", iconName: "search" }));
      return;
    }
    render(
      dom.importResults,
      el("p", { class: "admin-list__count" }, `${results.length} ${results.length === 1 ? "resultado" : "resultados"} para "${term}"`),
      el("ul", { class: "import-list", role: "list" }, results.map(importRow))
    );
  } catch (error) {
    if (handleAuthError(error)) return;
    render(dom.importResults, errorState({ title: "Não foi possível buscar na RAWG", text: searchErrorMessage(error) }));
  }
}

/* ---------- Início ---------- */
export function init() {
  dom.tabs = [document.getElementById("tab-games"), document.getElementById("tab-import")];
  dom.total = document.getElementById("games-total");
  dom.list = document.getElementById("admin-games");
  dom.filter = document.getElementById("admin-filter");
  dom.dialog = document.getElementById("game-dialog");
  dom.dialogTitle = document.getElementById("game-dialog-title");
  dom.form = document.getElementById("game-form");
  dom.formAlert = document.getElementById("game-form-alert");
  dom.submit = document.getElementById("game-submit");
  dom.importForm = document.getElementById("import-form");
  dom.importQ = document.getElementById("import-q");
  dom.importResults = document.getElementById("import-results");

  setupTabs();

  let filterTimer;
  dom.filter.addEventListener("input", () => {
    clearTimeout(filterTimer);
    filterTimer = setTimeout(() => {
      visible = PAGE_STEP;
      renderGames();
    }, 150);
  });

  document.getElementById("new-game").addEventListener("click", () => openForm());
  dom.form.addEventListener("submit", submitForm);
  dom.form.addEventListener("input", (event) => {
    if (event.target.name === "cover_url") checkCover();
    if (event.target.getAttribute?.("aria-invalid") === "true" && event.target.checkValidity()) setError(event.target, "");
  });
  dom.dialog.querySelectorAll("[data-close]").forEach((button) => button.addEventListener("click", () => dom.dialog.close()));
  dom.dialog.addEventListener("close", () => {
    // Volta o foco a quem abriu o formulário (se ainda existir na página)
    // Se a lista foi redesenhada, procura o botão Editar da nova linha do mesmo jogo
    const editButton = editingId !== null ? dom.list.querySelector(`[data-game-id="${editingId}"] .admin-row__actions .btn`) : null;
    const target = formTrigger?.isConnected ? formTrigger : editButton ?? document.getElementById("new-game");
    target.focus();
  });

  dom.importForm.addEventListener("submit", searchRawg);

  loadGames();
}
