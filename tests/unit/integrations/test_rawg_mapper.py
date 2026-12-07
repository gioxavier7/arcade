from datetime import date
import pytest
from app.integrations.rawg.rawg_mapper import RawgMapper
from app.domain.entities.game import Game
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform

@pytest.fixture
def rawg_game_data():
    return {
        "name": "The Witcher 3: Wild Hunt",
        "description_raw": "An open-world RPG.",
        "released": "2015-05-18",
        "background_image": "https://example.com/witcher.jpg",
        "developers": [
            {"name": "CD PROJEKT RED"}
        ],
        "genres": [
            {"name": "Action"},
            {"name": "RPG"},
            {"name": "Indie"}
        ],
        "platforms": [
            {"platform": {"name": "PC"}},
            {"platform": {"name": "PlayStation 5"}},
            {"platform": {"name": "Xbox Series X"}}
        ]
    }

def test_to_game_returns_game_entity(rawg_game_data):
    game = RawgMapper.to_game(rawg_game_data)

    assert isinstance(game, Game)

def test_to_game_maps_basic_information(rawg_game_data):
    game = RawgMapper.to_game(rawg_game_data)

    assert game.name == "The Witcher 3: Wild Hunt"
    assert game.developer == "CD PROJEKT RED"
    assert game.description == "An open-world RPG."
    assert game.release_date == date(2015, 5, 18)
    assert game.cover_url == "https://example.com/witcher.jpg"

def test_to_game_maps_genres(rawg_game_data):
    game = RawgMapper.to_game(rawg_game_data)

    assert game.genres == [
        Genre.ACTION,
        Genre.RPG,
        Genre.INDIE
    ]

def test_to_game_maps_platforms(rawg_game_data):
    game = RawgMapper.to_game(rawg_game_data)

    assert game.platforms == [
        Platform.PC,
        Platform.PLAYSTATION_5,
        Platform.XBOX_SERIES
    ]

def test_to_game_rejects_missing_developer(rawg_game_data):
    rawg_game_data["developers"] = []

    with pytest.raises(ValueError):
        RawgMapper.to_game(rawg_game_data)

def test_to_game_rejects_missing_release_date(rawg_game_data):
    rawg_game_data["released"] = None

    with pytest.raises(ValueError):
        RawgMapper.to_game(rawg_game_data)

def test_to_game_rejects_invalid_release_date(rawg_game_data):
    rawg_game_data["released"] = "data-invalida"

    with pytest.raises(ValueError):
        RawgMapper.to_game(rawg_game_data)

def test_to_game_ignores_unknown_genres_and_platforms(rawg_game_data):
    rawg_game_data["genres"].append({"name": "Puzzle"})
    rawg_game_data["platforms"].append(
        {"platform": {"name": "Android"}}
    )

    game = RawgMapper.to_game(rawg_game_data)

    assert len(game.genres) == 3
    assert len(game.platforms) == 3
