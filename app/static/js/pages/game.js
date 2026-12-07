/**
 * Detalhes do jogo: ficha, controle da biblioteca e avaliações.
 */
import { GamesApi, LibraryApi, ReviewsApi } from "../api.js";
import { handleAuthError, isLoggedIn } from "../auth.js";
import {
  confirmDialog,
  coverImage,
  currentUserId,
  el,
  errorState,
  formatDate,
  formatScore,
  genreLabel,
  getEnums,
  platformLabel,
  releaseYear,
  render,
  toast,
  withBusy,
} from "../ui.js";

const REVIEWS_STEP = 10;

const page = {
  root: null,
  gameId: null,
  game: null,
  libraryItem: null,
  reviews: [],
  average: 0,
  editing: false,
  visibleReviews: REVIEWS_STEP,
};

const slots = {};

/* ---------- Carregamento ---------- */
async function fetchLibraryItem() {
  if (!isLoggedIn()) return null;
  try {
    const items = await LibraryApi.list();
    return items.find((item) => item.game_id === page.gameId) ?? null;
  } catch (error) {
    if (error.status === 404) return null; // usuário ainda não tem biblioteca
    throw error;
  }
}

async function fetchReviews() {
  const [reviews, average] = await Promise.all([ReviewsApi.forGame(page.gameId), ReviewsApi.average(page.gameId)]);
  page.reviews = reviews;
  page.average = Number(average?.average) || 0;
}

async function load() {
  try {
    const [game, item] = await Promise.all([GamesApi.get(page.gameId), fetchLibraryItem(), fetchReviews()]);
    page.game = game;
    page.libraryItem = item;
    renderPage();
  } catch (error) {
    if (handleAuthError(error)) return;
    renderLoadError(error);
  }
}

function renderLoadError(error) {
  const notFound = error.status === 404;
  document.title = `${notFound ? "Jogo não encontrado" : "Erro"} | Arcadia`;
  const state = errorState({
    title: notFound ? "Jogo não encontrado" : "Não foi possível carregar este jogo",
    text: notFound ? "Ele pode ter sido removido do catálogo." : error.message,
    onRetry: notFound ? null : () => window.location.reload(),
  });
  if (notFound) state.append(el("a", { class: "btn btn--primary", href: "/catalogo" }, "Ir para o catálogo"));
  render(page.root, el("div", { class: "container page-state" }, state));
}

/* ---------- Página ---------- */
function renderPage() {
  const { game } = page;
  document.title = `${game.name} | Arcadia`;

  slots.rating = el("div", { class: "rating-summary" });
  slots.library = el("div", { class: "library-control" });
  slots.reviewSummary = el("p", { class: "reviews__summary" });
  slots.composer = el("div", { class: "reviews__composer" });
  slots.reviewList = el("div", { class: "reviews__list" });

  const year = releaseYear(game.release_date);

  const hero = el(
    "section",
    { class: "game-hero", "aria-labelledby": "game-title" },
    game.cover_url ? el("div", { class: "game-hero__backdrop", "aria-hidden": "true" }, coverImage(game, { eager: true })) : null,
    el(
      "div",
      { class: "container game-hero__inner" },
      el("div", { class: "cover game-hero__cover" }, coverImage(game, { eager: true })),
      el(
        "div",
        { class: "game-hero__info" },
        el("nav", { class: "breadcrumb", "aria-label": "Você está em" }, el("a", { href: "/catalogo" }, "Catálogo")),
        el("h1", { id: "game-title" }, game.name),
        el("p", { class: "game-hero__byline" }, [game.developer, year].filter(Boolean).join(", ")),
        slots.rating,
        slots.library
      )
    )
  );

  const body = el(
    "div",
    { class: "container game-body" },
    el("section", { class: "game-about", "aria-labelledby": "about-title" }, el("h2", { id: "about-title" }, "Sobre o jogo"), description(game.description)),
    factSheet(game)
  );

  const reviews = el(
    "section",
    { class: "container reviews", "aria-labelledby": "reviews-title" },
    el("div", { class: "reviews__head" }, el("h2", { id: "reviews-title" }, "Avaliações"), slots.reviewSummary),
    slots.composer,
    slots.reviewList
  );

  render(page.root, hero, body, reviews);
  renderRating();
  renderLibrary();
  renderReviews();
}

