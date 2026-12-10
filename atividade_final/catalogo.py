import csv
from datetime import date
from excecoes import DuplicateError, NotFoundError, ValidationError
from jogo import Genre, Jogo, Platform

COLUNAS = [
    "nome",
    "desenvolvedora",
    "data_lancamento",
    "generos",
    "plataformas",
    "descricao",
    "favorito",
    "vezes_iniciado",
]
SEPARADOR_LISTA = "|"  # separa vários gêneros/plataformas na mesma célula


class Catalogo:
    def __init__(self) -> None:
        self._jogos: list[Jogo] = []

    def __len__(self) -> int:
        return len(self._jogos)

    def listar(self) -> list[Jogo]:
        return self._jogos.copy()

    # cadastro e remoção

    def adicionar(self, jogo: Jogo) -> None:
        if not isinstance(jogo, Jogo):
            raise ValidationError("Só é possível cadastrar objetos da classe Jogo.")

        if any(existente.chave() == jogo.chave() for existente in self._jogos):
            raise DuplicateError(
                f"'{jogo.nome}' de {jogo.desenvolvedora} já está no catálogo."
            )

        self._jogos.append(jogo)

    def buscar(self, nome: str, desenvolvedora: str) -> Jogo:
        chave = (nome.strip().casefold(), desenvolvedora.strip().casefold())
        for jogo in self._jogos:
            if jogo.chave() == chave:
                return jogo
        raise NotFoundError(f"'{nome}' de {desenvolvedora} não está no catálogo.")

    def remover(self, nome: str, desenvolvedora: str) -> Jogo:
        jogo = self.buscar(nome, desenvolvedora)
        self._jogos.remove(jogo)
        return jogo

    # consultas

    def buscar_por_nome(self, termo: str) -> list[Jogo]:
        termo = termo.strip().casefold()
        return [j for j in self._jogos if termo in j.nome.casefold()]

    def filtrar_por_genero(self, genero: Genre) -> list[Jogo]:
        if not isinstance(genero, Genre):
            raise ValidationError("Gênero inválido.")
        return [j for j in self._jogos if genero in j.generos]

    def filtrar_por_plataforma(self, plataforma: Platform) -> list[Jogo]:
        if not isinstance(plataforma, Platform):
            raise ValidationError("Plataforma inválida.")
        return [j for j in self._jogos if plataforma in j.plataformas]

    # funcionalidade adicional

    def favoritar(self, nome: str, desenvolvedora: str) -> None:
        self.buscar(nome, desenvolvedora).favoritar()

    def desfavoritar(self, nome: str, desenvolvedora: str) -> None:
        self.buscar(nome, desenvolvedora).desfavoritar()

    def iniciar(self, nome: str, desenvolvedora: str) -> None:
        self.buscar(nome, desenvolvedora).iniciar()

    def listar_favoritos(self) -> list[Jogo]:
        return [j for j in self._jogos if j.favorito]

    def mais_jogados(self) -> list[Jogo]:
        return sorted(self._jogos, key=lambda j: j.vezes_iniciado, reverse=True)

    # CSV

    def exportar_csv(self, caminho: str) -> None:
        with open(caminho, "w", newline="", encoding="utf-8") as arquivo:
            escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS)
            escritor.writeheader()
            for jogo in self._jogos:
                escritor.writerow({
                    "nome": jogo.nome,
                    "desenvolvedora": jogo.desenvolvedora,
                    "data_lancamento": jogo.data_lancamento.isoformat(),
                    "generos": SEPARADOR_LISTA.join(g.value for g in jogo.generos),
                    "plataformas": SEPARADOR_LISTA.join(p.value for p in jogo.plataformas),
                    "descricao": jogo.descricao,
                    "favorito": jogo.favorito,
                    "vezes_iniciado": jogo.vezes_iniciado,
                })

    def importar_csv(self, caminho: str) -> None:
        with open(caminho, newline="", encoding="utf-8") as arquivo:
            for linha in csv.DictReader(arquivo):
                self.adicionar(Jogo(
                    nome=linha["nome"],
                    desenvolvedora=linha["desenvolvedora"],
                    data_lancamento=date.fromisoformat(linha["data_lancamento"]),
                    generos=[Genre(g) for g in linha["generos"].split(SEPARADOR_LISTA)],
                    plataformas=[
                        Platform(p) for p in linha["plataformas"].split(SEPARADOR_LISTA)
                    ],
                    descricao=linha["descricao"],
                    favorito=linha["favorito"] == "True",
                    vezes_iniciado=int(linha["vezes_iniciado"]),
                ))
