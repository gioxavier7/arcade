/**
 * Minha biblioteca: itens do usuário cruzados com o catálogo, abas por
 * status, horas, anotações e remoção. Totais vêm de /api/library/stats.
 */
import { GamesApi, LibraryApi } from "../api.js";
import { handleAuthError } from "../auth.js";
import {
  confirmDialog,
  coverImage,
  el,
  emptyState,
  errorState,
  formatHours,
  getEnums,
  render,
  skeletonGrid,
  statusLabel,
  toast,
  withBusy,
} from "../ui.js";

const SORTERS = {
  added: (a, b) => String(b.item.added_at).localeCompare(String(a.item.added_at)),
  name: (a, b) => a.name.localeCompare(b.name, "pt-BR"),
  hours: (a, b) => b.item.hours_played - a.item.hours_played,
};

const EMPTY_STATS = { total_games: 0, total_hours: 0, games_by_status: {} };

const dom = {};
const state = { status: "", sort: "added" };
let entries = []; // { item, game, name }
let gamesById = new Map();
let stats = EMPTY_STATS;
let loaded = false;

/* ---------- Dados ---------- */
const emptyIfNotFound = (fallback) => (error) => {
  if (error.status === 404) return fallback; // usuário ainda sem biblioteca
  throw error;
};

function toEntry(item) {
  const game = gamesById.get(item.game_id) ?? null;
  return { item, game, name: game?.name ?? "Jogo indisponível" };
}

async function loadStats() {
  stats = await LibraryApi.stats().catch(emptyIfNotFound(EMPTY_STATS));
  renderStats();
}

async function load() {
  dom.panel.setAttribute("aria-busy", "true");
  render(dom.panel, skeletonGrid(8));

  try {
    const [items, games, statsResult] = await Promise.all([
      LibraryApi.list().catch(emptyIfNotFound([])),
      GamesApi.list(),
      LibraryApi.stats().catch(emptyIfNotFound(EMPTY_STATS)),
    ]);
    gamesById = new Map(games.map((game) => [game.id, game]));
    entries = items.map(toEntry);
    stats = statsResult;
    loaded = true;
    renderStats();
    renderPanel();
  } catch (error) {
    if (handleAuthError(error)) return;
    render(dom.panel, errorState({ title: "Não foi possível carregar sua biblioteca", text: error.message, onRetry: load }));
  } finally {
    dom.panel.removeAttribute("aria-busy");
  }
}

/* ---------- Resumo e abas ---------- */
function renderStats() {
  const values = [stats.total_games.toLocaleString("pt-BR"), formatHours(stats.total_hours)];
  dom.stats.querySelectorAll("dd").forEach((dd, index) => {
    dd.textContent = values[index];
  });

  dom.tabs.querySelectorAll("[data-count]").forEach((badge) => {
    const key = badge.dataset.count;
    const value = key ? stats.games_by_status?.[key] ?? 0 : stats.total_games;
    badge.textContent = String(value);
  });
}

function selectTab(status, { focus = false } = {}) {
  state.status = status;
  dom.tabList.forEach((tab) => {
    const selected = tab.dataset.status === status;
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
    if (selected) {
      dom.panel.setAttribute("aria-labelledby", tab.id);
      if (focus) tab.focus();
    }
  });

  const params = new URLSearchParams(window.location.search);
  if (status) params.set("status", status);
  else params.delete("status");
  const query = params.toString();
  window.history.replaceState(null, "", query ? `?${query}` : window.location.pathname);

  renderPanel();
}

function setupTabs() {
  dom.tabList.forEach((tab) => tab.addEventListener("click", () => selectTab(tab.dataset.status)));

  // Navegação por setas entre as abas (padrão WAI-ARIA)
  dom.tabs.addEventListener("keydown", (event) => {
    const index = dom.tabList.findIndex((tab) => tab.dataset.status === state.status);
    const moves = { ArrowRight: 1, ArrowLeft: -1, Home: -index, End: dom.tabList.length - 1 - index };
    if (!(event.key in moves)) return;
    event.preventDefault();
    const next = (index + moves[event.key] + dom.tabList.length) % dom.tabList.length;
    selectTab(dom.tabList[next].dataset.status, { focus: true });
  });
}

