
from datetime import datetime, timezone
from typing import Optional

from app.domain.exceptions.domain_exceptions import ValidationError


class Review:
    #representa a avaliação de um user sobre um jogo

    def __init__(
        self,
        user_id: int,
        game_id: int,
        score: int,
        text: Optional[str] = None
    ) -> None:

        self._validate_id(user_id, "usuário")
        self._validate_id(game_id, "jogo")
        self.validate_score(score)

        if text is not None and not isinstance(text, str):
            raise ValidationError("A avaliação deve ser um texto.")

        self.id: Optional[int] = None
        self.user_id = user_id
        self.game_id = game_id
        self.score = score
        self.text = text.strip() if text and text.strip() else None

        self.created_at = datetime.now(timezone.utc)
        self.updated_at = self.created_at

    @staticmethod
    def _validate_id(value: int, field: str) -> None:
        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or value <= 0
        ):
            raise ValidationError(f"ID do {field} inválido.")

    @staticmethod
    def validate_score(score: int) -> None:
        if (
            not isinstance(score, int)
            or isinstance(score, bool)
            or not 1 <= score <= 10
        ):
            raise ValidationError("A nota deve ser um número inteiro entre 1 e 10.")

    def change_score(self, new_score: int) -> None:
        self.validate_score(new_score)

        self.score = new_score
        self.update_timestamp()

    def edit_text(self, new_text: Optional[str]) -> None:
        if new_text is not None and not isinstance(new_text, str):
            raise ValidationError("A avaliação deve ser um texto.")

        self.text = new_text.strip() if new_text and new_text.strip() else None
        self.update_timestamp()

    def update_timestamp(self) -> None:
        self.updated_at = datetime.now(timezone.utc)
