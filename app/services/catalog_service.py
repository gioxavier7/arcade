from app.repositories.game_repository import GameRepository
from app.domain.entities.game import Game
from app.domain.entities.user import User
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform
from app.domain.exceptions.domain_exceptions import (ValidationError, DuplicateError, NotFoundError, PermissionError, ServiceUnavailableError,)
from app.integrations.rawg.rawg_client import RawgClient
from app.integrations.rawg.rawg_mapper import RawgMapper


class CatalogService:
    # gerencia as regras de negócio relacionadas ao catálogo

    def __init__(
        self,
        game_repository: GameRepository,
        rawg_client: RawgClient = None
    ) -> None:
        self.game_repository = game_repository
        self.rawg_client = rawg_client

    def _get_rawg_client(self) -> RawgClient:
        if self.rawg_client is None:
            try:
                self.rawg_client = RawgClient()
            except ValueError as error:
                raise ServiceUnavailableError(
                    "A integração com a RAWG não está configurada."
                ) from error

        return self.rawg_client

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

    def search_external_games(
        self,
        user: User,
        name: str
    ) -> list[dict]:
        self._check_admin_permission(user)

        if not isinstance(name, str) or not name.strip():
            raise ValidationError("Informe o nome do jogo para pesquisar.")

        response = self._get_rawg_client().search_games(
            name.strip(),
            page_size=10
        )

        games = []

        for item in response.get("results", []):
            if not isinstance(item, dict):
                continue

            platforms = [
                entry.get("platform", {}).get("name")
                for entry in item.get("platforms", [])
                if isinstance(entry, dict)
                and isinstance(entry.get("platform"), dict)
            ]

            genres = [
                entry.get("name")
                for entry in item.get("genres", [])
                if isinstance(entry, dict)
            ]

            games.append({
                "rawg_id": item.get("id"),
                "name": item.get("name"),
                "released": item.get("released"),
                "cover_url": item.get("background_image"),
                "rating": item.get("rating"),
                "genres": genres,
                "platforms": platforms,
            })

        return games

    def import_external_game(
        self,
        user: User,
        rawg_id: int
    ) -> Game:
        self._check_admin_permission(user)

        if (
            isinstance(rawg_id, bool)
            or not isinstance(rawg_id, int)
            or rawg_id <= 0
        ):
            raise ValidationError("ID externo inválido.")

        details = self._get_rawg_client().get_game_details(rawg_id)

        try:
            game = RawgMapper.to_game(details)
        except ValueError as error:
            #dados incompletos na RAWG (sem desenvolvedora ou data, por exemplo)
            reason = str(error)
            raise ValidationError(
                "Não foi possível importar este jogo: "
                f"{reason[:1].lower()}{reason[1:]}"
            ) from error

        return self.register_game(user, game)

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