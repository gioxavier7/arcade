class ArcadiaError(Exception):
    """erro base de todas as regras do catálogo"""


class ValidationError(ArcadiaError):
    """dado inválido ao criar ou alterar um jogo"""


class DuplicateError(ArcadiaError):
    """tebtativa de cadastrar um jogo que já está no catálogo"""


class NotFoundError(ArcadiaError):
    """jogo procurado não está no catálogo"""