function description(text) {
  const paragraphs = String(text || "")
    .split(/\n\s*\n/)
    .map((part) => part.trim())
    .filter(Boolean);
  if (!paragraphs.length) return el("p", { class: "muted" }, "Este jogo ainda não tem descrição.");
  return el("div", { class: "prose" }, paragraphs.map((part) => el("p", {}, part)));
}

function factSheet(game) {
  const row = (term, value) => el("div", { class: "facts__row" }, el("dt", {}, term), el("dd", {}, value));
  const chips = (values, label, param) =>
    values.length
      ? el(
          "ul",
          { class: "chip-list", role: "list" },
          values.map((value) => el("li", {}, el("a", { class: "chip", href: `/catalogo?${param}=${encodeURIComponent(value)}` }, label(value))))
        )
      : el("span", { class: "muted" }, "Não informado");

  return el(
    "aside",
    { class: "panel facts", "aria-labelledby": "facts-title" },
    el("h2", { id: "facts-title", class: "facts__title" }, "Ficha técnica"),
    el(
      "dl",
      {},
      row("Desenvolvedora", game.developer),
      row("Lançamento", formatDate(game.release_date, { day: "numeric", month: "long", year: "numeric" }) ?? "Não informado"),
      row("Gêneros", chips(game.genres, genreLabel, "genre")),
      row("Plataformas", chips(game.platforms, platformLabel, "platform"))
    )
  );
}

/* ---------- Nota média ---------- */
function reviewCountLabel(count) {
  return count === 1 ? "1 avaliação" : `${count} avaliações`;
}

function renderRating() {
  const count = page.reviews.length;
  if (!count) {
    render(slots.rating, el("p", { class: "rating-summary__empty" }, "Ainda sem avaliações"));
    slots.reviewSummary.textContent = "Ninguém avaliou este jogo ainda.";
    return;
  }
  render(
    slots.rating,
    el("span", { class: "score score--lg" }, formatScore(page.average)),
    el("span", { class: "rating-summary__text" }, el("strong", {}, "de 10"), el("span", {}, reviewCountLabel(count)))
  );
  slots.reviewSummary.textContent = `Média ${formatScore(page.average)} em ${reviewCountLabel(count)}.`;
}

/* ---------- Biblioteca ---------- */
function renderLibrary() {
  if (!isLoggedIn()) {
    const next = encodeURIComponent(window.location.pathname);
    render(slots.library, el("a", { class: "btn btn--primary btn--lg", href: `/entrar?next=${next}` }, "Entrar para adicionar à biblioteca"));
    return;
  }

  if (!page.libraryItem) {
    const add = el("button", { type: "button", class: "btn btn--primary btn--lg" }, "Adicionar à biblioteca");
    add.addEventListener("click", () => addToLibrary(add));
    render(slots.library, add);
    return;
  }

  const select = el(
    "select",
    { class: "select", id: "library-status" },
    (getEnums().statuses || []).map((option) =>
      el("option", { value: option.value, selected: option.value === page.libraryItem.status }, option.label)
    )
  );
  select.addEventListener("change", () => changeStatus(select));

  render(
    slots.library,
    el(
      "div",
      { class: "library-control__current", dataset: { status: page.libraryItem.status } },
      el("label", { class: "label", for: "library-status" }, "Na sua biblioteca"),
      el("div", { class: "library-control__row" }, select, el("a", { class: "btn btn--secondary", href: "/biblioteca" }, "Ver biblioteca"))
    )
  );
}

