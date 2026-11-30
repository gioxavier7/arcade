
from datetime import datetime, timezone
from typing import Optional
from math import isfinite

from app.domain.enums.game_status import GameStatus
from app.domain.exceptions.domain_exceptions import ValidationError


class LibraryItem:
    #representa um jogo dentro da biblioteca de um user

    def __init__(
        self,
        game_id: int,
        status: GameStatus = GameStatus.BACKLOG,
        hours_played: float = 0.0,
        note: Optional[str] = None
    ) -> None:

        if not isinstance(game_id, int) or isinstance(game_id, bool) or game_id <= 0:
            raise ValidationError("ID do jogo inválido.")

        if not isinstance(status, GameStatus):
            raise ValidationError("Status inválido.")

        self.validate_hours(hours_played)

        self.id: Optional[int] = None
        self.library_id: Optional[int] = None
        self.game_id = game_id
        self.status = status
        self.hours_played = float(hours_played)
        self.note = note.strip() if note else None
        self.added_at = datetime.now(timezone.utc)

    def change_status(self, new_status: GameStatus) -> None:
        if not isinstance(new_status, GameStatus):
            raise ValidationError("Status inválido.")

        self.status = new_status

    def register_hours(self, hours: float) -> None:
        self.validate_hours(hours)

        if hours <= 0:
            raise ValidationError("As horas registradas devem ser maiores que zero.")

        self.hours_played += hours

    def update_note(self, new_note: Optional[str]) -> None:
        if new_note is not None and not isinstance(new_note, str):
            raise ValidationError("A observação deve ser um texto.")

        self.note = new_note.strip() if new_note and new_note.strip() else None

    @staticmethod
    def validate_hours(hours: float) -> None:
        if (
            isinstance(hours, bool)
            or not isinstance(hours, (int, float))
            or not isfinite(hours)
            or hours < 0
        ):
            raise ValidationError("A quantidade de horas é inválida.")
