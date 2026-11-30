
from datetime import date
from typing import Optional

from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform
from app.domain.exceptions.domain_exceptions import ValidationError


class Game:
    #representa um jogo cadastrado no catálogo 

    def __init__(
        self,
        name: str,
        description: str,
        developer: str,
        release_date: date,
        cover_url: Optional[str] = None
    ) -> None:

        self._validate_required_fields(name, developer)

        self.id: Optional[int] = None
        self.name = name.strip()
        self.description = description.strip()
        self.developer = developer.strip()
        self.release_date = release_date
        self.cover_url = cover_url

        self.genres: list[Genre] = []
        self.platforms: list[Platform] = []

    @staticmethod
    def _validate_required_fields(name: str, developer: str) -> None:
        if not name or not name.strip():
            raise ValidationError("O nome do jogo é obrigatório.")

        if not developer or not developer.strip():
            raise ValidationError("A desenvolvedora é obrigatória.")

    def add_genre(self, genre: Genre) -> None:
        if not isinstance(genre, Genre):
            raise ValidationError("Gênero inválido.")

        if genre in self.genres:
            raise ValidationError("Esse gênero já foi adicionado.")

        self.genres.append(genre)

    def remove_genre(self, genre: Genre) -> None:
        if genre not in self.genres:
            raise ValidationError("Esse gênero não está cadastrado.")

        self.genres.remove(genre)

    def add_platform(self, platform: Platform) -> None:
        if not isinstance(platform, Platform):
            raise ValidationError("Plataforma inválida.")

        if platform in self.platforms:
            raise ValidationError("Essa plataforma já foi adicionada.")

        self.platforms.append(platform)

    def remove_platform(self, platform: Platform) -> None:
        if platform not in self.platforms:
            raise ValidationError("Essa plataforma não está cadastrada.")

        self.platforms.remove(platform)

    def get_details(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "developer": self.developer,
            "release_date": self.release_date.isoformat(),
            "cover_url": self.cover_url,
            "genres": [genre.value for genre in self.genres],
            "platforms": [platform.value for platform in self.platforms]
        }
