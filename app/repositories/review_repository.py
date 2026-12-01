from sqlalchemy.exc import IntegrityError
from app.repositories.repository import Repository
from app.persistence.database import db
from app.persistence.models import ReviewModel
from app.domain.entities.review import Review
from app.domain.exceptions.domain_exceptions import DuplicateError

class ReviewRepository(Repository):
    #gerencia a persistência das avaliações

    def save(self, entity: Review) -> Review:
        if not isinstance(entity, Review):
            raise TypeError("A entidade precisa ser uma Review.")

        review_model = None

        if entity.id is not None:
            review_model = db.session.get(ReviewModel, entity.id)

        if review_model is None:
            review_model = db.session.scalar(
                db.select(ReviewModel).where(
                    ReviewModel.user_id == entity.user_id,
                    ReviewModel.game_id == entity.game_id
                )
            )

        if review_model is None:
            review_model = ReviewModel()
            db.session.add(review_model)

        review_model.user_id = entity.user_id
        review_model.game_id = entity.game_id
        review_model.score = entity.score
        review_model.text = entity.text
        review_model.created_at = entity.created_at
        review_model.updated_at = entity.updated_at

        try:
            db.session.commit()

            entity.id = review_model.id

            return entity

        except IntegrityError as error:
            db.session.rollback()
            raise DuplicateError(
                "Já existe uma avaliação para esse jogo e usuário."
            ) from error

        except Exception:
            db.session.rollback()
            raise

    def find_by_id(self, entity_id: int) -> Review | None:
        review_model = db.session.get(ReviewModel, entity_id)

        if review_model is None:
            return None

        return self._to_domain(review_model)

    def find_by_user_and_game(
        self,
        user_id: int,
        game_id: int
    ) -> Review | None:

        review_model = db.session.scalar(
            db.select(ReviewModel).where(
                ReviewModel.user_id == user_id,
                ReviewModel.game_id == game_id
            )
        )

        if review_model is None:
            return None

        return self._to_domain(review_model)

    def list_by_game(self, game_id: int) -> list[Review]:
        review_models = db.session.scalars(
            db.select(ReviewModel)
            .where(ReviewModel.game_id == game_id)
            .order_by(ReviewModel.created_at.desc())
        ).all()

        return [
            self._to_domain(model)
            for model in review_models
        ]

    def list_by_user(self, user_id: int) -> list[Review]:
        review_models = db.session.scalars(
            db.select(ReviewModel)
            .where(ReviewModel.user_id == user_id)
            .order_by(ReviewModel.created_at.desc())
        ).all()

        return [
            self._to_domain(model)
            for model in review_models
        ]

    def list_all(self) -> list[Review]:
        review_models = db.session.scalars(
            db.select(ReviewModel)
            .order_by(ReviewModel.created_at.desc())
        ).all()

        return [
            self._to_domain(model)
            for model in review_models
        ]

    def get_average_score(self, game_id: int) -> float:
        average = db.session.scalar(
            db.select(db.func.avg(ReviewModel.score)).where(
                ReviewModel.game_id == game_id
            )
        )

        return round(float(average), 2) if average is not None else 0.0

    def delete(self, entity: Review) -> None:
        review_model = db.session.get(ReviewModel, entity.id)

        if review_model is None:
            return

        try:
            db.session.delete(review_model)
            db.session.commit()

        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def _to_domain(review_model: ReviewModel) -> Review:
        review = Review(
            user_id=review_model.user_id,
            game_id=review_model.game_id,
            score=review_model.score,
            text=review_model.text
        )

        review.id = review_model.id
        review.created_at = review_model.created_at
        review.updated_at = review_model.updated_at

        return review
