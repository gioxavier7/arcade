class ArcadiaError(Exception):
    pass


class ValidationError(ArcadiaError):
    pass


class NotFoundError(ArcadiaError):
    pass


class DuplicateError(ArcadiaError):
    pass


class PermissionError(ArcadiaError):
    pass


class AuthenticationError(ArcadiaError):
    pass


class ServiceUnavailableError(ArcadiaError):
    # um serviço externo necessário
    pass
