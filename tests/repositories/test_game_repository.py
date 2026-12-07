from datetime import date

from app.domain.entities.game import Game
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform

def create_game(
    name="Hollow Knight",
    developer="Team Cherry",
    description="Um jogo de aventura.",
    release_date=date(2017, 2, 24)
):
    return Game(
        name=name,
        description=description,
        developer=developer,
        release_date=release_date
    )

def test_save_game(game_repository):
    game = create_game()

    game.add_genre(Genre.INDIE)
    game.add_genre(Genre.ADVENTURE)
    game.add_platform(Platform.PC)

    saved_game = game_repository.save(game)

    assert saved_game.id is not None

    retrieved_game = game_repository.find_by_id(saved_game.id)

    assert retrieved_game is not None
    assert retrieved_game.name == "Hollow Knight"
    assert Genre.INDIE in retrieved_game.genres
    assert Genre.ADVENTURE in retrieved_game.genres
    assert Platform.PC in retrieved_game.platforms


def test_find_by_id_returns_none_when_game_does_not_exist(
    game_repository
):
    game = game_repository.find_by_id(999)

    assert game is None

def test_list_all_games(game_repository):
    game_repository.save(create_game("Hollow Knight"))
    game_repository.save(
        create_game("Celeste", developer="Maddy Makes Games")
    )

    games = game_repository.list_all()

    assert len(games) == 2
    assert games[0].name == "Celeste"
    assert games[1].name == "Hollow Knight"

def test_search_by_name(game_repository):
    game_repository.save(create_game("Hollow Knight"))
    game_repository.save(
        create_game("The Witcher 3", developer="CD Projekt Red")
    )

    results = game_repository.search_by_name("witcher")

    assert len(results) == 1
    assert results[0].name == "The Witcher 3"

def test_filter_by_genre(game_repository):
    hollow_knight = create_game("Hollow Knight")
    hollow_knight.add_genre(Genre.INDIE)

    witcher = create_game(
        "The Witcher 3",
        developer="CD Projekt Red"
    )
    witcher.add_genre(Genre.RPG)

    game_repository.save(hollow_knight)
    game_repository.save(witcher)

    results = game_repository.filter_by_genre(Genre.RPG)

    assert len(results) == 1
    assert results[0].name == "The Witcher 3"

def test_filter_by_platform(game_repository):
    hollow_knight = create_game("Hollow Knight")
    hollow_knight.add_platform(Platform.PC)

    witcher = create_game(
        "The Witcher 3",
        developer="CD Projekt Red"
    )
    witcher.add_platform(Platform.PLAYSTATION_5)

    game_repository.save(hollow_knight)
    game_repository.save(witcher)

    results = game_repository.filter_by_platform(
        Platform.PLAYSTATION_5
    )

    assert len(results) == 1
    assert results[0].name == "The Witcher 3"

def test_update_game(game_repository):
    game = create_game()
    game_repository.save(game)

    game.name = "Hollow Knight: Updated"
    game.description = "Descrição atualizada."

    game_repository.save(game)

    retrieved_game = game_repository.find_by_id(game.id)

    assert retrieved_game.name == "Hollow Knight: Updated"
    assert retrieved_game.description == "Descrição atualizada."

    assert len(game_repository.list_all()) == 1

def test_update_game_relationships(game_repository):
    game = create_game()
    game.add_genre(Genre.RPG)
    game.add_platform(Platform.PC)
    game_repository.save(game)

    game.add_genre(Genre.ACTION)
    game.add_platform(Platform.PLAYSTATION_5)
    game_repository.save(game)

    updated_game = game_repository.find_by_id(game.id)

    assert set(updated_game.genres) == {Genre.RPG, Genre.ACTION}
    assert set(updated_game.platforms) == {
        Platform.PC,
        Platform.PLAYSTATION_5
    }

def test_delete_game(game_repository):
    game = create_game()
    game.add_genre(Genre.INDIE)
    game.add_platform(Platform.PC)

    game_repository.save(game)

    game_repository.delete(game)

    assert game_repository.find_by_id(game.id) is None
    assert game_repository.list_all() == []