async function addToLibrary(button) {
  try {
    page.libraryItem = await withBusy(button, () => LibraryApi.add(page.gameId));
    renderLibrary();
    toast("Jogo adicionado à biblioteca.", "success");
    document.getElementById("library-status")?.focus();
  } catch (error) {
    if (handleAuthError(error)) return;
    toast(error.message, "error");
  }
}

async function changeStatus(select) {
  const previous = page.libraryItem.status;
  select.disabled = true;
  try {
    page.libraryItem = await LibraryApi.setStatus(page.gameId, select.value);
    select.closest("[data-status]").dataset.status = page.libraryItem.status;
    toast("Status atualizado.", "success");
  } catch (error) {
    if (handleAuthError(error)) return;
    select.value = previous;
    toast(error.message, "error");
  } finally {
    select.disabled = false;
  }
}

/* ---------- Avaliações ---------- */
function ownReview() {
  const uid = currentUserId();
  return uid ? page.reviews.find((review) => review.user_id === uid) ?? null : null;
}

function renderReviews() {
  renderRating();
  renderComposer();
  renderReviewList();
}

function renderComposer() {
  if (!isLoggedIn()) {
    const next = encodeURIComponent(`${window.location.pathname}#reviews-title`);
    render(
      slots.composer,
      el(
        "div",
        { class: "panel reviews__login" },
        el("p", {}, "Entre na sua conta para avaliar este jogo."),
        el("a", { class: "btn btn--secondary", href: `/entrar?next=${next}` }, "Entrar")
      )
    );
    return;
  }

  const own = ownReview();
  if (own && !page.editing) {
    render(slots.composer);
    return;
  }
  render(slots.composer, reviewForm(own));
}

function reviewForm(review) {
  const editing = Boolean(review);
  const errorId = "review-form-error";

  const scores = el(
    "div",
    { class: "score-picker__options" },
    Array.from({ length: 10 }, (_, index) => {
      const value = index + 1;
      const id = `score-${value}`;
      return el(
        "div",
        { class: "score-picker__option" },
        el("input", { type: "radio", name: "score", id, value: String(value), checked: review?.score === value, required: true }),
        el("label", { for: id }, String(value))
      );
    })
  );

  const textarea = el("textarea", {
    class: "textarea",
    id: "review-text",
    name: "text",
    rows: "4",
    placeholder: "O que você achou do jogo?",
    "aria-describedby": errorId,
  });
  textarea.value = review?.text ?? "";

  const submit = el("button", { type: "submit", class: "btn btn--primary" }, editing ? "Salvar alterações" : "Publicar avaliação");
  const error = el("p", { class: "field-error", id: errorId, role: "alert" });

  const form = el(
    "form",
    { class: "panel review-form", novalidate: true },
    el("h3", { class: "review-form__title" }, editing ? "Editar sua avaliação" : "Avaliar este jogo"),
    el(
      "fieldset",
      { class: "score-picker", "aria-describedby": errorId },
      el("legend", { class: "label" }, "Sua nota, de 1 a 10"),
      scores
    ),
    el("div", { class: "field" }, el("label", { class: "label", for: "review-text" }, "Comentário (opcional)"), textarea),
    error,
    el(
      "div",
      { class: "review-form__actions" },
      editing
        ? el("button", { type: "button", class: "btn btn--ghost", onclick: () => { page.editing = false; renderComposer(); } }, "Cancelar")
        : null,
      submit
    )
  );

  form.addEventListener("change", () => {
    error.textContent = "";
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    error.textContent = "";
    const checked = form.querySelector('input[name="score"]:checked');
    if (!checked) {
      error.textContent = "Escolha uma nota de 1 a 10.";
      form.querySelector('input[name="score"]').focus();
      return;
    }

    const payload = { score: Number(checked.value), text: textarea.value.trim() || null };

    try {
      await withBusy(submit, () => (editing ? ReviewsApi.update(review.id, payload) : ReviewsApi.create(page.gameId, payload)));
      page.editing = false;
      toast(editing ? "Avaliação atualizada." : "Avaliação publicada.", "success");
      await refreshReviews();
    } catch (err) {
      if (handleAuthError(err)) return;
      if (err.status === 409) {
        toast(err.message, "error");
        await refreshReviews();
        return;
      }
      error.textContent = err.message;
    }
  });

  return form;
}

