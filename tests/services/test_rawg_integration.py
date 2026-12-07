from unittest.mock import Mock
import pytest
from app.services.catalog_service import CatalogService
from app.domain.entities.admin_user import AdminUser
from app.domain.entities.regular_user import RegularUser
from app.domain.entities.game import Game
from app.domain.exceptions.domain_exceptions import (DuplicateError, PermissionError,)

@pytest.fixture
def admin_user():
    return AdminUser(
        name="Administrador",
        email="admin@arcadia.com",
        password_hash="hashed_password"
    )

@pytest.fixture
def regular_user():
    return RegularUser(
        name="Usuário",
        email="user@arcadia.com",
        password_hash="hashed_password"
    )

@pytest.fixture
def rawg_details():
    return {
        "name": "The Witcher 3: Wild Hunt",
        "description_raw": "Open world RPG.",
        "released": "2015-05-18",
        "background_image": "https://example.com/witcher.jpg",
        "developers": [{"name": "CD PROJEKT RED"}],
        "genres": [{"name": "Action"}, {"name": "RPG"}],
        "platforms": [
            {"platform": {"name": "PC"}},
            {"platform": {"name": "PlayStation 5"}}
        ]
    }

@pytest.fixture
def service():
    repository = Mock()
    rawg_client = Mock()

    return CatalogService(repository, rawg_client)

def test_search_external_games_requires_admin(
    service,
    regular_user
):
    with pytest.raises(PermissionError):
        service.search_external_games(
            regular_user,
            "The Witcher 3"
        )

def test_import_external_game_requires_admin(
    service,
    regular_user
):
    with pytest.raises(PermissionError):
        service.import_external_game(
            regular_user,
            123
        )

def test_import_external_game_success(
    service,
    admin_user,
    rawg_details
):
    service.rawg_client.get_game_details.return_value = rawg_details
    service.game_repository.search_by_name.return_value = []
    service.game_repository.save.side_effect = lambda game: game

    game = service.import_external_game(
        admin_user,
        123
    )

    assert isinstance(game, Game)
    assert game.name == "The Witcher 3: Wild Hunt"

    service.rawg_client.get_game_details.assert_called_once_with(123)
    service.game_repository.save.assert_called_once()

def test_import_external_game_rejects_duplicate(
    service,
    admin_user,
    rawg_details
):
    existing_game = Game(
        name="The Witcher 3: Wild Hunt",
        description="Existing game",
        developer="CD PROJEKT RED",
        release_date=__import__("datetime").date(2015, 5, 18)
    )

    service.rawg_client.get_game_details.return_value = rawg_details
    service.game_repository.search_by_name.return_value = [
        existing_game
    ]

    with pytest.raises(DuplicateError):
        service.import_external_game(
            admin_user,
            123
        )

    service.game_repository.save.assert_not_called()

def test_search_external_games_returns_results(
    service,
    admin_user
):
    service.rawg_client.search_games.return_value = {
        "results": [
            {
                "id": 123,
                "name": "The Witcher 3",
                "released": "2015-05-18",
                "background_image": "https://example.com/witcher.jpg",
                "rating": 4.5,
                "genres": [{"name": "RPG"}],
                "platforms": [
                    {"platform": {"name": "PC"}}
                ]
            }
        ]
    }

    results = service.search_external_games(
        admin_user,
        "The Witcher 3"
    )

    assert len(results) == 1
    assert results[0]["rawg_id"] == 123
    assert results[0]["name"] == "The Witcher 3"


def test_search_external_games_rejects_empty_name(
    service,
    admin_user
):
    from app.domain.exceptions.domain_exceptions import ValidationError

    with pytest.raises(ValidationError):
        service.search_external_games(
            admin_user,
            " "
        )