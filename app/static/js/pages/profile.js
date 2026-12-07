/**
 * Perfil: dados da conta (/api/auth/me), estatísticas da biblioteca
 * (/api/library/stats) e avaliações do usuário (/api/reviews/my).
 */
import { AuthApi, GamesApi, LibraryApi, ReviewsApi } from "../api.js";
import { handleAuthError } from "../auth.js";
import {
  el,
  emptyState,
  errorState,
  formatDate,
  formatHours,
  formatScore,
  gameCard,
  getEnums,
  render,
} from "../ui.js";

const EMPTY_STATS = { total_games: 0, total_hours: 0, games_by_status: {} };
const REVIEWS_STEP = 5;
const PLAYING_LIMIT = 4;

const dom = {};
let visibleReviews = REVIEWS_STEP;

const emptyIfNotFound = (fallback) => (error) => {
  if (error.status === 404) return fallback; // usuário ainda sem biblioteca
  throw error;
};

/* ---------- Cabeçalho ---------- */
function renderHead(user) {
  const isAdmin = user.user_type === "AdminUser";
  dom.head.removeAttribute("aria-busy");
  render(
    dom.head,
    el("span", { class: "avatar avatar--lg", "aria-hidden": "true" }, (user.name || "?").slice(0, 1).toUpperCase()),
    el(
      "div",
      { class: "profile-head__info" },
      el("h1", {}, user.name),
      el(
        "p",
        { class: "profile-head__meta" },
        el("span", {}, user.email),
        el("span", { class: `role-badge${isAdmin ? " role-badge--admin" : ""}` }, isAdmin ? "Administrador" : "Jogador")
      )
    )
  );
}

/* ---------- Indicadores ---------- */
function renderTiles(stats, reviews) {
  const average = reviews.length ? reviews.reduce((sum, review) => sum + review.score, 0) / reviews.length : null;
  const values = [
    stats.total_games.toLocaleString("pt-BR"),
    formatHours(stats.total_hours),
    reviews.length.toLocaleString("pt-BR"),
    average === null ? "–" : formatScore(Math.round(average * 10) / 10),
  ];
  dom.stats.querySelectorAll("dd").forEach((dd, index) => {
    dd.textContent = values[index];
  });
}

/* ---------- Distribuição por status (barra empilhada) ---------- */
function percent(value, total) {
  return total ? Math.round((value / total) * 100) : 0;
}

function renderStatus(stats) {
  const total = stats.total_games;
  if (!total) {
    render(
      dom.status,
      emptyState({
        title: "Nenhum jogo na biblioteca",
        text: "Adicione jogos pelo catálogo para ver como sua biblioteca se distribui.",
        action: { href: "/catalogo", label: "Explorar o catálogo" },
        iconName: "library",
      })
    );
    return;
  }

  const rows = (getEnums().statuses || []).map((option) => {
    const count = stats.games_by_status?.[option.value] ?? 0;
    return { ...option, count, pct: percent(count, total) };
  });

  const tooltip = el("div", { class: "chart-tooltip", role: "tooltip", hidden: true });

  const showTip = (segment, row) => {
    tooltip.replaceChildren(el("strong", {}, row.label), el("span", {}, `${row.count} ${row.count === 1 ? "jogo" : "jogos"}, ${row.pct}%`));
    tooltip.hidden = false;
    const bar = segment.parentElement.getBoundingClientRect();
    const box = segment.getBoundingClientRect();
    const center = box.left - bar.left + box.width / 2;
    tooltip.style.left = `${Math.min(Math.max(center, 70), bar.width - 70)}px`;
  };
  const hideTip = () => {
    tooltip.hidden = true;
  };

  const bar = el(
    "div",
    { class: "status-bar", role: "group", "aria-label": "Distribuição da biblioteca por status" },
    rows
      .filter((row) => row.count > 0)
      .map((row) => {
        const segment = el("div", {
          class: "status-bar__segment",
          dataset: { status: row.value },
          style: `flex-grow: ${row.count}`,
          tabindex: "0",
          role: "img",
          "aria-label": `${row.label}: ${row.count} ${row.count === 1 ? "jogo" : "jogos"}, ${row.pct}%`,
        });
        segment.addEventListener("mouseenter", () => showTip(segment, row));
        segment.addEventListener("focus", () => showTip(segment, row));
        segment.addEventListener("mouseleave", hideTip);
        segment.addEventListener("blur", hideTip);
        return segment;
      })
  );

  // A legenda é também a visualização em tabela dos dados
  const legend = el(
    "table",
    { class: "status-legend" },
    el("caption", { class: "visually-hidden" }, "Quantidade de jogos por status"),
    el("thead", { class: "visually-hidden" }, el("tr", {}, el("th", { scope: "col" }, "Status"), el("th", { scope: "col" }, "Jogos"), el("th", { scope: "col" }, "Percentual"))),
    el(
      "tbody",
      {},
      rows.map((row) =>
        el(
          "tr",
          { dataset: { status: row.value } },
          el("th", { scope: "row" }, el("a", { href: `/biblioteca?status=${row.value}`, class: "status-badge", dataset: { status: row.value } }, row.label)),
          el("td", { class: "status-legend__count" }, String(row.count)),
          el("td", { class: "status-legend__pct" }, `${row.pct}%`)
        )
      )
    )
  );

  render(dom.status, el("div", { class: "status-chart" }, el("div", { class: "status-chart__plot" }, bar, tooltip), legend));
}

