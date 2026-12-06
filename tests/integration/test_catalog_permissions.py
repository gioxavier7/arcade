from datetime import date

import pytest
from app import create_app
from app.persistence.database import db
from app.repositories.game_repository import GameRepository
from app.repositories.user_repository import UserRepository
from app.domain.entities.game import Game
from app.domain.entities.admin_user import AdminUser
from app.domain.entities.regular_user import RegularUser
from werkzeug.security import generate_password_hash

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

        repository = UserRepository()

        admin = AdminUser(
            name="Admin",
            email="admin@example.com",
            password_hash=generate_password_hash("password123"),
        )

        regular = RegularUser(
            name="User",
            email="user@example.com",
            password_hash=generate_password_hash("password123"),
        )

        repository.save(admin)
        repository.save(regular)

        game = Game(
            name="The Witcher 3",
            description="RPG de mundo aberto",
            developer="CD Projekt Red",
            release_date=date(2015, 5, 19),
        )

        GameRepository().save(game)

    yield application

    with application.app_context():
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

def login(client, email):
    return client.post(
        "/api/auth/login",
        json={"email": email, "password": "password123"},
    )

def game_data(name="Cyberpunk 2077"):
    return {
        "name": name,
        "description": "RPG futurista",
        "developer": "CD Projekt Red",
        "release_date": "2020-12-10",
        "genres": ["RPG"],
        "platforms": ["PC"],
    }

def test_unauthenticated_cannot_register_game(client):
    response = client.post("/api/games", json=game_data())
    assert response.status_code == 401

def test_regular_user_cannot_register_game(client):
    login(client, "user@example.com")

    response = client.post("/api/games", json=game_data())

    assert response.status_code == 403

def test_admin_can_register_game(client):
    login(client, "admin@example.com")

    response = client.post("/api/games", json=game_data())

    assert response.status_code == 201

def test_unauthenticated_cannot_update_game(client):
    response = client.put("/api/games/1", json=game_data())
    assert response.status_code == 401

def test_regular_user_cannot_update_game(client):
    login(client, "user@example.com")

    response = client.put("/api/games/1", json=game_data())
    assert response.status_code == 403

def test_admin_can_update_game(client):
    login(client, "admin@example.com")

    response = client.put(
        "/api/games/1",
        json=game_data("The Witcher 3 - Updated"),
    )

    assert response.status_code == 200

def test_unauthenticated_cannot_delete_game(client):
    response = client.delete("/api/games/1")
    assert response.status_code == 401

def test_regular_user_cannot_delete_game(client):
    login(client, "user@example.com")

    response = client.delete("/api/games/1")
    assert response.status_code == 403

def test_admin_can_delete_game(client):
    login(client, "admin@example.com")

    response = client.delete("/api/games/1")
    assert response.status_code == 200
