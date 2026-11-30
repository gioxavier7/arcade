
import pytest

from app.domain.entities.library import Library
from app.domain.entities.library_item import LibraryItem
from app.domain.enums.game_status import GameStatus
from app.domain.exceptions.domain_exceptions import (ValidationError, DuplicateError,NotFoundError)


def create_library():
    return Library(user_id=1)


def create_item(game_id, status=GameStatus.BACKLOG, hours=0):
    return LibraryItem(
        game_id=game_id,
        status=status,
        hours_played=hours
    )


def test_create_library():
    library = create_library()

    assert library.user_id == 1
    assert library.items == []


def test_add_game():
    library = create_library()
    item = create_item(1)

    library.add_game(item)

    assert len(library.items) == 1
    assert library.find_game(1) == item


def test_add_duplicate_game():
    library = create_library()

    library.add_game(create_item(1))

    with pytest.raises(DuplicateError):
        library.add_game(create_item(1))


def test_add_invalid_item():
    library = create_library()

    with pytest.raises(ValidationError):
        library.add_game("invalid")


def test_remove_game():
    library = create_library()
    library.add_game(create_item(1))

    library.remove_game(1)

    assert library.items == []


def test_find_nonexistent_game():
    library = create_library()

    with pytest.raises(NotFoundError):
        library.find_game(999)


def test_list_games_returns_copy():
    library = create_library()
    library.add_game(create_item(1))

    games = library.list_games()
    games.clear()

    assert len(library.items) == 1


def test_filter_by_status():
    library = create_library()

    library.add_game(create_item(1, GameStatus.PLAYING))
    library.add_game(create_item(2, GameStatus.COMPLETED))
    library.add_game(create_item(3, GameStatus.PLAYING))

    result = library.filter_by_status(GameStatus.PLAYING)

    assert len(result) == 2


def test_calculate_total_hours():
    library = create_library()

    library.add_game(create_item(1, hours=10))
    library.add_game(create_item(2, hours=15))
    library.add_game(create_item(3, hours=5))

    assert library.calculate_total_hours() == 30


def test_count_by_status():
    library = create_library()

    library.add_game(create_item(1, GameStatus.PLAYING))
    library.add_game(create_item(2, GameStatus.PLAYING))
    library.add_game(create_item(3, GameStatus.COMPLETED))

    result = library.count_by_status()

    assert result[GameStatus.PLAYING] == 2
    assert result[GameStatus.COMPLETED] == 1
    assert result[GameStatus.BACKLOG] == 0


def test_invalid_user_id():
    with pytest.raises(ValidationError):
        Library(user_id=0)
