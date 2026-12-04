from app.repositories.review_repository import ReviewRepository
from app.repositories.game_repository import GameRepository
from app.domain.entities.user import User
from app.domain.entities.review import Review
from app.domain.exceptions.domain_exceptions import (ValidationError, DuplicateError, NotFoundError, PermissionError,)

class ReviewService:
    #gerencia as regras de negócio das avaliações de jogos dos usuários

    def __init__(
        self,
        review_repository: ReviewRepository,
        game_repository: GameRepository,
    ) -> None:
        self.review_repository = review_repository
        self.game_repository = game_repository

    def create_review(
        self,
        user: User,
        game_id: int,
        score: int,
        text: str = None,
    ) -> Review:
        self._check_permission(user)

        game = self.game_repository.find_by_id(game_id)

        if game is None:
            raise NotFoundError("Jogo não encontrado.")

        existing_review = self.review_repository.find_by_user_and_game(
            user.id,
            game_id,
        )

        if existing_review is not None:
            raise DuplicateError("Você já avaliou este jogo.")

        review = Review(
            user_id=user.id,
            game_id=game_id,
            score=score,
            text=text,
        )

        return self.review_repository.save(review)

    def update_review(
        self,
        user: User,
        review_id: int,
        score: int,
        text: str = None,
    ) -> Review:
        self._check_permission(user)

        review = self._get_review(review_id)

        if review.user_id != user.id:
            raise PermissionError("Você não pode editar esta avaliação.")

        review.change_score(score)
        review.edit_text(text)

        return self.review_repository.save(review)

    def remove_review(self, user: User, review_id: int) -> None:
        self._check_permission(user)

        review = self._get_review(review_id)

        if review.user_id != user.id:
            raise PermissionError("Você não pode excluir esta avaliação.")

        self.review_repository.delete(review)

    def get_review(self, review_id: int) -> Review:
        return self._get_review(review_id)

    def get_user_review(self, user: User, game_id: int) -> Review:
        self._check_permission(user)

        review = self.review_repository.find_by_user_and_game(
            user.id,
            game_id,
        )

        if review is None:
            raise NotFoundError("Avaliação não encontrada.")

        return review

    def list_game_reviews(self, game_id: int) -> list[Review]:
        if self.game_repository.find_by_id(game_id) is None:
            raise NotFoundError("Jogo não encontrado.")

        return self.review_repository.list_by_game(game_id)

    def list_user_reviews(self, user: User) -> list[Review]:
        self._check_permission(user)
        return self.review_repository.list_by_user(user.id)

    def get_game_average_score(self, game_id: int) -> float:
        if self.game_repository.find_by_id(game_id) is None:
            raise NotFoundError("Jogo não encontrado.")

        return self.review_repository.get_average_score(game_id)

    def _get_review(self, review_id: int) -> Review:
        review = self.review_repository.find_by_id(review_id)

        if review is None:
            raise NotFoundError("Avaliação não encontrada.")

        return review

    @staticmethod
    def _check_permission(user: User) -> None:
        if not isinstance(user, User):
            raise PermissionError("Usuário inválido.")

        if not user.access_resource("reviews"):
            raise PermissionError("Você não possui permissão para avaliar.")
