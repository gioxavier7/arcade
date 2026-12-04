from datetime import date

import pytest
from app import create_app
from app.persistence.database import db
from app.repositories.game_repository import GameRepository
from app.domain.entities.game import Game
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform

@pytest.fixture
def client():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret",
    })

    with app.app_context():
        db.drop_all()
        db.create_all()

        game = Game(
            name="The Witcher 3",
            description="RPG de mundo aberto",
            developer="CD Projekt Red",
            release_date=date(2015, 5, 19),
        )
        game.add_genre(Genre.RPG)
        game.add_platform(Platform.PC)

        GameRepository().save(game)

        yield app.test_client()

        db.session.remove()
        db.drop_all()

@pytest.fixture
def authenticated_client(client):
    client.post(
        "/api/auth/register",
        json={
            "name": "Gi",
            "email": "gi@email.com",
            "password": "senha12345",
        },
    )

    client.post(
        "/api/auth/login",
        json={
            "email": "gi@email.com",
            "password": "senha12345",
        },
    )

    return client

def test_list_library_unauthenticated(client):
    response = client.get("/api/library")

    assert response.status_code == 401

def test_add_game(authenticated_client):
    response = authenticated_client.post(
        "/api/library",
        json={"game_id": 1},
    )

    assert response.status_code == 201
    assert response.json["game_id"] == 1

def test_add_nonexistent_game(authenticated_client):
    response = authenticated_client.post(
        "/api/library",
        json={"game_id": 999},
    )

    assert response.status_code == 404

def test_list_library(authenticated_client):
    authenticated_client.post(
        "/api/library",
        json={"game_id": 1},
    )

    response = authenticated_client.get("/api/library")

    assert response.status_code == 200
    assert len(response.json) == 1

def test_add_duplicate_game(authenticated_client):
    authenticated_client.post(
        "/api/library",
        json={"game_id": 1},
    )

    response = authenticated_client.post(
        "/api/library",
        json={"game_id": 1},
    )

    assert response.status_code == 400

def test_change_status(authenticated_client):
    authenticated_client.post(
        "/api/library",
        json={"game_id": 1},
    )

    response = authenticated_client.patch(
        "/api/library/1/status",
        json={"status": "PLAYING"},
    )

    assert response.status_code == 200
    assert response.json["status"] == "playing"

def test_register_hours(authenticated_client):
    authenticated_client.post(
        "/api/library",
        json={"game_id": 1},
    )

    response = authenticated_client.patch(
        "/api/library/1/hours",
        json={"hours": 15.5},
    )

    assert response.status_code == 200
    assert response.json["hours_played"] == 15.5

def test_register_invalid_hours(authenticated_client):
    authenticated_client.post(
        "/api/library",
        json={"game_id": 1},
    )

    response = authenticated_client.patch(
        "/api/library/1/hours",
        json={"hours": -5},
    )

    assert response.status_code == 400

def test_update_note(authenticated_client):
    authenticated_client.post(
        "/api/library",
        json={"game_id": 1},
    )

    response = authenticated_client.patch(
        "/api/library/1/note",
        json={"note": "Jogo incrível!"},
    )

    assert response.status_code == 200
    assert response.json["note"] == "Jogo incrível!"

def test_filter_by_status(authenticated_client):
    authenticated_client.post(
        "/api/library",
        json={"game_id": 1},
    )

    response = authenticated_client.get(
        "/api/library/status/BACKLOG"
    )

    assert response.status_code == 200
    assert len(response.json) == 1

def test_filter_invalid_status(authenticated_client):
    response = authenticated_client.get(
        "/api/library/status/INVALID"
    )

    assert response.status_code == 400

def test_library_statistics(authenticated_client):
    authenticated_client.post(
        "/api/library",
        json={"game_id": 1},
    )

    response = authenticated_client.get("/api/library/stats")

    assert response.status_code == 200
    assert response.json["total_games"] == 1

def test_remove_game(authenticated_client):
    authenticated_client.post(
        "/api/library",
        json={"game_id": 1},
    )

    response = authenticated_client.delete("/api/library/1")

    assert response.status_code == 200

    response = authenticated_client.get("/api/library")

    assert response.json == []