"""Rotas HTML do frontend.

Este blueprint apenas renderiza templates. Todos os dados e regras de
negócio continuam na API JSON (/api/...), consumida pelo JavaScript.
A sessão é somente lida aqui; quem a cria e encerra é a API de auth.
"""
from functools import wraps
from urllib.parse import urlsplit

from flask import Blueprint, g, redirect, render_template, request, session, url_for

from app.domain.enums.game_status import GameStatus
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform
from app.repositories.user_repository import UserRepository

pages_bp = Blueprint("pages", __name__)

# Rótulos de exibição (apresentação apenas; os valores vêm dos enums)
GENRE_LABELS = {
    Genre.ACTION: "Ação",
    Genre.ADVENTURE: "Aventura",
    Genre.RPG: "RPG",
    Genre.FPS: "FPS",
    Genre.STRATEGY: "Estratégia",
    Genre.SIMULATION: "Simulação",
    Genre.RACING: "Corrida",
    Genre.HORROR: "Terror",
    Genre.INDIE: "Indie",
}

PLATFORM_LABELS = {
    Platform.PC: "PC",
    Platform.PLAYSTATION_4: "PlayStation 4",
    Platform.PLAYSTATION_5: "PlayStation 5",
    Platform.XBOX_ONE: "Xbox One",
    Platform.XBOX_SERIES: "Xbox Series X|S",
    Platform.NINTENDO_SWITCH: "Nintendo Switch",
}

STATUS_LABELS = {
    GameStatus.BACKLOG: "Quero jogar",
    GameStatus.PLAYING: "Jogando",
    GameStatus.COMPLETED: "Concluído",
    GameStatus.ABANDONED: "Abandonado",
}


def _options(enum_cls, labels):
    return [{"value": item.value, "label": labels.get(item, item.value)} for item in enum_cls]


def get_page_user():
    """Usuário da sessão atual (ou None), sem modificar a sessão."""
    if "page_user" not in g:
        user = None
        user_id = session.get("user_id")

        if user_id is not None:
            found = UserRepository().find_by_id(user_id)
            if found is not None and found.is_active:
                user = found

        g.page_user = user

    return g.page_user


def _is_admin(user):
    return user is not None and user.access_resource("admin")


def _safe_next(target):
    """Aceita apenas caminhos relativos do próprio site."""
    if not target:
        return None
    # Navegadores tratam "\" como "/" ("/\evil.com" vira "//evil.com")
    if "\\" in target or any(ord(char) < 0x20 or ord(char) == 0x7F for char in target):
        return None
    if not target.startswith("/") or target.startswith("//"):
        return None
    parts = urlsplit(target)
    if parts.scheme or parts.netloc:
        return None
    return target


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if get_page_user() is None:
            return redirect(url_for("pages.login", next=request.path))
        return view(*args, **kwargs)

    return wrapper


def guest_only(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if get_page_user() is not None:
            return redirect(_safe_next(request.args.get("next")) or url_for("pages.home"))
        return view(*args, **kwargs)

    return wrapper


@pages_bp.app_context_processor
def inject_globals():
    user = get_page_user()
    return {
        "current_user": user,
        "is_admin": _is_admin(user),
        "enums": {
            "genres": _options(Genre, GENRE_LABELS),
            "platforms": _options(Platform, PLATFORM_LABELS),
            "statuses": _options(GameStatus, STATUS_LABELS),
        },
    }


@pages_bp.app_errorhandler(404)
def not_found(error):
    # Na API, mantém a resposta padrão (contrato inalterado)
    if request.path.startswith("/api/"):
        return error
    return render_template("errors/404.html"), 404


@pages_bp.route("/")
def home():
    return render_template("index.html")


@pages_bp.route("/catalogo")
def catalog():
    return render_template("catalog.html")


@pages_bp.route("/jogos/<int:game_id>")
def game_detail(game_id):
    return render_template("game_detail.html", game_id=game_id)


@pages_bp.route("/entrar")
@guest_only
def login():
    return render_template("login.html", next_url=_safe_next(request.args.get("next")))


@pages_bp.route("/cadastro")
@guest_only
def register():
    return render_template("register.html", next_url=_safe_next(request.args.get("next")))


@pages_bp.route("/biblioteca")
@login_required
def library():
    return render_template("library.html")


@pages_bp.route("/perfil")
@login_required
def profile():
    return render_template("profile.html")


@pages_bp.route("/admin")
@login_required
def admin():
    if not _is_admin(get_page_user()):
        return render_template("errors/403.html"), 403
    return render_template("admin/catalog.html")
