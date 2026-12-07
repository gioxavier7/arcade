/**
 * Catálogo: busca, filtros, ordenação e paginação.
 *
 * Os filtros usam os endpoints existentes (busca, gênero, plataforma). Como
 * cada endpoint aceita um critério, filtros combinados são resolvidos
 * cruzando os resultados por id. Ordenação e paginação são apenas de
 * apresentação, feitas no navegador.
 */
import { GamesApi } from "../api.js";
import { el, emptyState, errorState, gameCard, getEnums, render, skeletonGrid } from "../ui.js";

const PAGE_SIZE = 24;
const SEARCH_DELAY = 300;

const SORTERS = {
  name: null, // a API já devolve em ordem alfabética
  recent: (a, b) => b.id - a.id,
  release: (a, b) => String(b.release_date).localeCompare(String(a.release_date)),
};

const dom = {};
let state = { q: "", genre: "", platform: "", sort: "name", page: 1 };
let games = [];
let requestId = 0;

/* ---------- Estado <-> URL ---------- */
function readStateFromUrl() {
  const params = new URLSearchParams(window.location.search);
  const enums = getEnums();
  const valid = (list, value) => (list || []).some((option) => option.value === value);

  const genre = params.get("genre") || "";
  const platform = params.get("platform") || "";
  const sort = params.get("sort") || "name";
  const page = Number.parseInt(params.get("page"), 10);

  return {
    q: (params.get("q") || "").trim(),
    genre: valid(enums.genres, genre) ? genre : "",
    platform: valid(enums.platforms, platform) ? platform : "",
    sort: sort in SORTERS ? sort : "name",
    page: Number.isInteger(page) && page > 0 ? page : 1,
  };
}

function writeStateToUrl() {
  const params = new URLSearchParams();
  if (state.q) params.set("q", state.q);
  if (state.genre) params.set("genre", state.genre);
  if (state.platform) params.set("platform", state.platform);
  if (state.sort !== "name") params.set("sort", state.sort);
  if (state.page > 1) params.set("page", String(state.page));
  const query = params.toString();
  window.history.replaceState(null, "", query ? `?${query}` : window.location.pathname);
}

function syncControls() {
  dom.q.value = state.q;
  dom.platform.value = state.platform;
  dom.sort.value = state.sort;
  dom.genreChips.forEach((chip) => chip.setAttribute("aria-pressed", String(chip.dataset.genre === state.genre)));
}

const hasFilters = () => Boolean(state.q || state.genre || state.platform);

/* ---------- Dados ---------- */
async function fetchGames({ q, genre, platform }) {
  const sources = [];
  if (q) sources.push(GamesApi.search(q));
  if (genre) sources.push(GamesApi.byGenre(genre));
  if (platform) sources.push(GamesApi.byPlatform(platform));
  if (!sources.length) return GamesApi.list();

  const [first, ...rest] = await Promise.all(sources);
  const idSets = rest.map((list) => new Set(list.map((game) => game.id)));
  return first.filter((game) => idSets.every((ids) => ids.has(game.id)));
}

async function load() {
  const current = ++requestId;
  dom.count.textContent = "Carregando jogos…";
  dom.results.setAttribute("aria-busy", "true");
  render(dom.results, skeletonGrid(12));
  dom.pagination.hidden = true;

  try {
    const result = await fetchGames(state);
    if (current !== requestId) return; // resposta antiga: uma busca mais nova já foi feita
    games = result;
    renderResults();
  } catch (error) {
    if (current !== requestId) return;
    dom.count.textContent = "";
    render(dom.results, errorState({ title: "Não foi possível carregar o catálogo", text: error.message, onRetry: load }));
  } finally {
    if (current === requestId) dom.results.removeAttribute("aria-busy");
  }
}

/* ---------- Renderização ---------- */
function countLabel(total) {
  if (total === 0) return "Nenhum jogo encontrado";
  return total === 1 ? "1 jogo" : `${total.toLocaleString("pt-BR")} jogos`;
}

function renderResults() {
  const sorter = SORTERS[state.sort];
  const sorted = sorter ? [...games].sort(sorter) : games;
  const totalPages = Math.max(1, Math.ceil(sorted.length / PAGE_SIZE));
  if (state.page > totalPages) state.page = totalPages;
  writeStateToUrl();

  dom.count.textContent = countLabel(sorted.length);

  if (sorted.length === 0) {
    render(dom.results, hasFilters() ? noResults() : emptyCatalog());
    dom.pagination.hidden = true;
    return;
  }

  const start = (state.page - 1) * PAGE_SIZE;
  const grid = el("div", { class: "game-grid" }, sorted.slice(start, start + PAGE_SIZE).map((game) => gameCard(game)));
  render(dom.results, grid);
  renderPagination(totalPages);
}

