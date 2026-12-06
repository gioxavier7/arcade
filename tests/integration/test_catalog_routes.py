from datetime import date

import pytest
from app import create_app
from app.persistence.database import db
from app.domain.entities.game import Game
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform
from app.repositories.game_repository import GameRepository

@pytest.fixture
def client():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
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

def test_list_games(client):
    response = client.get("/api/games")

    assert response.status_code == 200
    assert len(response.json) == 1

def test_get_game(client):
    response = client.get("/api/games/1")

    assert response.status_code == 200
    assert response.json["name"] == "The Witcher 3"

def test_get_nonexistent_game(client):
    response = client.get("/api/games/999")

    assert response.status_code == 404

def test_search_games(client):
    response = client.get("/api/games/search?q=Witcher")

    assert response.status_code == 200
    assert len(response.json) == 1

def test_filter_by_genre(client):
    response = client.get("/api/games/genre/RPG")

    assert response.status_code == 200
    assert len(response.json) == 1

def test_filter_by_invalid_genre(client):
    response = client.get("/api/games/genre/INVALID")

    assert response.status_code == 400

def test_filter_by_platform(client):
    response = client.get("/api/games/platform/PC")

    assert response.status_code == 200
    assert len(response.json) == 1

def test_filter_by_invalid_platform(client):
    response = client.get("/api/games/platform/INVALID")

    assert response.status_code == 400