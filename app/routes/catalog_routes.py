from datetime import date
from flask import Blueprint, request, jsonify
from werkzeug.exceptions import BadRequest
from app.services.catalog_service import CatalogService
from app.repositories.game_repository import GameRepository
from app.routes.session_user import get_current_user
from app.domain.entities.game import Game
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform
from app.domain.exceptions.domain_exceptions import (ValidationError, DuplicateError, NotFoundError, PermissionError, AuthenticationError, ServiceUnavailableError,)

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

def get_request_data():
    try:
        data = request.get_json()

    except BadRequest as error:
        raise ValidationError("JSON inválido.") from error

    if not isinstance(data, dict):
        raise ValidationError(
            "Os dados devem ser enviados em formato JSON."
        )

    return data

def parse_release_date(value):
    if not isinstance(value, str):
        raise ValidationError("Data de lançamento inválida.")

    try:
        return date.fromisoformat(value)

    except ValueError as error:
        raise ValidationError("Data de lançamento inválida.") from error

def optional_text(data, field, label):
    value = data.get(field)

    if value is None:
        return None

    if not isinstance(value, str):
        raise ValidationError(f"{label} deve ser um texto.")

    return value

def text_list(data, field, label):
    values = data.get(field, [])

    if values is None:
        return []

    if not isinstance(values, list) or not all(
        isinstance(value, str) for value in values
    ):
        raise ValidationError(f"{label} devem ser uma lista de textos.")

    return values

def build_game(data):
    # monta o Game de POST/PUT validando os tipos antes do domínio
    game = Game(
        name=optional_text(data, "name", "O nome"),
        description=optional_text(data, "description", "A descrição") or "",
        developer=optional_text(data, "developer", "A desenvolvedora"),
        release_date=parse_release_date(data.get("release_date")),
        cover_url=optional_text(data, "cover_url", "A URL da capa"),
    )

    for genre in text_list(data, "genres", "Os gêneros"):
        game.add_genre(Genre(genre.lower()))

    for platform in text_list(data, "platforms", "As plataformas"):
        game.add_platform(Platform(platform.lower()))

    return game

def require_authenticated_user():
    user = get_current_user()

    if user is None:
        raise AuthenticationError("Autenticação necessária.")

    return user

@catalog_bp.route("", methods=["GET"])
def list_games():
    games = get_catalog_service().list_games()

    return jsonify([
        serialize_game(game)
        for game in games
    ]), 200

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

        return jsonify([
            serialize_game(game)
            for game in games
        ]), 200

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

@catalog_bp.route("/external/search", methods=["GET"])
def search_external_games():
    try:
        user = require_authenticated_user()
        query = request.args.get("q", "")

        games = get_catalog_service().search_external_games(
            user,
            query
        )

        return jsonify({
            "results": games,
            "count": len(games),
        }), 200

    except AuthenticationError as error:
        return jsonify({"error": str(error)}), 401

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except ServiceUnavailableError as error:
        return jsonify({"error": str(error)}), 503

    except RuntimeError:
        return jsonify({
            "error": "Não foi possível consultar a API RAWG."
        }), 502

@catalog_bp.route(
    "/external/import/<int:rawg_id>",
    methods=["POST"]
)
def import_external_game(rawg_id):
    try:
        user = require_authenticated_user()

        game = get_catalog_service().import_external_game(
            user,
            rawg_id
        )

        return jsonify({
            "message": "Jogo importado com sucesso.",
            "game": serialize_game(game),
        }), 201

    except AuthenticationError as error:
        return jsonify({"error": str(error)}), 401

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except DuplicateError as error:
        return jsonify({"error": str(error)}), 409

    except ServiceUnavailableError as error:
        return jsonify({"error": str(error)}), 503

    except RuntimeError:
        return jsonify({
            "error": "Não foi possível consultar ou importar o jogo da RAWG."
        }), 502

@catalog_bp.route("/genre/<genre>", methods=["GET"])
def filter_by_genre(genre):
    try:
        selected_genre = Genre(genre.lower())
        games = get_catalog_service().filter_by_genre(selected_genre)

        return jsonify([
            serialize_game(game)
            for game in games
        ]), 200

    except ValueError:
        return jsonify({"error": "Gênero inválido."}), 400

@catalog_bp.route("/platform/<platform>", methods=["GET"])
def filter_by_platform(platform):
    try:
        selected_platform = Platform(platform.lower())
        games = get_catalog_service().filter_by_platform(selected_platform)

        return jsonify([
            serialize_game(game)
            for game in games
        ]), 200

    except ValueError:
        return jsonify({"error": "Plataforma inválida."}), 400

@catalog_bp.route("", methods=["POST"])
def register_game():
    try:
        data = get_request_data()
        user = require_authenticated_user()

        game = build_game(data)

        saved_game = get_catalog_service().register_game(user, game)

        return jsonify(serialize_game(saved_game)), 201

    except AuthenticationError as error:
        return jsonify({"error": str(error)}), 401

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except DuplicateError as error:
        return jsonify({"error": str(error)}), 409

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

    except ValueError:
        return jsonify({
            "error": "Gênero ou plataforma inválidos."
        }), 400

@catalog_bp.route("/<int:game_id>", methods=["PUT"])
def update_game(game_id):
    try:
        data = get_request_data()
        user = require_authenticated_user()

        game = build_game(data)

        updated = get_catalog_service().update_game(
            user,
            game_id,
            game
        )

        return jsonify(serialize_game(updated)), 200

    except AuthenticationError as error:
        return jsonify({"error": str(error)}), 401

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except DuplicateError as error:
        return jsonify({"error": str(error)}), 409

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except ValueError:
        return jsonify({
            "error": "Gênero ou plataforma inválidos."
        }), 400

@catalog_bp.route("/<int:game_id>", methods=["DELETE"])
def remove_game(game_id):
    try:
        user = require_authenticated_user()

        get_catalog_service().remove_game(user, game_id)

        return jsonify({
            "message": "Jogo removido com sucesso."
        }), 200

    except AuthenticationError as error:
        return jsonify({"error": str(error)}), 401

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400