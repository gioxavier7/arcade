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
        "SECRET_KEY": "test-secret"
    })

    with app.app_context():
        db.drop_all()
        db.create_all()

        game = Game(
            name="The Witcher 3",
            description="RPG de mundo aberto",
            developer="CD Projekt Red",
            release_date=date(2015, 5, 19)
        )
        game.add_genre(Genre.RPG)
        game.add_platform(Platform.PC)

        GameRepository().save(game)

        yield app.test_client()

        db.session.remove()
        db.drop_all()

@pytest.fixture
def authenticated_client(client):
    client.post("/api/auth/register", json={
        "name": "Gi",
        "email": "gi@example.com",
        "password": "password123"
    })

    client.post("/api/auth/login", json={
        "email": "gi@example.com",
        "password": "password123"
    })

    return client

def test_list_game_reviews(client):
    response = client.get("/api/reviews/game/1")

    assert response.status_code == 200
    assert response.json == []


def test_list_reviews_for_nonexistent_game(client):
    response = client.get("/api/reviews/game/999")

    assert response.status_code == 404


def test_get_game_average(client):
    response = client.get("/api/reviews/game/1/average")

    assert response.status_code == 200
    assert response.json["average"] == 0.0


def test_create_review_unauthenticated(client):
    response = client.post("/api/reviews/game/1", json={
        "score": 9,
        "text": "Excelente jogo!"
    })

    assert response.status_code == 401


def test_create_review(authenticated_client):
    response = authenticated_client.post(
        "/api/reviews/game/1",
        json={
            "score": 9,
            "text": "Excelente jogo!"
        }
    )

    assert response.status_code == 201
    assert response.json["score"] == 9


def test_create_review_invalid_score(authenticated_client):
    response = authenticated_client.post(
        "/api/reviews/game/1",
        json={
            "score": 15,
            "text": "Nota inválida"
        }
    )

    assert response.status_code == 400


def test_create_duplicate_review(authenticated_client):
    data = {"score": 9, "text": "Muito bom!"}

    authenticated_client.post("/api/reviews/game/1", json=data)
    response = authenticated_client.post("/api/reviews/game/1", json=data)

    assert response.status_code == 409


def test_get_review(authenticated_client):
    created = authenticated_client.post(
        "/api/reviews/game/1",
        json={"score": 8, "text": "Muito bom!"}
    )

    review_id = created.json["id"]

    response = authenticated_client.get(f"/api/reviews/{review_id}")

    assert response.status_code == 200
    assert response.json["score"] == 8


def test_get_nonexistent_review(client):
    response = client.get("/api/reviews/999")

    assert response.status_code == 404


def test_update_review(authenticated_client):
    created = authenticated_client.post(
        "/api/reviews/game/1",
        json={"score": 8, "text": "Bom jogo"}
    )

    review_id = created.json["id"]

    response = authenticated_client.put(
        f"/api/reviews/{review_id}",
        json={"score": 10, "text": "Obra-prima!"}
    )

    assert response.status_code == 200
    assert response.json["score"] == 10


def test_delete_review(authenticated_client):
    created = authenticated_client.post(
        "/api/reviews/game/1",
        json={"score": 8, "text": "Bom jogo"}
    )

    review_id = created.json["id"]

    response = authenticated_client.delete(
        f"/api/reviews/{review_id}"
    )

    assert response.status_code == 200

    deleted = authenticated_client.get(f"/api/reviews/{review_id}")
    assert deleted.status_code == 404


def test_list_my_reviews(authenticated_client):
    authenticated_client.post(
        "/api/reviews/game/1",
        json={"score": 9, "text": "Excelente!"}
    )

    response = authenticated_client.get("/api/reviews/my")

    assert response.status_code == 200
    assert len(response.json) == 1