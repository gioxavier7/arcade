
import pytest

from datetime import date

from app.domain.entities.game import Game
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform
from app.domain.exceptions.domain_exceptions import ValidationError


def create_game():
    return Game(
        name="Red Dead Redemption 2",
        description="Um jogo de ação e aventura em mundo aberto.",
        developer="Rockstar Games",
        release_date=date(2018, 10, 26)
    )


def test_create_game():
    game = create_game()

    assert game.name == "Red Dead Redemption 2"
    assert game.developer == "Rockstar Games"
    assert game.genres == []
    assert game.platforms == []


def test_add_genre():
    game = create_game()

    game.add_genre(Genre.RPG)

    assert Genre.RPG in game.genres


def test_add_duplicate_genre():
    game = create_game()

    game.add_genre(Genre.RPG)

    with pytest.raises(ValidationError):
        game.add_genre(Genre.RPG)


def test_add_invalid_genre():
    game = create_game()

    with pytest.raises(ValidationError):
        game.add_genre("RPG")


def test_add_platform():
    game = create_game()

    game.add_platform(Platform.PC)

    assert Platform.PC in game.platforms


def test_remove_genre():
    game = create_game()

    game.add_genre(Genre.ACTION)
    game.remove_genre(Genre.ACTION)

    assert Genre.ACTION not in game.genres


def test_get_details():
    game = create_game()

    game.add_genre(Genre.ACTION)
    game.add_platform(Platform.PC)

    details = game.get_details()

    assert details["name"] == "Red Dead Redemption 2"
    assert "action" in details["genres"]
    assert "pc" in details["platforms"]
