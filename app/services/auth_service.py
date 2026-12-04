from werkzeug.security import generate_password_hash, check_password_hash
from app.repositories.user_repository import UserRepository
from app.domain.entities.regular_user import RegularUser
from app.domain.entities.admin_user import AdminUser
from app.domain.entities.user import User
from app.domain.exceptions.domain_exceptions import (ValidationError, DuplicateError, NotFoundError, AuthenticationError,)


class AuthService:
    #gerencia as regras de negócio da autenticação e gerenciamento de usuários

    def __init__(self, user_repository: UserRepository) -> None:
        self.user_repository = user_repository

    def register(
        self,
        name: str,
        email: str,
        password: str,
    ) -> RegularUser:

        if not password or len(password) < 8:
            raise ValidationError(
                "A senha deve possuir pelo menos 8 caracteres."
            )

        existing_user = self.user_repository.find_by_email(email)

        if existing_user is not None:
            raise DuplicateError("Esse e-mail já está cadastrado.")

        password_hash = generate_password_hash(password)

        user = RegularUser(
            name=name,
            email=email,
            password_hash=password_hash,
        )

        return self.user_repository.save(user)

    def authenticate(self, email: str, password: str) -> User:

        user = self.user_repository.find_by_email(email)

        if user is None:
            raise AuthenticationError("E-mail ou senha incorretos.")

        if not user.is_active:
            raise AuthenticationError("Esta conta está desativada.")

        password_valid = check_password_hash(
            user.password_hash,
            password,
        )

        if not password_valid:
            raise AuthenticationError("E-mail ou senha incorretos.")

        return user

    def get_user(self, user_id: int) -> User:

        user = self.user_repository.find_by_id(user_id)

        if user is None:
            raise NotFoundError("Usuário não encontrado.")

        return user

    def change_password(
        self,
        user_id: int,
        current_password: str,
        new_password: str,
    ) -> None:

        user = self.get_user(user_id)

        if not check_password_hash(
            user.password_hash,
            current_password,
        ):
            raise AuthenticationError("Senha atual incorreta.")

        if not new_password or len(new_password) < 8:
            raise ValidationError(
                "A nova senha deve possuir pelo menos 8 caracteres."
            )

        new_hash = generate_password_hash(new_password)
        user.change_password(new_hash)

        self.user_repository.save(user)

    def deactivate_account(self, user_id: int) -> None:

        user = self.get_user(user_id)
        user.deactivate()

        self.user_repository.save(user)