async function refreshReviews() {
  try {
    await fetchReviews();
    renderReviews();
  } catch (error) {
    toast(`Não foi possível atualizar as avaliações. ${error.message}`, "error");
  }
}

async function deleteReview(review) {
  const confirmed = await confirmDialog({
    title: "Excluir sua avaliação?",
    text: "A nota e o comentário serão removidos. Essa ação não pode ser desfeita.",
    confirmLabel: "Excluir avaliação",
    danger: true,
  });
  if (!confirmed) return;

  try {
    await ReviewsApi.remove(review.id);
    page.editing = false;
    toast("Avaliação excluída.", "success");
    await refreshReviews();
  } catch (error) {
    if (handleAuthError(error)) return;
    toast(error.message, "error");
  }
}

function sortedReviews() {
  const uid = currentUserId();
  return [...page.reviews].sort((a, b) => {
    if (a.user_id === uid) return -1;
    if (b.user_id === uid) return 1;
    return String(b.updated_at).localeCompare(String(a.updated_at));
  });
}

function wasEdited(review) {
  return Math.abs(new Date(review.updated_at) - new Date(review.created_at)) > 1000;
}

function reviewCard(review) {
  const mine = review.user_id === currentUserId();
  const author = mine ? "Você" : `Jogador #${review.user_id}`;
  const date = formatDate(review.updated_at);

  const actions = mine
    ? el(
        "div",
        { class: "review__actions" },
        el("button", { type: "button", class: "btn btn--ghost", onclick: () => startEditing() }, "Editar"),
        el("button", { type: "button", class: "btn btn--ghost review__delete", onclick: () => deleteReview(review) }, "Excluir")
      )
    : null;

  return el(
    "li",
    { class: `review${mine ? " review--mine" : ""}` },
    el(
      "div",
      { class: "review__head" },
      el("span", { class: "score", "aria-label": `Nota ${review.score} de 10` }, String(review.score)),
      el(
        "div",
        { class: "review__meta" },
        el("strong", {}, author),
        el("span", {}, [date, wasEdited(review) ? "editada" : null].filter(Boolean).join(", "))
      ),
      actions
    ),
    review.text ? el("p", { class: "review__text" }, review.text) : el("p", { class: "review__text muted" }, "Avaliou sem comentário.")
  );
}

function startEditing() {
  page.editing = true;
  renderComposer();
  slots.composer.querySelector('input[name="score"]:checked, input[name="score"]')?.focus();
}

function renderReviewList() {
  const reviews = sortedReviews();
  if (!reviews.length) {
    render(slots.reviewList, el("p", { class: "muted reviews__empty" }, isLoggedIn() ? "Seja a primeira pessoa a avaliar." : "Nenhuma avaliação publicada."));
    return;
  }

  const visible = reviews.slice(0, page.visibleReviews);
  const list = el("ul", { class: "reviews__items", role: "list" }, visible.map(reviewCard));
  const remaining = reviews.length - visible.length;
  const more =
    remaining > 0
      ? el(
          "button",
          {
            type: "button",
            class: "btn btn--secondary reviews__more",
            onclick: () => {
              page.visibleReviews += REVIEWS_STEP;
              renderReviewList();
            },
          },
          `Mostrar mais avaliações (${remaining})`
        )
      : null;

  render(slots.reviewList, list, more);
}

export function init() {
  page.root = document.getElementById("game-page");
  page.gameId = Number(page.root?.dataset.gameId);
  if (!page.root || !Number.isInteger(page.gameId)) return;
  load();
}
