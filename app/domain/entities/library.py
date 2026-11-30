
from typing import Optional

from app.domain.entities.library_item import LibraryItem
from app.domain.enums.game_status import GameStatus
from app.domain.exceptions.domain_exceptions import (ValidationError, DuplicateError, NotFoundError)


class Library:
    #representa a biblioteca pessoal de um user

    def __init__(self, user_id: int) -> None:
        if (
            not isinstance(user_id, int)
            or isinstance(user_id, bool)
            or user_id <= 0
        ):
            raise ValidationError("ID do usuário inválido.")

        self.id: Optional[int] = None
        self.user_id = user_id
        self.items: list[LibraryItem] = []

    def add_game(self, item: LibraryItem) -> None:
        if not isinstance(item, LibraryItem):
            raise ValidationError("O item informado é inválido.")

        if any(existing.game_id == item.game_id for existing in self.items):
            raise DuplicateError("Esse jogo já está na biblioteca.")

        self.items.append(item)

    def remove_game(self, game_id: int) -> None:
        item = self.find_game(game_id)
        self.items.remove(item)

    def find_game(self, game_id: int) -> LibraryItem:
        for item in self.items:
            if item.game_id == game_id:
                return item

        raise NotFoundError("Jogo não encontrado na biblioteca.")

    def list_games(self) -> list[LibraryItem]:
        return self.items.copy()

    def filter_by_status(
        self,
        status: GameStatus
    ) -> list[LibraryItem]:

        if not isinstance(status, GameStatus):
            raise ValidationError("Status inválido.")

        return [
            item for item in self.items
            if item.status == status
        ]

    def calculate_total_hours(self) -> float:
        return sum(item.hours_played for item in self.items)

    def count_by_status(self) -> dict[GameStatus, int]:
        return {
            status: sum(
                1 for item in self.items
                if item.status == status
            )
            for status in GameStatus
        }