/* ---------- Lista ---------- */
function renderPanel() {
  if (!loaded) return; // o esqueleto continua até os dados chegarem
  if (!entries.length) {
    render(
      dom.panel,
      emptyState({
        title: "Sua biblioteca está vazia",
        text: "Encontre jogos no catálogo e adicione os que você quer jogar, está jogando ou já terminou.",
        action: { href: "/catalogo", label: "Explorar o catálogo" },
        iconName: "library",
      })
    );
    return;
  }

  const visible = entries.filter((entry) => !state.status || entry.item.status === state.status).sort(SORTERS[state.sort]);

  if (!visible.length) {
    render(
      dom.panel,
      emptyState({
        title: `Nenhum jogo em "${statusLabel(state.status)}"`,
        text: "Use o botão Gerenciar em um jogo para mudar o status dele.",
        iconName: "library",
      })
    );
    return;
  }

  render(dom.panel, el("ul", { class: "library-grid", role: "list" }, visible.map(libraryCard)));
}

function libraryCard(entry) {
  const { item, game, name } = entry;
  const cover = el("div", { class: "cover" }, coverImage(game ?? { name }));

  return el(
    "li",
    { class: "library-card", dataset: { status: item.status, gameId: String(item.game_id) } },
    game ? el("a", { href: `/jogos/${game.id}`, class: "library-card__cover", "aria-hidden": "true", tabindex: "-1" }, cover) : el("div", { class: "library-card__cover" }, cover),
    el(
      "div",
      { class: "library-card__body" },
      el("h2", { class: "library-card__title" }, game ? el("a", { href: `/jogos/${game.id}` }, name) : name),
      el(
        "p",
        { class: "library-card__meta" },
        el("span", { class: "status-badge", dataset: { status: item.status } }, statusLabel(item.status)),
        el("span", {}, formatHours(item.hours_played))
      ),
      item.note ? el("p", { class: "library-card__note" }, item.note) : null,
      el(
        "button",
        { type: "button", class: "btn btn--secondary library-card__manage", "aria-label": `Gerenciar ${name}`, onclick: () => openManager(entry) },
        "Gerenciar"
      )
    )
  );
}

function replaceItem(updated) {
  const entry = entries.find((candidate) => candidate.item.game_id === updated.game_id);
  if (entry) entry.item = updated;
}

