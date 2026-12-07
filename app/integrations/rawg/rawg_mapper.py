from datetime import date
from app.domain.entities.game import Game
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform

class RawgMapper:
    # convete os dados da RAWG para entidades do domínio do arcadia

    GENRE_MAPPING = {
        "action": Genre.ACTION,
        "adventure": Genre.ADVENTURE,
        "rpg": Genre.RPG,
        "shooter": Genre.FPS,
        "strategy": Genre.STRATEGY,
        "simulation": Genre.SIMULATION,
        "racing": Genre.RACING,
        "horror": Genre.HORROR,
        "indie": Genre.INDIE,
    }

    PLATFORM_MAPPING = {
        "pc": Platform.PC,
        "playstation 4": Platform.PLAYSTATION_4,
        "playstation 5": Platform.PLAYSTATION_5,
        "xbox one": Platform.XBOX_ONE,
        "xbox series s/x": Platform.XBOX_SERIES,
        "xbox series x": Platform.XBOX_SERIES,
        "xbox series s": Platform.XBOX_SERIES,
        "nintendo switch": Platform.NINTENDO_SWITCH,
    }

    @classmethod
    def to_game(cls, data: dict) -> Game:
        if not isinstance(data, dict):
            raise ValueError("Os dados do jogo devem ser um dicionário.")

        name = data.get("name")
        developers = data.get("developers", [])

        developer = (
            developers[0].get("name")
            if developers and isinstance(developers[0], dict)
            else None
        )

        if not name or not developer:
            raise ValueError(
                "O jogo precisa possuir nome e desenvolvedora."
            )

        release_date_value = data.get("released")

        if not release_date_value:
            raise ValueError(
                f"O jogo '{name}' não possui data de lançamento."
            )

        try:
            release_date = date.fromisoformat(release_date_value)
        except (ValueError, TypeError) as error:
            raise ValueError(
                f"Data de lançamento inválida para '{name}'."
            ) from error

        description = data.get("description_raw") or ""
        cover_url = data.get("background_image")

        game = Game(
            name=name,
            description=description,
            developer=developer,
            release_date=release_date,
            cover_url=cover_url,
        )

        cls._map_genres(game, data.get("genres", []))
        cls._map_platforms(game, data.get("platforms", []))

        return game

    @classmethod
    def _map_genres(cls, game: Game, genres: list) -> None:
        for item in genres:
            if not isinstance(item, dict):
                continue

            genre_name = item.get("name", "").strip().lower()
            genre = cls.GENRE_MAPPING.get(genre_name)

            if genre and genre not in game.genres:
                game.add_genre(genre)

    @classmethod
    def _map_platforms(cls, game: Game, platforms: list) -> None:
        for item in platforms:
            if not isinstance(item, dict):
                continue

            platform_data = item.get("platform", {})

            if not isinstance(platform_data, dict):
                continue

            platform_name = platform_data.get("name", "").strip().lower()
            platform = cls.PLATFORM_MAPPING.get(platform_name)

            if platform and platform not in game.platforms:
                game.add_platform(platform)
