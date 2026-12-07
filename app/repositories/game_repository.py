from app.repositories.repository import Repository
from app.persistence.database import db
from app.persistence.models import (GameModel, GameGenreModel, GamePlatformModel, LibraryItemModel, ReviewModel,)
from app.domain.entities.game import Game
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform
from app.domain.exceptions.domain_exceptions import (NotFoundError, ValidationError,)

class GameRepository(Repository):
    #responsavel pela persistência e consulta de jogos

    def save(self, entity: Game) -> Game:
        game_model = None

        if entity.id is not None:
            game_model = db.session.get(GameModel, entity.id)

        if game_model is None:
            game_model = GameModel()
            db.session.add(game_model)

        game_model.name = entity.name
        game_model.description = entity.description
        game_model.developer = entity.developer
        game_model.release_date = entity.release_date
        game_model.cover_url = entity.cover_url

        existing_genres = {
            item.genre: item
            for item in game_model.genres
        }
        game_model.genres = [
            existing_genres.get(genre.value)
            or GameGenreModel(genre=genre.value)
            for genre in entity.genres
        ]

        existing_platforms = {
            item.platform: item
            for item in game_model.platforms
        }
        game_model.platforms = [
            existing_platforms.get(platform.value)
            or GamePlatformModel(platform=platform.value)
            for platform in entity.platforms
        ]

        try:
            db.session.commit()
            entity.id = game_model.id
            return entity

        except Exception:
            db.session.rollback()
            raise

    def find_by_id(self, entity_id: int) -> Game | None:
        game_model = db.session.get(GameModel, entity_id)

        if game_model is None:
            return None

        return self._to_domain(game_model)

    def list_all(self) -> list[Game]:
        game_models = db.session.scalars(
            db.select(GameModel).order_by(GameModel.name)
        ).all()

        return [
            self._to_domain(game_model)
            for game_model in game_models
        ]

    def search_by_name(self, name: str) -> list[Game]:
        game_models = db.session.scalars(
            db.select(GameModel)
            .where(GameModel.name.ilike(f"%{name.strip()}%"))
            .order_by(GameModel.name)
        ).all()

        return [
            self._to_domain(game_model)
            for game_model in game_models
        ]

    def filter_by_genre(self, genre: Genre) -> list[Game]:
        game_models = db.session.scalars(
            db.select(GameModel)
            .join(GameModel.genres)
            .where(GameGenreModel.genre == genre.value)
            .order_by(GameModel.name)
        ).unique().all()

        return [
            self._to_domain(game_model)
            for game_model in game_models
        ]

    def filter_by_platform(self, platform: Platform) -> list[Game]:
        game_models = db.session.scalars(
            db.select(GameModel)
            .join(GameModel.platforms)
            .where(GamePlatformModel.platform == platform.value)
            .order_by(GameModel.name)
        ).unique().all()

        return [
            self._to_domain(game_model)
            for game_model in game_models
        ]

    def delete(self, entity: Game) -> None:
        game_model = db.session.get(GameModel, entity.id)

        if game_model is None:
            raise NotFoundError("Jogo não encontrado.")

        try:
            has_library_items = db.session.scalar(
                db.select(LibraryItemModel.id)
                .where(LibraryItemModel.game_id == entity.id)
                .limit(1)
            )

            has_reviews = db.session.scalar(
                db.select(ReviewModel.id)
                .where(ReviewModel.game_id == entity.id)
                .limit(1)
            )

            if has_library_items or has_reviews:
                raise ValidationError(
                    "Não é possível excluir um jogo que possui "
                    "registros nas bibliotecas ou avaliações."
                )

            db.session.delete(game_model)
            db.session.commit()

        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def _to_domain(game_model: GameModel) -> Game:
        # converte um modelo ORM em entidade de domínio

        game = Game(
            name=game_model.name,
            description=game_model.description or "",
            developer=game_model.developer,
            release_date=game_model.release_date,
            cover_url=game_model.cover_url,
        )

        game.id = game_model.id

        for genre_item in game_model.genres:
            game.add_genre(Genre(genre_item.genre))

        for platform_item in game_model.platforms:
            game.add_platform(Platform(platform_item.platform))

        return game
