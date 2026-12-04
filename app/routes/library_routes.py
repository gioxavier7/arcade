from flask import Blueprint, request, jsonify, session
from app.services.library_service import LibraryService
from app.repositories.library_repository import LibraryRepository
from app.repositories.game_repository import GameRepository
from app.repositories.user_repository import UserRepository
from app.domain.enums.game_status import GameStatus
from app.domain.exceptions.domain_exceptions import (ValidationError, NotFoundError, PermissionError,)

library_bp = Blueprint(
    "library",
    __name__,
    url_prefix="/api/library",
)

def get_library_service():
    return LibraryService(
        LibraryRepository(),
        GameRepository(),
    )

def get_current_user():
    user_id = session.get("user_id")

    if user_id is None:
        return None

    return UserRepository().find_by_id(user_id)

def serialize_item(item):
    return {
        "id": item.id,
        "game_id": item.game_id,
        "status": item.status.value,
        "hours_played": item.hours_played,
        "note": item.note,
        "added_at": item.added_at.isoformat(),
    }

def serialize_items(items):
    return [serialize_item(item) for item in items]

@library_bp.route("", methods=["GET"])
def list_games():
    user = get_current_user()

    if user is None:
        return jsonify({"error": "Autenticação necessária."}), 401

    try:
        items = get_library_service().list_games(user)
        return jsonify(serialize_items(items)), 200

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

@library_bp.route("", methods=["POST"])
def add_game():
    user = get_current_user()

    if user is None:
        return jsonify({"error": "Autenticação necessária."}), 401

    try:
        data = request.get_json()

        if not data or "game_id" not in data:
            raise ValidationError("ID do jogo não informado.")

        item = get_library_service().add_game(
            user,
            data["game_id"],
        )

        return jsonify(serialize_item(item)), 201

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

@library_bp.route("/<int:game_id>", methods=["DELETE"])
def remove_game(game_id):
    user = get_current_user()

    if user is None:
        return jsonify({"error": "Autenticação necessária."}), 401

    try:
        get_library_service().remove_game(user, game_id)

        return jsonify({"message": "Jogo removido da biblioteca."}), 200

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

@library_bp.route("/<int:game_id>/status", methods=["PATCH"])
def change_status(game_id):
    user = get_current_user()

    if user is None:
        return jsonify({"error": "Autenticação necessária."}), 401

    try:
        data = request.get_json()

        if not data or "status" not in data:
            raise ValidationError("Status não informado.")

        status = GameStatus(data["status"].lower())

        item = get_library_service().change_status(
            user,
            game_id,
            status,
        )

        return jsonify(serialize_item(item)), 200

    except ValueError:
        return jsonify({"error": "Status inválido."}), 400

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

@library_bp.route("/<int:game_id>/hours", methods=["PATCH"])
def register_hours(game_id):
    user = get_current_user()

    if user is None:
        return jsonify({"error": "Autenticação necessária."}), 401

    try:
        data = request.get_json()

        if not data or "hours" not in data:
            raise ValidationError("Horas não informadas.")

        item = get_library_service().register_hours(
            user,
            game_id,
            data["hours"],
        )

        return jsonify(serialize_item(item)), 200

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

@library_bp.route("/<int:game_id>/note", methods=["PATCH"])
def update_note(game_id):
    user = get_current_user()

    if user is None:
        return jsonify({"error": "Autenticação necessária."}), 401

    try:
        data = request.get_json()

        if not data or "note" not in data:
            raise ValidationError("Anotação não informada.")

        item = get_library_service().update_note(
            user,
            game_id,
            data["note"],
        )

        return jsonify(serialize_item(item)), 200

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

@library_bp.route("/status/<status>", methods=["GET"])
def filter_by_status(status):
    user = get_current_user()

    if user is None:
        return jsonify({"error": "Autenticação necessária."}), 401

    try:
        selected_status = GameStatus(status.lower())

        items = get_library_service().filter_by_status(
            user,
            selected_status,
        )

        return jsonify(serialize_items(items)), 200

    except ValueError:
        return jsonify({"error": "Status inválido."}), 400

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

@library_bp.route("/stats", methods=["GET"])
def get_statistics():
    user = get_current_user()

    if user is None:
        return jsonify({"error": "Autenticação necessária."}), 401

    try:
        stats = get_library_service().get_statistics(user)
        return jsonify(stats), 200

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403