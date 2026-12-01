from datetime import timezone
from sqlalchemy.exc import IntegrityError
from app.domain.entities.admin_user import AdminUser
from app.domain.entities.regular_user import RegularUser
from app.domain.exceptions.domain_exceptions import (DuplicateError, ValidationError)
from app.persistence.database import db
from app.persistence.models import UserModel
from app.repositories.repository import Repository

class UserRepository(Repository):
    #gerencia a persistência dos usuários

    def save(self, entity: RegularUser | AdminUser) -> RegularUser | AdminUser:
        if not isinstance(entity, (RegularUser, AdminUser)):
            raise ValidationError("Tipo de usuário inválido.")

        user_model = None

        if entity.id is not None:
            user_model = db.session.get(UserModel, entity.id)

        if user_model is None:
            user_model = UserModel()
            db.session.add(user_model)

        user_model.name = entity.name
        user_model.email = entity.email
        user_model.password_hash = entity.password_hash
        user_model.created_at = entity.created_at
        user_model.is_active = entity.is_active
        user_model.user_type = (
            "admin" if isinstance(entity, AdminUser) else "regular"
        )

        try:
            db.session.commit()
            entity.id = user_model.id
            return entity

        except IntegrityError as error:
            db.session.rollback()
            raise DuplicateError("Este e-mail já está cadastrado.") from error

        except Exception:
            db.session.rollback()
            raise

    def find_by_id(self, entity_id: int) -> RegularUser | AdminUser | None:
        user_model = db.session.get(UserModel, entity_id)

        if user_model is None:
            return None

        return self._to_domain(user_model)

    def find_by_email(self, email: str) -> RegularUser | AdminUser | None:
        user_model = db.session.scalar(
            db.select(UserModel).where(
                UserModel.email == email.strip().lower()
            )
        )

        if user_model is None:
            return None

        return self._to_domain(user_model)

    def list_all(self) -> list[RegularUser | AdminUser]:
        user_models = db.session.scalars(
            db.select(UserModel).order_by(UserModel.name)
        ).all()

        return [self._to_domain(user) for user in user_models]

    def delete(self, entity: RegularUser | AdminUser) -> None:
        user_model = db.session.get(UserModel, entity.id)

        if user_model is None:
            return

        try:
            db.session.delete(user_model)
            db.session.commit()

        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def _to_domain(user_model: UserModel) -> RegularUser | AdminUser:
        if user_model.user_type == "admin":
            user = AdminUser(
                name=user_model.name,
                email=user_model.email,
                password_hash=user_model.password_hash,
            )
        else:
            user = RegularUser(
                name=user_model.name,
                email=user_model.email,
                password_hash=user_model.password_hash,
            )

        user.id = user_model.id
        user.created_at = user_model.created_at
        user.is_active = user_model.is_active

        if user.created_at.tzinfo is None:
            user.created_at = user.created_at.replace(tzinfo=timezone.utc)

        return user
