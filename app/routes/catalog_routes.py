from flask import Blueprint, request, jsonify
from app.services.catalog_service import CatalogService
from app.repositories.game_repository import GameRepository
from app.domain.entities.game import Game
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform
from app.domain.exceptions.domain_exceptions import (ValidationError, DuplicateError, NotFoundError,PermissionError,)

catalog_bp = Blueprint("catalog", __name__, url_prefix="/api/games")

def get_catalog_service():
    return CatalogService(GameRepository())

def serialize_game(game):
    return {
        "id": game.id,
        "name": game.name,
        "description": game.description,
        "developer": game.developer,
        "release_date": str(game.release_date),
        "cover_url": game.cover_url,
        "genres": [genre.value for genre in game.genres],
        "platforms": [platform.value for platform in game.platforms],
    }

def get_current_user():
    # será conectado ao sistema de autenticação jaja
    return None

@catalog_bp.route("", methods=["GET"])
def list_games():
    service = get_catalog_service()
    games = service.list_games()

    return jsonify([serialize_game(game) for game in games]), 200

@catalog_bp.route("/<int:game_id>", methods=["GET"])
def get_game(game_id):
    try:
        game = get_catalog_service().get_game(game_id)
        return jsonify(serialize_game(game)), 200

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

@catalog_bp.route("/search", methods=["GET"])
def search_games():
    query = request.args.get("q", "")

    try:
        games = get_catalog_service().search_games(query)
        return jsonify([serialize_game(game) for game in games]), 200

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

@catalog_bp.route("/genre/<genre>", methods=["GET"])
def filter_by_genre(genre):
    try:
        selected_genre = Genre(genre.lower())
        games = get_catalog_service().filter_by_genre(selected_genre)

        return jsonify([serialize_game(game) for game in games]), 200

    except ValueError:
        return jsonify({"error": "Gênero inválido."}), 400

@catalog_bp.route("/platform/<platform>", methods=["GET"])
def filter_by_platform(platform):
    try:
        selected_platform = Platform(platform.lower())
        games = get_catalog_service().filter_by_platform(selected_platform)

        return jsonify([serialize_game(game) for game in games]), 200

    except ValueError:
        return jsonify({"error": "Plataforma inválida."}), 400

@catalog_bp.route("", methods=["POST"])
def register_game():
    try:
        data = request.get_json()

        if not data:
            raise ValidationError("Dados do jogo não informados.")

        user = get_current_user()

        game = Game(
            name=data.get("name"),
            description=data.get("description"),
            developer=data.get("developer"),
            release_date=data.get("release_date"),
            cover_url=data.get("cover_url"),
        )

        for genre in data.get("genres", []):
            game.add_genre(Genre(genre.upper()))

        for platform in data.get("platforms", []):
            game.add_platform(Platform(platform.upper()))

        saved_game = get_catalog_service().register_game(user, game)

        return jsonify(serialize_game(saved_game)), 201

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except DuplicateError as error:
        return jsonify({"error": str(error)}), 409

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

    except ValueError:
        return jsonify({"error": "Gênero ou plataforma inválidos."}), 400

@catalog_bp.route("/<int:game_id>", methods=["PUT"])
def update_game(game_id):
    try:
        data = request.get_json()

        if not data:
            raise ValidationError("Dados do jogo não informados.")

        user = get_current_user()

        game = Game(
            name=data.get("name"),
            description=data.get("description"),
            developer=data.get("developer"),
            release_date=data.get("release_date"),
            cover_url=data.get("cover_url"),
        )

        for genre in data.get("genres", []):
            game.add_genre(Genre(genre.upper()))

        for platform in data.get("platforms", []):
            game.add_platform(Platform(platform.upper()))

        updated = get_catalog_service().update_game(user, game_id, game)

        return jsonify(serialize_game(updated)), 200

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except DuplicateError as error:
        return jsonify({"error": str(error)}), 409

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except ValueError:
        return jsonify({"error": "Gênero ou plataforma inválidos."}), 400

@catalog_bp.route("/<int:game_id>", methods=["DELETE"])
def remove_game(game_id):
    try:
        user = get_current_user()

        get_catalog_service().remove_game(user, game_id)

        return jsonify({"message": "Jogo removido com sucesso."}), 200

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403