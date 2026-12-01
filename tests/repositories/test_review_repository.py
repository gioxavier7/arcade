from datetime import date

from app.domain.entities.review import Review
from app.domain.entities.regular_user import RegularUser
from app.domain.entities.game import Game

from app.repositories.user_repository import UserRepository
from app.repositories.game_repository import GameRepository


def test_save_and_find_review(
    app_context,
    review_repository
):
    user = RegularUser(
        "Gi",
        "gi@example.com",
        "hashed_password"
    )
    UserRepository().save(user)

    game = Game(
        "The Witcher 3",
        "RPG de mundo aberto",
        "CD Projekt Red",
        date(2015, 5, 19)
    )
    GameRepository().save(game)

    review = Review(
        user_id=user.id,
        game_id=game.id,
        score=10,
        text="Um jogo incrível!"
    )

    review_repository.save(review)

    recovered_review = review_repository.find_by_id(
        review.id
    )

    assert recovered_review is not None
    assert recovered_review.id == review.id
    assert recovered_review.user_id == user.id
    assert recovered_review.game_id == game.id
    assert recovered_review.score == 10
    assert recovered_review.text == "Um jogo incrível!"