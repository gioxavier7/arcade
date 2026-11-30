
import pytest

from app.domain.entities.library_item import LibraryItem
from app.domain.enums.game_status import GameStatus
from app.domain.exceptions.domain_exceptions import ValidationError


def create_item():
    return LibraryItem(game_id=1)


def test_create_library_item():
    item = create_item()

    assert item.game_id == 1
    assert item.status == GameStatus.BACKLOG
    assert item.hours_played == 0.0
    assert item.note is None


def test_change_status():
    item = create_item()

    item.change_status(GameStatus.PLAYING)

    assert item.status == GameStatus.PLAYING


def test_register_hours():
    item = create_item()

    item.register_hours(2)
    item.register_hours(3)

    assert item.hours_played == 5.0


def test_register_invalid_hours():
    item = create_item()

    with pytest.raises(ValidationError):
        item.register_hours(-2)


def test_register_zero_hours():
    item = create_item()

    with pytest.raises(ValidationError):
        item.register_hours(0)


def test_update_note():
    item = create_item()

    item.update_note("  Excelente jogo!  ")

    assert item.note == "Excelente jogo!"


def test_clear_note():
    item = create_item()

    item.update_note("Excelente jogo!")
    item.update_note(None)

    assert item.note is None


def test_invalid_status():
    item = create_item()

    with pytest.raises(ValidationError):
        item.change_status("completed")


def test_invalid_game_id():
    with pytest.raises(ValidationError):
        LibraryItem(game_id=0)