function noResults() {
  const node = emptyState({
    title: "Nenhum jogo encontrado",
    text: "Tente outro nome ou remova algum filtro.",
    iconName: "search",
  });
  node.append(el("button", { type: "button", class: "btn btn--secondary", onclick: clearFilters }, "Limpar filtros"));
  return node;
}

function emptyCatalog() {
  // Só decide qual atalho mostrar; a permissão real é verificada pela API
  const isAdmin = document.body.dataset.isAdmin === "true";
  return emptyState({
    title: "O catálogo ainda está vazio",
    text: isAdmin ? "Cadastre ou importe jogos na área de administração." : "Novos jogos aparecerão aqui assim que forem cadastrados.",
    action: isAdmin ? { href: "/admin", label: "Ir para a administração" } : null,
  });
}

function pageList(current, total) {
  const pages = new Set([1, total, current - 1, current, current + 1]);
  const sorted = [...pages].filter((page) => page >= 1 && page <= total).sort((a, b) => a - b);
  const result = [];
  sorted.forEach((page, index) => {
    if (index && page - sorted[index - 1] > 1) result.push(null);
    result.push(page);
  });
  return result;
}

function renderPagination(totalPages) {
  if (totalPages <= 1) {
    dom.pagination.hidden = true;
    return;
  }

  const button = (label, page, { current = false, ariaLabel = null, disabled = false } = {}) =>
    el(
      "button",
      {
        type: "button",
        class: "pagination__btn",
        "aria-current": current ? "page" : null,
        "aria-label": ariaLabel,
        disabled,
        onclick: () => goToPage(page),
      },
      label
    );

  const items = pageList(state.page, totalPages).map((page) =>
    page === null
      ? el("span", { class: "pagination__gap", "aria-hidden": "true" }, "…")
      : button(String(page), page, { current: page === state.page, ariaLabel: `Página ${page}` })
  );

  render(
    dom.pagination,
    button("Anterior", state.page - 1, { disabled: state.page === 1, ariaLabel: "Página anterior" }),
    el("div", { class: "pagination__pages" }, items),
    button("Próxima", state.page + 1, { disabled: state.page === totalPages, ariaLabel: "Próxima página" })
  );
  dom.pagination.hidden = false;
}

function goToPage(page) {
  state.page = page;
  renderResults();
  dom.title.focus({ preventScroll: true });
  dom.title.scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}

/* ---------- Interação ---------- */
function updateFilters(changes) {
  state = { ...state, ...changes, page: 1 };
  syncControls();
  load();
}

function clearFilters() {
  updateFilters({ q: "", genre: "", platform: "" });
  dom.q.focus();
}

export function init() {
  dom.form = document.getElementById("catalog-filters");
  dom.q = document.getElementById("filter-q");
  dom.platform = document.getElementById("filter-platform");
  dom.sort = document.getElementById("filter-sort");
  dom.genreChips = [...dom.form.querySelectorAll("[data-genre]")];
  dom.results = document.getElementById("catalog-results");
  dom.pagination = document.getElementById("catalog-pagination");
  dom.count = document.getElementById("catalog-count");
  dom.title = document.getElementById("catalog-title");

  state = readStateFromUrl();
  syncControls();

  let searchTimer;
  dom.q.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      const q = dom.q.value.trim();
      if (q !== state.q) updateFilters({ q });
    }, SEARCH_DELAY);
  });

  dom.form.addEventListener("submit", (event) => {
    event.preventDefault();
    clearTimeout(searchTimer);
    updateFilters({ q: dom.q.value.trim() });
  });

  dom.platform.addEventListener("change", () => updateFilters({ platform: dom.platform.value }));

  dom.sort.addEventListener("change", () => {
    state = { ...state, sort: dom.sort.value, page: 1 };
    renderResults(); // só reordena: não precisa buscar de novo
  });

  dom.genreChips.forEach((chip) =>
    chip.addEventListener("click", () => {
      if (chip.dataset.genre !== state.genre) updateFilters({ genre: chip.dataset.genre });
    })
  );

  load();
}