/* ---------- Janela de gerenciamento ---------- */
function openManager(entry) {
  const { name } = entry;
  const gameId = entry.item.game_id;
  const titleId = `manage-title-${gameId}`;
  let changed = false;

  const sectionError = (id) => el("p", { class: "field-error", id, role: "alert" });

  // Status
  const statusSelect = el(
    "select",
    { class: "select", id: "manage-status" },
    (getEnums().statuses || []).map((option) => el("option", { value: option.value, selected: option.value === entry.item.status }, option.label))
  );
  const statusError = sectionError("manage-status-error");

  // Horas
  const hoursTotal = el("strong", {}, formatHours(entry.item.hours_played));
  const hoursInput = el("input", {
    class: "input",
    id: "manage-hours",
    type: "number",
    inputmode: "decimal",
    min: "0.1",
    step: "0.1",
    placeholder: "Ex.: 1,5",
    "aria-describedby": "manage-hours-hint manage-hours-error",
  });
  const hoursButton = el("button", { type: "submit", class: "btn btn--secondary" }, "Adicionar horas");
  const hoursError = sectionError("manage-hours-error");
  const hoursForm = el(
    "form",
    { class: "manage__inline", novalidate: true },
    hoursInput,
    hoursButton
  );

  // Anotação
  const noteInput = el("textarea", { class: "textarea", id: "manage-note", rows: "4", placeholder: "Onde parou, metas, dicas…", "aria-describedby": "manage-note-error" });
  noteInput.value = entry.item.note ?? "";
  const noteButton = el("button", { type: "submit", class: "btn btn--secondary" }, "Salvar anotação");
  const noteError = sectionError("manage-note-error");
  const noteForm = el("form", { class: "manage__note", novalidate: true }, noteInput, el("div", { class: "manage__actions" }, noteButton));

  const removeButton = el("button", { type: "button", class: "btn btn--danger" }, "Remover da biblioteca");
  const closeButton = el("button", { type: "button", class: "btn btn--primary" }, "Concluir");

  const dialog = el(
    "dialog",
    { class: "modal modal--manage", "aria-labelledby": titleId },
    el(
      "div",
      { class: "modal__head" },
      el("h2", { id: titleId, class: "modal__title" }, name),
      el("button", { type: "button", class: "btn btn--ghost", "aria-label": "Fechar", onclick: () => dialog.close() }, "×")
    ),
    el(
      "div",
      { class: "modal__body manage" },
      el("div", { class: "field" }, el("label", { class: "label", for: "manage-status" }, "Status"), statusSelect, statusError),
      el(
        "div",
        { class: "field" },
        el("label", { class: "label", for: "manage-hours" }, "Horas jogadas"),
        el("p", { class: "hint", id: "manage-hours-hint" }, "Total atual: ", hoursTotal, ". As horas informadas são somadas ao total."),
        hoursForm,
        hoursError
      ),
      el("div", { class: "field" }, el("label", { class: "label", for: "manage-note" }, "Anotação"), noteForm, noteError)
    ),
    el("div", { class: "modal__foot manage__foot" }, removeButton, closeButton)
  );

  const afterChange = (updated, message) => {
    replaceItem(updated);
    entry.item = updated;
    changed = true;
    toast(message, "success");
  };

  const fail = (error, target, input = null) => {
    if (handleAuthError(error)) return;
    target.textContent = error.message;
    if (input) input.setAttribute("aria-invalid", "true");
  };

  statusSelect.addEventListener("change", async () => {
    const previous = entry.item.status;
    statusError.textContent = "";
    statusSelect.disabled = true;
    try {
      afterChange(await LibraryApi.setStatus(gameId, statusSelect.value), "Status atualizado.");
      await loadStats();
    } catch (error) {
      statusSelect.value = previous;
      fail(error, statusError);
    } finally {
      statusSelect.disabled = false;
    }
  });

  hoursForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    hoursError.textContent = "";
    hoursInput.removeAttribute("aria-invalid");
    const raw = hoursInput.value.trim().replace(",", ".");
    const hours = Number(raw);
    if (!raw || !Number.isFinite(hours) || hours <= 0) {
      hoursError.textContent = "Informe uma quantidade de horas maior que zero.";
      hoursInput.setAttribute("aria-invalid", "true");
      hoursInput.focus();
      return;
    }
    try {
      const updated = await withBusy(hoursButton, () => LibraryApi.addHours(gameId, hours));
      afterChange(updated, `${formatHours(hours)} adicionadas.`);
      hoursTotal.textContent = formatHours(updated.hours_played);
      hoursInput.value = "";
      await loadStats();
    } catch (error) {
      fail(error, hoursError, hoursInput);
    }
  });

  noteForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    noteError.textContent = "";
    try {
      const updated = await withBusy(noteButton, () => LibraryApi.setNote(gameId, noteInput.value));
      afterChange(updated, updated.note ? "Anotação salva." : "Anotação removida.");
      noteInput.value = updated.note ?? "";
    } catch (error) {
      fail(error, noteError);
    }
  });

  removeButton.addEventListener("click", async () => {
    const confirmed = await confirmDialog({
      title: `Remover ${name} da biblioteca?`,
      text: "O status, as horas registradas e a anotação deste jogo serão apagados.",
      confirmLabel: "Remover",
      danger: true,
    });
    if (!confirmed) return;
    try {
      await withBusy(removeButton, () => LibraryApi.remove(gameId));
      entries = entries.filter((candidate) => candidate.item.game_id !== gameId);
      changed = true;
      dialog.close();
      toast(`${name} foi removido da biblioteca.`, "success");
      await loadStats();
    } catch (error) {
      if (handleAuthError(error)) return;
      toast(error.message, "error");
    }
  });

  closeButton.addEventListener("click", () => dialog.close());

  dialog.addEventListener("close", () => {
    dialog.remove();
    if (changed) renderPanel();
    // Devolve o foco ao card (ou à lista, se o jogo foi removido)
    const card = dom.panel.querySelector(`[data-game-id="${gameId}"] .library-card__manage`);
    (card ?? dom.tabList.find((tab) => tab.getAttribute("aria-selected") === "true"))?.focus();
  });

  document.body.append(dialog);
  dialog.showModal();
  statusSelect.focus();
}

export function init() {
  dom.stats = document.getElementById("library-stats");
  dom.tabs = document.getElementById("library-tabs");
  dom.tabList = [...dom.tabs.querySelectorAll('[role="tab"]')];
  dom.panel = document.getElementById("library-panel");
  dom.sort = document.getElementById("library-sort");

  const initial = new URLSearchParams(window.location.search).get("status") || "";
  const valid = dom.tabList.some((tab) => tab.dataset.status === initial);

  setupTabs();
  dom.sort.addEventListener("change", () => {
    state.sort = dom.sort.value;
    renderPanel();
  });

  state.status = valid ? initial : "";
  selectTab(state.status);
  load();
}

