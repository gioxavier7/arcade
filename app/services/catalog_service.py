from app.repositories.game_repository import GameRepository
from app.domain.entities.game import Game
from app.domain.entities.user import User
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform
from app.domain.exceptions.domain_exceptions import (ValidationError, DuplicateError, NotFoundError, PermissionError)


class CatalogService:
    #gerencia as regras de negócio relacionadas ao catálogo de jogos

    def __init__(self, game_repository: GameRepository) -> None:
        self.game_repository = game_repository

    def list_games(self) -> list[Game]:
        return self.game_repository.list_all()

    def get_game(self, game_id: int) -> Game:
        game = self.game_repository.find_by_id(game_id)

        if game is None:
            raise NotFoundError("Jogo não encontrado.")

        return game

    def search_games(self, name: str) -> list[Game]:
        if not isinstance(name, str):
            raise ValidationError("A pesquisa deve ser um texto.")

        if not name.strip():
            return self.list_games()

        return self.game_repository.search_by_name(name)

    def filter_by_genre(self, genre: Genre) -> list[Game]:
        if not isinstance(genre, Genre):
            raise ValidationError("Gênero inválido.")

        return self.game_repository.filter_by_genre(genre)

    def filter_by_platform(self, platform: Platform) -> list[Game]:
        if not isinstance(platform, Platform):
            raise ValidationError("Plataforma inválida.")

        return self.game_repository.filter_by_platform(platform)

    def register_game(self, user: User, game: Game) -> Game:
        self._check_admin_permission(user)

        existing_games = self.game_repository.search_by_name(
            game.name
        )

        if any(
            existing.name.strip().lower() == game.name.strip().lower()
            for existing in existing_games
        ):
            raise DuplicateError("Esse jogo já está cadastrado.")

        return self.game_repository.save(game)

    @staticmethod
    def _check_admin_permission(user: User) -> None:
        if not isinstance(user, User):
            raise PermissionError("Usuário inválido.")

        if not user.access_resource("admin"):
            raise PermissionError(
                "Você não possui permissão para essa operação."
            )

    def update_game(
        self,
        user: User,
        game_id: int,
        updated_game: Game
    ) -> Game:
        self._check_admin_permission(user)

        existing_game = self.get_game(game_id)

        if (
            existing_game.name.strip().lower()
            != updated_game.name.strip().lower()
        ):
            games = self.game_repository.search_by_name(
                updated_game.name
            )

            if any(game.id != game_id for game in games):
                raise DuplicateError("Esse jogo já está cadastrado.")

        updated_game.id = existing_game.id

        return self.game_repository.save(updated_game)

    def remove_game(self, user: User, game_id: int) -> None:
        self._check_admin_permission(user)

        game = self.get_game(game_id)

        self.game_repository.delete(game)