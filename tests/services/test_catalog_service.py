from datetime import date
import pytest
from app.services.catalog_service import CatalogService
from app.repositories.game_repository import GameRepository
from app.repositories.user_repository import UserRepository
from app.domain.entities.game import Game
from app.domain.entities.regular_user import RegularUser
from app.domain.entities.admin_user import AdminUser
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform
from app.domain.exceptions.domain_exceptions import (DuplicateError, NotFoundError, PermissionError,)


@pytest.fixture
def catalog_service(app_context):
    return CatalogService(GameRepository())


@pytest.fixture
def admin_user(app_context):
    user = AdminUser(
        name="Administrador",
        email="admin@arcadia.com",
        password_hash="hashed_password"
    )

    UserRepository().save(user)
    return user


@pytest.fixture
def regular_user(app_context):
    user = RegularUser(
        name="Usuário",
        email="user@arcadia.com",
        password_hash="hashed_password"
    )

    UserRepository().save(user)
    return user


@pytest.fixture
def sample_game():
    game = Game(
        name="The Witcher 3",
        description="RPG de mundo aberto",
        developer="CD Projekt Red",
        release_date=date(2015, 5, 19)
    )

    game.add_genre(Genre.RPG)
    game.add_platform(Platform.PC)

    return game


def test_list_games(catalog_service, sample_game):
    catalog_service.game_repository.save(sample_game)

    games = catalog_service.list_games()

    assert len(games) == 1
    assert games[0].name == "The Witcher 3"


def test_get_game(catalog_service, sample_game):
    catalog_service.game_repository.save(sample_game)

    game = catalog_service.get_game(sample_game.id)

    assert game.id == sample_game.id
    assert game.name == "The Witcher 3"


def test_get_nonexistent_game(catalog_service):
    with pytest.raises(NotFoundError):
        catalog_service.get_game(999)


def test_search_games(catalog_service, sample_game):
    catalog_service.game_repository.save(sample_game)

    games = catalog_service.search_games("witcher")

    assert len(games) == 1
    assert games[0].name == "The Witcher 3"


def test_search_games_with_empty_name(catalog_service, sample_game):
    catalog_service.game_repository.save(sample_game)

    games = catalog_service.search_games("   ")

    assert len(games) == 1


def test_filter_by_genre(catalog_service, sample_game):
    catalog_service.game_repository.save(sample_game)

    games = catalog_service.filter_by_genre(Genre.RPG)

    assert len(games) == 1
    assert games[0].name == "The Witcher 3"


def test_filter_by_platform(catalog_service, sample_game):
    catalog_service.game_repository.save(sample_game)

    games = catalog_service.filter_by_platform(Platform.PC)

    assert len(games) == 1
    assert games[0].name == "The Witcher 3"


def test_register_game_as_admin(
    catalog_service,
    admin_user,
    sample_game
):
    game = catalog_service.register_game(
        admin_user,
        sample_game
    )

    assert game.id is not None
    assert game.name == "The Witcher 3"


def test_register_game_as_regular_user(
    catalog_service,
    regular_user,
    sample_game
):
    with pytest.raises(PermissionError):
        catalog_service.register_game(
            regular_user,
            sample_game
        )


def test_register_duplicate_game(
    catalog_service,
    admin_user,
    sample_game
):
    catalog_service.register_game(admin_user, sample_game)

    duplicate_game = Game(
        name="The Witcher 3",
        description="Outra descrição",
        developer="CD Projekt Red",
        release_date=date(2015, 5, 19)
    )

    with pytest.raises(DuplicateError):
        catalog_service.register_game(
            admin_user,
            duplicate_game
        )



def test_update_game(
    catalog_service,
    admin_user,
    sample_game
):
    catalog_service.game_repository.save(sample_game)

    updated_game = Game(
        name="The Witcher 3 Enhanced",
        description="RPG atualizado",
        developer="CD Projekt Red",
        release_date=date(2015, 5, 19)
    )

    catalog_service.update_game(
        admin_user,
        sample_game.id,
        updated_game
    )

    result = catalog_service.get_game(sample_game.id)

    assert result.name == "The Witcher 3 Enhanced"
    assert result.description == "RPG atualizado"


def test_update_nonexistent_game(
    catalog_service,
    admin_user
):
    updated_game = Game(
        "Novo jogo",
        "Descrição",
        "Desenvolvedora",
        date(2025, 1, 1)
    )

    with pytest.raises(NotFoundError):
        catalog_service.update_game(
            admin_user,
            999,
            updated_game
        )


def test_update_game_as_regular_user(
    catalog_service,
    regular_user,
    sample_game
):
    catalog_service.game_repository.save(sample_game)

    updated_game = Game(
        "Outro nome",
        "Descrição",
        "Desenvolvedora",
        date(2025, 1, 1)
    )

    with pytest.raises(PermissionError):
        catalog_service.update_game(
            regular_user,
            sample_game.id,
            updated_game
        )


def test_remove_game(
    catalog_service,
    admin_user,
    sample_game
):
    catalog_service.game_repository.save(sample_game)

    catalog_service.remove_game(
        admin_user,
        sample_game.id
    )

    with pytest.raises(NotFoundError):
        catalog_service.get_game(sample_game.id)


def test_remove_game_as_regular_user(
    catalog_service,
    regular_user,
    sample_game
):
    catalog_service.game_repository.save(sample_game)

    with pytest.raises(PermissionError):
        catalog_service.remove_game(
            regular_user,
            sample_game.id
        )

def test_remove_nonexistent_game(
    catalog_service,
    admin_user
):
    with pytest.raises(NotFoundError):
        catalog_service.remove_game(admin_user, 999)
