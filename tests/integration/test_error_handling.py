"""Respostas de erro da API: sessão de contas desativadas, integração RAWG
e validação do payload de jogos (casos que antes resultavam em 500)."""
from datetime import date
from unittest.mock import Mock

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.domain.entities.admin_user import AdminUser
from app.domain.entities.game import Game
from app.domain.entities.regular_user import RegularUser
from app.domain.exceptions.domain_exceptions import (
    ServiceUnavailableError,
    ValidationError,
)
from app.persistence.database import db
from app.repositories.game_repository import GameRepository
from app.repositories.user_repository import UserRepository
from app.services.catalog_service import CatalogService

PASSWORD = "password123"

INCOMPLETE_RAWG_DETAILS = {
    "name": "Fan Game",
    "released": "2021-01-01",
    "developers": [],
}

COMPLETE_RAWG_DETAILS = {
    "name": "Hollow Knight",
    "description_raw": "Metroidvania.",
    "released": "2017-02-24",
    "background_image": "https://example.com/hk.jpg",
    "developers": [{"name": "Team Cherry"}],
    "genres": [{"name": "Indie"}],
    "platforms": [{"platform": {"name": "PC"}}],
}


@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret",
    })

    with application.app_context():
        db.drop_all()
        db.create_all()

        users = UserRepository()
        users.save(AdminUser(
            name="Admin",
            email="admin@example.com",
            password_hash=generate_password_hash(PASSWORD),
        ))
        users.save(RegularUser(
            name="User",
            email="user@example.com",
            password_hash=generate_password_hash(PASSWORD),
        ))

        GameRepository().save(Game(
            name="The Witcher 3",
            description="RPG de mundo aberto",
            developer="CD Projekt Red",
            release_date=date(2015, 5, 19),
        ))

        yield application

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email):
    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": PASSWORD},
    )
    assert response.status_code == 200
    return client


def deactivate(email):
    users = UserRepository()
    user = users.find_by_email(email)
    user.deactivate()
    users.save(user)


def session_user_id(client):
    with client.session_transaction() as session:
        return session.get("user_id")


class FakeRawgClient:
    details = COMPLETE_RAWG_DETAILS

    def search_games(self, name, page_size=10):
        return {"results": []}

    def get_game_details(self, game_id):
        return self.details


# ---------- Sessão de contas desativadas ou removidas ----------

def test_library_rejects_deactivated_user_and_clears_session(client):
    login(client, "user@example.com")
    deactivate("user@example.com")

    response = client.get("/api/library")

    assert response.status_code == 401
    assert "error" in response.get_json()
    assert session_user_id(client) is None


def test_reviews_reject_deactivated_user_and_clear_session(client):
    login(client, "user@example.com")
    deactivate("user@example.com")

    response = client.post(
        "/api/reviews/game/1",
        json={"score": 8, "text": "Ótimo"},
    )

    assert response.status_code == 401
    assert session_user_id(client) is None


def test_library_rejects_removed_user_and_clears_session(client):
    login(client, "user@example.com")
    users = UserRepository()
    users.delete(users.find_by_email("user@example.com"))

    response = client.get("/api/library")

    assert response.status_code == 401
    assert session_user_id(client) is None


def test_active_user_keeps_access_to_library(client):
    login(client, "user@example.com")
    # A biblioteca só é criada ao adicionar o primeiro jogo
    assert client.post("/api/library", json={"game_id": 1}).status_code == 201

    response = client.get("/api/library")

    assert response.status_code == 200
    assert session_user_id(client) is not None


# ---------- Integração RAWG (serviço) ----------

def admin():
    return AdminUser(
        name="Admin",
        email="admin@example.com",
        password_hash="hash",
    )


def test_service_import_with_incomplete_rawg_data_raises_validation_error():
    rawg_client = Mock()
    rawg_client.get_game_details.return_value = INCOMPLETE_RAWG_DETAILS
    service = CatalogService(Mock(), rawg_client)

    with pytest.raises(ValidationError):
        service.import_external_game(admin(), 123)


def test_service_without_rawg_key_raises_service_unavailable(monkeypatch):
    monkeypatch.delenv("RAWG_API_KEY", raising=False)
    service = CatalogService(Mock())

    with pytest.raises(ServiceUnavailableError):
        service.search_external_games(admin(), "Hollow Knight")

    with pytest.raises(ServiceUnavailableError):
        service.import_external_game(admin(), 123)


# ---------- Integração RAWG (rotas) ----------

def test_import_with_incomplete_rawg_data_returns_400_json(client, monkeypatch):
    monkeypatch.setattr(FakeRawgClient, "details", INCOMPLETE_RAWG_DETAILS)
    monkeypatch.setattr(
        "app.services.catalog_service.RawgClient",
        FakeRawgClient,
    )
    login(client, "admin@example.com")

    response = client.post("/api/games/external/import/123")

    assert response.status_code == 400
    assert response.get_json()["error"]


def test_import_with_complete_rawg_data_still_returns_201(client, monkeypatch):
    monkeypatch.setattr(
        "app.services.catalog_service.RawgClient",
        FakeRawgClient,
    )
    login(client, "admin@example.com")

    response = client.post("/api/games/external/import/9767")

    assert response.status_code == 201
    assert response.get_json()["game"]["name"] == "Hollow Knight"


@pytest.mark.parametrize("method, url", [
    ("get", "/api/games/external/search?q=hollow"),
    ("post", "/api/games/external/import/123"),
])
def test_rawg_routes_without_api_key_return_503_json(
    client, monkeypatch, method, url
):
    monkeypatch.delenv("RAWG_API_KEY", raising=False)
    login(client, "admin@example.com")

    response = getattr(client, method)(url)

    assert response.status_code == 503
    assert response.get_json()["error"]


def test_regular_user_still_gets_403_without_rawg_key(client, monkeypatch):
    monkeypatch.delenv("RAWG_API_KEY", raising=False)
    login(client, "user@example.com")

    response = client.get("/api/games/external/search?q=hollow")

    assert response.status_code == 403


# ---------- Payload de POST/PUT /api/games ----------

def game_payload(**overrides):
    payload = {
        "name": "Celeste",
        "description": "Plataforma",
        "developer": "Maddy Makes Games",
        "release_date": "2018-01-25",
        "genres": ["indie"],
        "platforms": ["pc"],
    }
    payload.update(overrides)
    return payload


def test_create_game_without_description_uses_empty_text(client):
    login(client, "admin@example.com")
    payload = game_payload()
    del payload["description"]

    response = client.post("/api/games", json=payload)

    assert response.status_code == 201
    assert response.get_json()["description"] == ""


def test_update_game_without_description_uses_empty_text(client):
    login(client, "admin@example.com")
    payload = game_payload(name="The Witcher 3")
    del payload["description"]

    response = client.put("/api/games/1", json=payload)

    assert response.status_code == 200
    assert response.get_json()["description"] == ""


@pytest.mark.parametrize("overrides", [
    {"name": 123},
    {"developer": ["Maddy"]},
    {"description": 42},
    {"cover_url": 10},
    {"genres": [1]},
    {"platforms": [None]},
    {"genres": "indie"},
    {"platforms": {"pc": True}},
])
@pytest.mark.parametrize("method, url", [
    ("post", "/api/games"),
    ("put", "/api/games/1"),
])
def test_game_payload_with_wrong_types_returns_400(
    client, method, url, overrides
):
    login(client, "admin@example.com")

    response = getattr(client, method)(url, json=game_payload(**overrides))

    assert response.status_code == 400
    assert response.get_json()["error"]
