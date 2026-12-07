import os
import requests
from requests.exceptions import RequestException

class RawgClient:
    BASE_URL = "https://api.rawg.io/api"

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.getenv("RAWG_API_KEY")

        if not self.api_key:
            raise ValueError(
                "A chave da API RAWG não foi configurada."
            )

        self.session = requests.Session()
        self.session.params = {"key": self.api_key}

    def search_games(
        self,
        name: str,
        page_size: int = 10
    ) -> dict:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("O nome do jogo é obrigatório.")

        if not isinstance(page_size, int) or not 1 <= page_size <= 40:
            raise ValueError(
                "A quantidade de resultados deve estar entre 1 e 40."
            )

        return self._get(
            "/games",
            params={
                "search": name.strip(),
                "page_size": page_size,
            }
        )

    def get_game_details(self, game_id: int) -> dict:
        if isinstance(game_id, bool) or not isinstance(game_id, int) or game_id <= 0:
            raise ValueError("ID do jogo inválido.")

        return self._get(f"/games/{game_id}")

    def _get(self, endpoint: str, params: dict | None = None) -> dict:
        try:
            response = self.session.get(
                f"{self.BASE_URL}{endpoint}",
                params=params,
                timeout=15,
            )

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, dict):
                raise RuntimeError(
                    "A API RAWG retornou uma resposta inválida."
                )

            return data

        except RequestException as error:
            raise RuntimeError(
                "Não foi possível consultar a API RAWG."
            ) from error

        except ValueError as error:
            raise RuntimeError(
                "A API RAWG retornou um JSON inválido."
            ) from error
