from datetime import date

import pytest
from app.services.library_service import LibraryService
from app.repositories.library_repository import LibraryRepository
from app.repositories.game_repository import GameRepository
from app.repositories.user_repository import UserRepository
from app.domain.entities.library import Library
from app.domain.entities.regular_user import RegularUser
from app.domain.entities.admin_user import AdminUser
from app.domain.enums.game_status import GameStatus
from app.domain.enums.genre import Genre
from app.domain.entities.game import Game
from app.domain.exceptions.domain_exceptions import (ValidationError, NotFoundError, PermissionError,)


@pytest.fixture
def library_service(app_context):
    return LibraryService(
        LibraryRepository(),
        GameRepository(),
    )

@pytest.fixture
def regular_user(app_context):
    return UserRepository().save(
        RegularUser("Gi", "gi@email.com", "hash")
    )

@pytest.fixture
def admin_user(app_context):
    return UserRepository().save(
        AdminUser("Admin", "admin@email.com", "hash")
    )

@pytest.fixture
def sample_game(app_context):
    game = Game(
        name="The Witcher 3",
        description="RPG de mundo aberto",
        developer="CD Projekt Red",
        release_date=date(2015, 5, 19),
    )
    game.add_genre(Genre.RPG)
    return GameRepository().save(game)

def test_add_game(library_service, regular_user, sample_game):
    item = library_service.add_game(regular_user, sample_game.id)

    assert item.game_id == sample_game.id
    assert item.status == GameStatus.BACKLOG

def test_add_duplicate_game(library_service, regular_user, sample_game):
    library_service.add_game(regular_user, sample_game.id)

    with pytest.raises(ValidationError):
        library_service.add_game(regular_user, sample_game.id)

def test_add_nonexistent_game(library_service, regular_user):
    with pytest.raises(NotFoundError):
        library_service.add_game(regular_user, 999)

def test_remove_game(library_service, regular_user, sample_game):
    library_service.add_game(regular_user, sample_game.id)

    library_service.remove_game(regular_user, sample_game.id)

    assert library_service.list_games(regular_user) == []

def test_remove_game_not_in_library(library_service, regular_user):
    with pytest.raises(NotFoundError):
        library_service.remove_game(regular_user, 999)

def test_change_status(library_service, regular_user, sample_game):
    library_service.add_game(regular_user, sample_game.id)

    item = library_service.change_status(
        regular_user,
        sample_game.id,
        GameStatus.PLAYING,
    )

    assert item.status == GameStatus.PLAYING

def test_change_invalid_status(library_service, regular_user, sample_game):
    library_service.add_game(regular_user, sample_game.id)

    with pytest.raises(ValidationError):
        library_service.change_status(
            regular_user,
            sample_game.id,
            "playing",
        )

def test_register_hours(library_service, regular_user, sample_game):
    library_service.add_game(regular_user, sample_game.id)

    item = library_service.register_hours(
        regular_user,
        sample_game.id,
        15.5,
    )

    assert item.hours_played == 15.5

def test_register_hours_invalid(library_service, regular_user, sample_game):
    library_service.add_game(regular_user, sample_game.id)

    with pytest.raises(ValidationError):
        library_service.register_hours(
            regular_user,
            sample_game.id,
            -5,
        )

def test_update_note(library_service, regular_user, sample_game):
    library_service.add_game(regular_user, sample_game.id)

    item = library_service.update_note(
        regular_user,
        sample_game.id,
        "Jogo muito bom!",
    )

    assert item.note == "Jogo muito bom!"

def test_list_games(library_service, regular_user, sample_game):
    library_service.add_game(regular_user, sample_game.id)

    games = library_service.list_games(regular_user)

    assert len(games) == 1
    assert games[0].game_id == sample_game.id

def test_filter_by_status(library_service, regular_user, sample_game):
    library_service.add_game(regular_user, sample_game.id)

    library_service.change_status(
        regular_user,
        sample_game.id,
        GameStatus.COMPLETED,
    )

    games = library_service.filter_by_status(
        regular_user,
        GameStatus.COMPLETED,
    )

    assert len(games) == 1

def test_get_statistics(library_service, regular_user, sample_game):
    library_service.add_game(regular_user, sample_game.id)
    library_service.register_hours(regular_user, sample_game.id, 10)

    stats = library_service.get_statistics(regular_user)

    assert stats["total_games"] == 1
    assert stats["total_hours"] == 10
    assert stats["games_by_status"]["backlog"] == 1

def test_library_permission_denied(library_service, app_context):
    user = RegularUser("Inativo", "inactive@email.com", "hash")
    user.deactivate()

    with pytest.raises(PermissionError):
        library_service.list_games(user)

def test_library_not_found(library_service, regular_user):
    with pytest.raises(NotFoundError):
        library_service.remove_game(regular_user, 999)