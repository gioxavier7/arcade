from app.repositories.library_repository import LibraryRepository
from app.repositories.game_repository import GameRepository
from app.domain.entities.user import User
from app.domain.entities.library import Library
from app.domain.entities.library_item import LibraryItem
from app.domain.enums.game_status import GameStatus
from app.domain.exceptions.domain_exceptions import (ValidationError, NotFoundError, PermissionError)


class LibraryService:
    #gerencia as regras de negócio da biblioteca de jogos dos usuários

    def __init__(
        self,
        library_repository: LibraryRepository,
        game_repository: GameRepository,
    ) -> None:
        self.library_repository = library_repository
        self.game_repository = game_repository

    def _check_permission(self, user: User) -> None:
        if not isinstance(user, User) or not user.access_resource("library"):
            raise PermissionError("Acesso à biblioteca não permitido.")

    def _get_library(self, user: User) -> Library:
        self._check_permission(user)

        library = self.library_repository.find_by_user_id(user.id)

        if library is None:
            raise NotFoundError("Biblioteca não encontrada.")

        return library

    def add_game(self, user: User, game_id: int) -> LibraryItem:
        self._check_permission(user)

        game = self.game_repository.find_by_id(game_id)

        if game is None:
            raise NotFoundError("Jogo não encontrado.")

        library = self.library_repository.find_by_user_id(user.id)

        if library is None:
            library = Library(user_id=user.id)

        if any(item.game_id == game_id for item in library.items):
            raise ValidationError("Esse jogo já está na sua biblioteca.")

        item = LibraryItem(game_id=game_id)
        library.add_game(item)

        self.library_repository.save(library)

        return library.find_game(game_id)

    def remove_game(self, user: User, game_id: int) -> None:
        library = self._get_library(user)

        if library.find_game(game_id) is None:
            raise NotFoundError("Jogo não encontrado na biblioteca.")

        library.remove_game(game_id)
        self.library_repository.save(library)

    def change_status(
        self,
        user: User,
        game_id: int,
        status: GameStatus,
    ) -> LibraryItem:
        library = self._get_library(user)
        item = library.find_game(game_id)

        if item is None:
            raise NotFoundError("Jogo não encontrado na biblioteca.")

        if not isinstance(status, GameStatus):
            raise ValidationError("Status inválido.")

        item.change_status(status)
        self.library_repository.save(library)

        return item

    def register_hours(
        self,
        user: User,
        game_id: int,
        hours: float,
    ) -> LibraryItem:
        library = self._get_library(user)
        item = library.find_game(game_id)

        if item is None:
            raise NotFoundError("Jogo não encontrado na biblioteca.")

        item.register_hours(hours)
        self.library_repository.save(library)

        return item

    def update_note(
        self,
        user: User,
        game_id: int,
        note: str,
    ) -> LibraryItem:
        library = self._get_library(user)
        item = library.find_game(game_id)

        if item is None:
            raise NotFoundError("Jogo não encontrado na biblioteca.")

        item.update_note(note)
        self.library_repository.save(library)

        return item

    def list_games(self, user: User) -> list[LibraryItem]:
        library = self._get_library(user)
        return library.list_games()

    def filter_by_status(
        self,
        user: User,
        status: GameStatus,
    ) -> list[LibraryItem]:
        if not isinstance(status, GameStatus):
            raise ValidationError("Status inválido.")

        library = self._get_library(user)
        return library.filter_by_status(status)

    def get_statistics(self, user: User) -> dict:
        library = self._get_library(user)
        games_by_status = library.count_by_status()

        return {
            "total_games": len(library.list_games()),
            "total_hours": library.calculate_total_hours(),
            "games_by_status": {
                status.value: games_by_status[status]
                for status in GameStatus
            },
        }
