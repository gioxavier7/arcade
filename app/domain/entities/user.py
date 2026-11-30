
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Optional

from app.domain.exceptions.domain_exceptions import ValidationError


class User(ABC):
 #classe abstrata que representa um usuário

    def __init__(
        self,
        name: str,
        email: str,
        password_hash: str
    ) -> None:

        if not name or not name.strip():
            raise ValidationError("O nome é obrigatório.")

        if not email or "@" not in email:
            raise ValidationError("E-mail inválido.")

        if not password_hash:
            raise ValidationError("A senha é obrigatória.")

        self.id: Optional[int] = None
        self.name = name.strip()
        self.email = email.strip().lower()
        self.password_hash = password_hash
        self.created_at = datetime.now(timezone.utc)
        self.is_active = True

    def change_name(self, new_name: str) -> None:
        if not new_name or not new_name.strip():
            raise ValidationError("O nome não pode ser vazio.")

        self.name = new_name.strip()

    def change_email(self, new_email: str) -> None:
        if not new_email or "@" not in new_email:
            raise ValidationError("E-mail inválido.")

        self.email = new_email.strip().lower()

    def change_password(self, new_password_hash: str) -> None:
        if not new_password_hash:
            raise ValidationError("A senha não pode ser vazia.")

        self.password_hash = new_password_hash

    def deactivate(self) -> None:
        self.is_active = False

    @abstractmethod
    def access_resource(self, resource: str) -> bool:
        #Verifica se o usuário pode acessar determinado recurso
        pass
