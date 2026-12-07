import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.domain.entities.admin_user import AdminUser
from app.domain.entities.regular_user import RegularUser
from app.persistence.database import db
from app.repositories.user_repository import UserRepository


@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret",
    })

    with application.app_context():
        db.create_all()
        repository = UserRepository()
        repository.save(AdminUser(
            name="Admin",
            email="admin@example.com",
            password_hash=generate_password_hash("password123"),
        ))
        repository.save(RegularUser(
            name="Ana Souza",
            email="user@example.com",
            password_hash=generate_password_hash("password123"),
        ))

    yield application

    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email):
    response = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    assert response.status_code == 200


@pytest.mark.parametrize("path", ["/", "/catalogo", "/jogos/1", "/entrar", "/cadastro"])
def test_public_pages_render_html(client, path):
    response = client.get(path)

    assert response.status_code == 200
    assert response.mimetype == "text/html"
    assert b'name="csrf-token"' in response.data
    assert b'id="arcadia-enums"' in response.data


@pytest.mark.parametrize("path", ["/biblioteca", "/perfil", "/admin"])
def test_private_pages_redirect_anonymous_to_login(client, path):
    response = client.get(path)

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/entrar?next=")


def test_logged_user_sees_private_pages_and_name(client):
    login(client, "user@example.com")

    response = client.get("/biblioteca")

    assert response.status_code == 200
    assert b"Ana" in response.data
    assert b'data-authenticated="true"' in response.data


def test_admin_page_forbidden_for_regular_user(client):
    login(client, "user@example.com")

    response = client.get("/admin")

    assert response.status_code == 403
    assert b"Acesso restrito" in response.data


def test_admin_page_allowed_for_admin(client):
    login(client, "admin@example.com")

    response = client.get("/admin")

    assert response.status_code == 200
    assert b"/admin" in response.data


def test_login_page_redirects_logged_user(client):
    login(client, "user@example.com")

    response = client.get("/entrar?next=/biblioteca")

    assert response.status_code == 302
    assert response.headers["Location"] == "/biblioteca"


def test_login_ignores_external_next(client):
    login(client, "user@example.com")

    response = client.get("/entrar?next=//evil.example.com")

    assert response.headers["Location"] == "/"


def test_unknown_page_renders_html_404(client):
    response = client.get("/nao-existe")

    assert response.status_code == 404
    assert response.mimetype == "text/html"
    assert "Página não encontrada".encode() in response.data


def test_unknown_api_route_keeps_default_404(client):
    response = client.get("/api/nao-existe")

    assert response.status_code == 404
    assert "Página não encontrada".encode() not in response.data


def test_pages_do_not_change_session(client):
    login(client, "user@example.com")
    with client.session_transaction() as session:
        before = dict(session)

    client.get("/perfil")

    with client.session_transaction() as session:
        assert dict(session) == before


def test_login_page_has_form_and_safe_next(client):
    response = client.get("/entrar?next=/biblioteca")

    assert b'id="login-form"' in response.data
    assert b'data-next="/biblioteca"' in response.data
    assert b'autocomplete="current-password"' in response.data


def test_login_page_drops_external_next(client):
    response = client.get("/entrar?next=https://evil.example.com")

    assert b'data-next=""' in response.data


def test_register_page_has_form_and_forwards_next(client):
    response = client.get("/cadastro?next=/biblioteca")

    assert b'id="register-form"' in response.data
    assert b'minlength="8"' in response.data
    assert b'data-next="/biblioteca"' in response.data


@pytest.mark.parametrize("target", [
    "//evil.example.com",
    "/\\evil.example.com",
    "/\\/evil.example.com",
    "https://evil.example.com",
    "/\r\nSet-Cookie:x=1",
    "javascript:alert(1)",
])
def test_next_rejects_unsafe_targets(client, target):
    response = client.get("/entrar", query_string={"next": target})

    assert b'data-next=""' in response.data


def test_next_rejects_control_characters(client):
    response = client.get("/entrar", query_string={"next": "/biblioteca\t//evil.example.com"})

    assert b'data-next=""' in response.data


def test_catalog_page_renders_filters_from_enums(client):
    response = client.get("/catalogo")

    assert b'id="catalog-filters"' in response.data
    assert b'data-genre="rpg"' in response.data
    assert b'value="nintendo_switch"' in response.data
    # a busca da barra superior não é duplicada no catálogo
    assert b'id="nav-search"' not in response.data


def test_game_detail_page_passes_game_id(client):
    response = client.get("/jogos/42")

    assert response.status_code == 200
    assert b'data-game-id="42"' in response.data


def test_body_exposes_only_user_id_and_admin_hint(client):
    login(client, "admin@example.com")

    response = client.get("/")

    assert b'data-is-admin="true"' in response.data
    assert b"admin@example.com" not in response.data


def test_library_page_renders_status_tabs(client):
    login(client, "user@example.com")

    response = client.get("/biblioteca")

    assert b'id="library-tabs"' in response.data
    for status in (b"backlog", b"playing", b"completed", b"abandoned"):
        assert b'data-status="' + status + b'"' in response.data
    assert "Quero jogar".encode() in response.data


def test_profile_page_renders_sections(client):
    login(client, "user@example.com")

    response = client.get("/perfil")

    assert response.status_code == 200
    for section in (b'id="profile-stats"', b'id="profile-status"', b'id="profile-playing"', b'id="profile-reviews"'):
        assert section in response.data


def test_home_shows_continue_section_only_for_logged_user(client):
    anonymous = client.get("/")
    assert b'id="recent-shelf"' in anonymous.data
    assert b'id="home-continue"' not in anonymous.data
    assert "Criar conta".encode() in anonymous.data

    login(client, "user@example.com")
    logged = client.get("/")
    assert b'id="home-continue"' in logged.data


def test_admin_page_renders_form_with_enums(client):
    login(client, "admin@example.com")

    response = client.get("/admin")

    assert b'id="game-form"' in response.data
    assert b'name="genres" value="horror"' in response.data
    assert b'name="platforms" value="xbox_series"' in response.data
    assert b'id="import-form"' in response.data