/* ---------- Jogando agora ---------- */
function renderPlaying(items, gamesById) {
  const playing = items
    .filter((item) => item.status === "playing" && gamesById.has(item.game_id))
    .sort((a, b) => String(b.added_at).localeCompare(String(a.added_at)));

  if (!playing.length) {
    render(dom.playing, el("p", { class: "muted" }, "Nenhum jogo marcado como Jogando no momento."));
    return;
  }

  render(
    dom.playing,
    el(
      "div",
      { class: "game-grid game-grid--compact" },
      playing.slice(0, PLAYING_LIMIT).map((item) => gameCard(gamesById.get(item.game_id), { status: "playing", meta: formatHours(item.hours_played) }))
    )
  );
}

/* ---------- Avaliações ---------- */
function renderReviews(reviews, gamesById) {
  if (!reviews.length) {
    render(dom.reviews, el("p", { class: "muted" }, "Você ainda não avaliou nenhum jogo. Abra um jogo no catálogo para dar sua nota."));
    return;
  }

  const sorted = [...reviews].sort((a, b) => String(b.updated_at).localeCompare(String(a.updated_at)));
  const visible = sorted.slice(0, visibleReviews);

  const list = el(
    "ul",
    { class: "my-reviews", role: "list" },
    visible.map((review) => {
      const game = gamesById.get(review.game_id);
      return el(
        "li",
        { class: "my-review" },
        el("span", { class: "score", "aria-label": `Nota ${review.score} de 10` }, String(review.score)),
        el(
          "div",
          { class: "my-review__body" },
          game ? el("a", { class: "my-review__game", href: `/jogos/${game.id}#reviews-title` }, game.name) : el("span", { class: "my-review__game" }, "Jogo indisponível"),
          review.text ? el("p", { class: "my-review__text" }, review.text) : null,
          el("p", { class: "my-review__date" }, formatDate(review.updated_at))
        )
      );
    })
  );

  const remaining = sorted.length - visible.length;
  const more =
    remaining > 0
      ? el(
          "button",
          {
            type: "button",
            class: "btn btn--secondary",
            onclick: () => {
              visibleReviews = sorted.length;
              renderReviews(reviews, gamesById);
            },
          },
          `Mostrar todas (${sorted.length})`
        )
      : null;

  render(dom.reviews, list, more);
}

/* ---------- Carregamento ---------- */
async function load() {
  try {
    const [user, stats, items, reviews, games] = await Promise.all([
      AuthApi.me(),
      LibraryApi.stats().catch(emptyIfNotFound(EMPTY_STATS)),
      LibraryApi.list().catch(emptyIfNotFound([])),
      ReviewsApi.mine(),
      GamesApi.list(),
    ]);
    const gamesById = new Map(games.map((game) => [game.id, game]));

    renderHead(user);
    renderTiles(stats, reviews);
    renderStatus(stats);
    renderPlaying(items, gamesById);
    renderReviews(reviews, gamesById);
  } catch (error) {
    if (handleAuthError(error)) return;
    render(dom.root, errorState({ title: "Não foi possível carregar seu perfil", text: error.message, onRetry: () => window.location.reload() }));
  }
}

export function init() {
  dom.root = document.getElementById("profile");
  dom.head = document.getElementById("profile-head");
  dom.stats = document.getElementById("profile-stats");
  dom.status = document.getElementById("profile-status");
  dom.playing = document.getElementById("profile-playing");
  dom.reviews = document.getElementById("profile-reviews");
  load();
}

