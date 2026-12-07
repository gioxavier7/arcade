#user autenticado da sessão, compartilhado pelos blueprints da API
from flask import session

from app.repositories.user_repository import UserRepository


def get_current_user():
    user_id = session.get("user_id")

    if user_id is None:
        return None

    user = UserRepository().find_by_id(user_id)

    if user is None or not user.is_active:
        session.clear()
        return None

    return user
