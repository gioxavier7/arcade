from datetime import date

import pytest
from app.services.review_service import ReviewService
from app.repositories.review_repository import ReviewRepository
from app.repositories.game_repository import GameRepository
from app.repositories.user_repository import UserRepository
from app.domain.entities.review import Review
from app.domain.entities.regular_user import RegularUser
from app.domain.entities.admin_user import AdminUser
from app.domain.entities.game import Game
from app.domain.enums.genre import Genre
from app.domain.exceptions.domain_exceptions import (ValidationError, DuplicateError, NotFoundError, PermissionError,)

@pytest.fixture
def review_service(app_context):
    return ReviewService(ReviewRepository(), GameRepository())

@pytest.fixture
def regular_user(app_context):
    return UserRepository().save(
        RegularUser("Gi", "gi@email.com", "hash")
    )

@pytest.fixture
def another_user(app_context):
    return UserRepository().save(
        RegularUser("Ana", "ana@email.com", "hash")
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

def test_create_review(review_service, regular_user, sample_game):
    review = review_service.create_review(
        regular_user, sample_game.id, 9, "Excelente jogo!"
    )

    assert review.score == 9
    assert review.text == "Excelente jogo!"
    assert review.user_id == regular_user.id

def test_create_duplicate_review(review_service, regular_user, sample_game):
    review_service.create_review(regular_user, sample_game.id, 9)

    with pytest.raises(DuplicateError):
        review_service.create_review(regular_user, sample_game.id, 8)

def test_create_review_nonexistent_game(review_service, regular_user):
    with pytest.raises(NotFoundError):
        review_service.create_review(regular_user, 999, 9)

def test_create_review_invalid_score(review_service, regular_user, sample_game):
    with pytest.raises(ValidationError):
        review_service.create_review(regular_user, sample_game.id, 11)

def test_update_review(review_service, regular_user, sample_game):
    review = review_service.create_review(
        regular_user, sample_game.id, 7, "Bom jogo."
    )

    updated = review_service.update_review(
        regular_user, review.id, 10, "Obra-prima!"
    )

    assert updated.score == 10
    assert updated.text == "Obra-prima!"

def test_update_review_of_another_user(
    review_service, regular_user, another_user, sample_game
):
    review = review_service.create_review(
        regular_user, sample_game.id, 8
    )

    with pytest.raises(PermissionError):
        review_service.update_review(
            another_user, review.id, 10
        )

def test_update_nonexistent_review(review_service, regular_user):
    with pytest.raises(NotFoundError):
        review_service.update_review(regular_user, 999, 10)

def test_remove_review(review_service, regular_user, sample_game):
    review = review_service.create_review(
        regular_user, sample_game.id, 8
    )

    review_service.remove_review(regular_user, review.id)

    with pytest.raises(NotFoundError):
        review_service.get_review(review.id)

def test_remove_review_of_another_user(
    review_service, regular_user, another_user, sample_game
):
    review = review_service.create_review(
        regular_user, sample_game.id, 8
    )

    with pytest.raises(PermissionError):
        review_service.remove_review(another_user, review.id)

def test_get_review(review_service, regular_user, sample_game):
    created = review_service.create_review(
        regular_user, sample_game.id, 9
    )

    found = review_service.get_review(created.id)

    assert found.id == created.id

def test_get_user_review(review_service, regular_user, sample_game):
    created = review_service.create_review(
        regular_user, sample_game.id, 9
    )

    found = review_service.get_user_review(
        regular_user, sample_game.id
    )

    assert found.id == created.id

def test_get_user_review_not_found(review_service, regular_user, sample_game):
    with pytest.raises(NotFoundError):
        review_service.get_user_review(regular_user, sample_game.id)

def test_list_game_reviews(
    review_service, regular_user, another_user, sample_game
):
    review_service.create_review(regular_user, sample_game.id, 8)
    review_service.create_review(another_user, sample_game.id, 10)

    reviews = review_service.list_game_reviews(sample_game.id)

    assert len(reviews) == 2

def test_list_user_reviews(review_service, regular_user, sample_game):
    review_service.create_review(regular_user, sample_game.id, 9)

    reviews = review_service.list_user_reviews(regular_user)

    assert len(reviews) == 1

def test_get_game_average_score(
    review_service, regular_user, another_user, sample_game
):
    review_service.create_review(regular_user, sample_game.id, 8)
    review_service.create_review(another_user, sample_game.id, 10)

    average = review_service.get_game_average_score(sample_game.id)

    assert average == 9.0

def test_get_average_score_nonexistent_game(review_service):
    with pytest.raises(NotFoundError):
        review_service.get_game_average_score(999)

def test_review_permission_denied(review_service, app_context, sample_game):
    user = RegularUser("Inativo", "inactive@email.com", "hash")
    user.deactivate()

    with pytest.raises(PermissionError):
        review_service.create_review(user, sample_game.id, 9)