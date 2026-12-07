/**
 * Página inicial: destaque, continue jogando, recém-adicionados e
 * exploração por gênero/plataforma. Tudo derivado de dados reais da API;
 * seções sem dados são ocultadas ou mostram um estado vazio.
 */
import { GamesApi, LibraryApi } from "../api.js";
import { isLoggedIn } from "../auth.js";
import {
  coverImage,
  el,
  emptyState,
  errorState,
  formatHours,
  gameCard,
  genreLabel,
  getEnums,
  platformLabel,
  releaseYear,
  render,
} from "../ui.js";

const RECENT_LIMIT = 12;

const dom = {};
const byNewest = (a, b) => b.id - a.id;

function plural(count, one, many) {
  return `${count.toLocaleString("pt-BR")} ${count === 1 ? one : many}`;
}

function shelfSkeleton(count = 6) {
  return el(
    "div",
    { class: "shelf__track", "aria-hidden": "true" },
    Array.from({ length: count }, () => el("div", { class: "shelf__item" }, el("div", { class: "skeleton skeleton--cover" }), el("div", { class: "skeleton skeleton--line" })))
  );
}

function shelf(games, cardOptions = () => ({})) {
  return el(
    "ul",
    { class: "shelf__track", role: "list" },
    games.map((game) => el("li", { class: "shelf__item" }, gameCard(game, cardOptions(game))))
  );
}

/* ---------- Destaque ---------- */
function renderFeature(games) {
  const featured = [...games].sort(byNewest).find((game) => game.cover_url);
  if (!featured) {
    dom.feature.remove();
    dom.hero.classList.add("home-hero__inner--solo");
    return;
  }

  const details = [
    featured.genres.slice(0, 3).map(genreLabel).join(", "),
    releaseYear(featured.release_date),
  ].filter(Boolean);

  render(
    dom.feature,
    el(
      "a",
      { class: "home-feature", href: `/jogos/${featured.id}` },
      el("div", { class: "home-feature__media" }, coverImage(featured, { eager: true })),
      el(
        "div",
        { class: "home-feature__body" },
        el("span", { class: "home-feature__tag" }, "Novo no catálogo"),
        el("h2", { class: "home-feature__title" }, featured.name),
        details.length ? el("p", { class: "home-feature__meta" }, details.map((detail) => el("span", {}, detail))) : null,
        el("span", { class: "home-feature__cta" }, "Ver detalhes do jogo")
      )
    )
  );
}

/* ---------- Continue jogando ---------- */
async function renderContinue(gamesById) {
  const section = document.getElementById("home-continue");
  if (!section || !isLoggedIn()) return;

  try {
    const items = await LibraryApi.list();
    const playing = items
      .filter((item) => item.status === "playing" && gamesById.has(item.game_id))
      .sort((a, b) => String(b.added_at).localeCompare(String(a.added_at)));
    if (!playing.length) return;

    const hoursById = new Map(playing.map((item) => [item.game_id, item.hours_played]));
    render(
      document.getElementById("continue-shelf"),
      shelf(
        playing.map((item) => gamesById.get(item.game_id)),
        (game) => ({ status: "playing", meta: `${formatHours(hoursById.get(game.id))} jogadas` })
      )
    );
    section.hidden = false;
  } catch (error) {
    // Seção pessoal e opcional: sem biblioteca (404) ou falha, a home segue sem ela
    if (error.status !== 404) console.warn("Continue jogando indisponível:", error.message);
  }
}

/* ---------- Exploração ---------- */
function renderExplore(games) {
  const enums = getEnums();
  const newestFirst = [...games].sort(byNewest);

  const genres = (enums.genres || [])
    .map((option) => {
      const inGenre = newestFirst.filter((game) => game.genres.includes(option.value));
      return { ...option, count: inGenre.length, cover: inGenre.find((game) => game.cover_url) };
    })
    .filter((genre) => genre.count > 0)
    .sort((a, b) => b.count - a.count);

  render(
    dom.genres,
    genres.map((genre) =>
      el(
        "li",
        {},
        el(
          "a",
          { class: "genre-tile", href: `/catalogo?genre=${encodeURIComponent(genre.value)}` },
          genre.cover ? el("div", { class: "genre-tile__media", "aria-hidden": "true" }, coverImage({ cover_url: genre.cover.cover_url, name: "" })) : null,
          el("span", { class: "genre-tile__name" }, genre.label),
          el("span", { class: "genre-tile__count" }, plural(genre.count, "jogo", "jogos"))
        )
      )
    )
  );

  const platforms = (enums.platforms || [])
    .map((option) => ({ ...option, count: games.filter((game) => game.platforms.includes(option.value)).length }))
    .filter((platform) => platform.count > 0);

  render(
    dom.platforms,
    platforms.map((platform) =>
      el(
        "li",
        {},
        el(
          "a",
          { class: "chip chip--link", href: `/catalogo?platform=${encodeURIComponent(platform.value)}` },
          platformLabel(platform.value),
          el("span", { class: "chip__count" }, String(platform.count))
        )
      )
    )
  );

  const platformTitle = document.getElementById("platform-title");
  platformTitle.hidden = dom.platforms.hidden = platforms.length === 0;
  if (!genres.length && !platforms.length) dom.explore.hidden = true;
}

/* ---------- Carregamento ---------- */
async function load() {
  render(dom.recent, shelfSkeleton());

  let games;
  try {
    games = await GamesApi.list();
  } catch (error) {
    dom.feature.remove();
    dom.hero.classList.add("home-hero__inner--solo");
    dom.explore.hidden = true;
    render(dom.recent, errorState({ title: "Não foi possível carregar os jogos", text: error.message, onRetry: () => window.location.reload() }));
    return;
  }

  dom.count.textContent = games.length ? `${plural(games.length, "jogo", "jogos")} no catálogo` : "";

  if (!games.length) {
    dom.feature.remove();
    dom.hero.classList.add("home-hero__inner--solo");
    dom.explore.hidden = true;
    const isAdmin = document.body.dataset.isAdmin === "true";
    render(
      dom.recent,
      emptyState({
        title: "O catálogo ainda está vazio",
        text: isAdmin ? "Cadastre ou importe jogos na área de administração." : "Os jogos aparecerão aqui assim que forem cadastrados.",
        action: isAdmin ? { href: "/admin", label: "Ir para a administração" } : null,
      })
    );
    return;
  }

  const gamesById = new Map(games.map((game) => [game.id, game]));
  renderFeature(games);
  render(dom.recent, shelf([...games].sort(byNewest).slice(0, RECENT_LIMIT)));
  renderExplore(games);
  await renderContinue(gamesById);
}

export function init() {
  dom.hero = document.querySelector(".home-hero__inner");
  dom.feature = document.getElementById("home-feature");
  dom.count = document.getElementById("home-count");
  dom.recent = document.getElementById("recent-shelf");
  dom.explore = document.getElementById("home-explore");
  dom.genres = document.getElementById("genre-tiles");
  dom.platforms = document.getElementById("platform-chips");
  load();
}
