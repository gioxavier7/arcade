
import pytest

from app.domain.entities.review import Review
from app.domain.exceptions.domain_exceptions import ValidationError


def create_review():
    return Review(
        user_id=1,
        game_id=10,
        score=9,
        text="Excelente jogo!"
    )


def test_create_review():
    review = create_review()

    assert review.user_id == 1
    assert review.game_id == 10
    assert review.score == 9
    assert review.text == "Excelente jogo!"
    assert review.created_at == review.updated_at


def test_create_review_without_text():
    review = Review(
        user_id=1,
        game_id=10,
        score=8
    )

    assert review.text is None


def test_change_score():
    review = create_review()

    review.change_score(10)

    assert review.score == 10


def test_invalid_score():
    review = create_review()

    with pytest.raises(ValidationError):
        review.change_score(11)


def test_decimal_score():
    with pytest.raises(ValidationError):
        Review(user_id=1, game_id=10, score=9.5)


def test_change_score_updates_timestamp():
    review = create_review()
    original_timestamp = review.updated_at

    review.change_score(8)

    assert review.updated_at >= original_timestamp


def test_edit_text():
    review = create_review()

    review.edit_text("  História incrível!  ")

    assert review.text == "História incrível!"


def test_clear_text():
    review = create_review()

    review.edit_text(None)

    assert review.text is None


def test_invalid_user_id():
    with pytest.raises(ValidationError):
        Review(user_id=0, game_id=10, score=8)


def test_invalid_game_id():
    with pytest.raises(ValidationError):
        Review(user_id=1, game_id=-1, score=8)
