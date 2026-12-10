from datetime import date
from enum import StrEnum
from excecoes import ValidationError

class Genre(StrEnum):
    # mesmos valores de app/domain/enums/genre.py
    ACTION = "action"
    ADVENTURE = "adventure"
    RPG = "rpg"
    FPS = "fps"
    STRATEGY = "strategy"
    SIMULATION = "simulation"
    RACING = "racing"
    HORROR = "horror"
    INDIE = "indie"


class Platform(StrEnum):
    # mesmos valores de app/domain/enums/platform.py
    PC = "pc"
    PLAYSTATION_4 = "playstation_4"
    PLAYSTATION_5 = "playstation_5"
    XBOX_ONE = "xbox_one"
    XBOX_SERIES = "xbox_series"
    NINTENDO_SWITCH = "nintendo_switch"


class Jogo:

    def __init__(
        self,
        nome: str,
        desenvolvedora: str,
        data_lancamento: date,
        generos: list[Genre],
        plataformas: list[Platform],
        descricao: str = "",
        favorito: bool = False,
        vezes_iniciado: int = 0,
    ) -> None:
        self._validar_texto(nome, "O nome do jogo é obrigatório.")
        self._validar_texto(desenvolvedora, "A desenvolvedora é obrigatória.")

        if not isinstance(data_lancamento, date):
            raise ValidationError("A data de lançamento deve ser uma data.")

        if not isinstance(descricao, str):
            raise ValidationError("A descrição deve ser um texto.")

        if not isinstance(favorito, bool):
            raise ValidationError("Favorito deve ser True ou False.")

        if (
            not isinstance(vezes_iniciado, int)
            or isinstance(vezes_iniciado, bool)
            or vezes_iniciado < 0
        ):
            raise ValidationError("Vezes iniciado deve ser um inteiro >= 0.")

        self.nome = nome.strip()
        self.desenvolvedora = desenvolvedora.strip()
        self.data_lancamento = data_lancamento
        self.descricao = descricao.strip()
        self.favorito = favorito
        self.vezes_iniciado = vezes_iniciado

        # gêneros e plataformas passam pelas mesmas regras do Game do Arcadia
        self.generos: list[Genre] = []
        self.plataformas: list[Platform] = []

        if not generos:
            raise ValidationError("Informe pelo menos um gênero.")
        if not plataformas:
            raise ValidationError("Informe pelo menos uma plataforma.")

        for genero in generos:
            self.add_genre(genero)
        for plataforma in plataformas:
            self.add_platform(plataforma)

    @staticmethod
    def _validar_texto(valor: str, mensagem: str) -> None:
        if not isinstance(valor, str) or not valor.strip():
            raise ValidationError(mensagem)

    def add_genre(self, genero: Genre) -> None:
        if not isinstance(genero, Genre):
            raise ValidationError("Gênero inválido.")
        if genero in self.generos:
            raise ValidationError("Esse gênero já foi adicionado.")
        self.generos.append(genero)

    def add_platform(self, plataforma: Platform) -> None:
        if not isinstance(plataforma, Platform):
            raise ValidationError("Plataforma inválida.")
        if plataforma in self.plataformas:
            raise ValidationError("Essa plataforma já foi adicionada.")
        self.plataformas.append(plataforma)

    # funcionalidade adicional: favoritar e contar quantas vezes foi iniciado

    def favoritar(self) -> None:
        self.favorito = True

    def desfavoritar(self) -> None:
        self.favorito = False

    def iniciar(self) -> None:
        self.vezes_iniciado += 1

    def chave(self) -> tuple[str, str]:
        return (self.nome.casefold(), self.desenvolvedora.casefold())

    def __str__(self) -> str:
        estrela = "★" if self.favorito else "☆"
        generos = ", ".join(g.value for g in self.generos)
        plataformas = ", ".join(p.value for p in self.plataformas)
        return (
            f"{estrela} {self.nome} ({self.data_lancamento.year}) - {self.desenvolvedora}\n"
            f"   Gêneros: {generos} | Plataformas: {plataformas} | "
            f"Iniciado {self.vezes_iniciado}x"
        )
