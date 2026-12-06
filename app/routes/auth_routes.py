from flask import Blueprint, request, jsonify, session
from flask_wtf.csrf import generate_csrf
from app.services.auth_service import AuthService
from app.repositories.user_repository import UserRepository
from app.domain.exceptions.domain_exceptions import (ValidationError, DuplicateError, AuthenticationError,)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

def get_auth_service():
    return AuthService(UserRepository())

def serialize_user(user):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "is_active": user.is_active,
        "user_type": user.__class__.__name__,
    }

@auth_bp.route("/csrf-token", methods=["GET"])
def get_csrf_token():
    return jsonify({"csrf_token": generate_csrf()}), 200

@auth_bp.route("/register", methods=["POST"])
def register():
    try:
        data = request.get_json()

        if not isinstance(data, dict):
            raise ValidationError("Dados não informados ou inválidos.")

        user = get_auth_service().register(
            name=data.get("name"),
            email=data.get("email"),
            password=data.get("password"),
        )

        return jsonify(serialize_user(user)), 201

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except DuplicateError as error:
        return jsonify({"error": str(error)}), 409

@auth_bp.route("/login", methods=["POST"])
def login():
    try:
        data = request.get_json()

        if not isinstance(data, dict):
            raise ValidationError("Dados não informados ou inválidos.")

        user = get_auth_service().authenticate(
            email=data.get("email"),
            password=data.get("password"),
        )

        # evita reutilizar uma sessão anterior
        session.clear()
        session["user_id"] = user.id

        return jsonify({
            "message": "Login realizado com sucesso.",
            "user": serialize_user(user),
            "csrf_token": generate_csrf(),
        }), 200

    except AuthenticationError as error:
        return jsonify({"error": str(error)}), 401

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

@auth_bp.route("/me", methods=["GET"])
def current_user():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify({"error": "Usuário não autenticado."}), 401

    user = get_auth_service().get_user(user_id)

    if not user.is_active:
        session.clear()
        return jsonify({"error": "Conta desativada."}), 401

    return jsonify(serialize_user(user)), 200

@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()

    return jsonify({
        "message": "Logout realizado com sucesso.",
        "csrf_token": generate_csrf(),
    }), 200