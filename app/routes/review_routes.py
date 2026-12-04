from flask import Blueprint, request, jsonify, session
from app.services.review_service import ReviewService
from app.repositories.review_repository import ReviewRepository
from app.repositories.game_repository import GameRepository
from app.repositories.user_repository import UserRepository
from app.domain.exceptions.domain_exceptions import (ValidationError, DuplicateError, NotFoundError, PermissionError,)

review_bp = Blueprint(
    "reviews",
    __name__,
    url_prefix="/api/reviews",
)

def get_review_service():
    return ReviewService(
        ReviewRepository(),
        GameRepository(),
    )

def get_current_user():
    user_id = session.get("user_id")

    if user_id is None:
        return None

    return UserRepository().find_by_id(user_id)

def serialize_review(review):
    return {
        "id": review.id,
        "user_id": review.user_id,
        "game_id": review.game_id,
        "score": review.score,
        "text": review.text,
        "created_at": review.created_at.isoformat(),
        "updated_at": review.updated_at.isoformat(),
    }

def serialize_reviews(reviews):
    return [serialize_review(review) for review in reviews]

@review_bp.route("/game/<int:game_id>", methods=["GET"])
def list_game_reviews(game_id):
    try:
        reviews = get_review_service().list_game_reviews(game_id)

        return jsonify(serialize_reviews(reviews)), 200

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

@review_bp.route("/game/<int:game_id>/average", methods=["GET"])
def get_game_average(game_id):
    try:
        average = get_review_service().get_game_average_score(game_id)

        return jsonify({"game_id": game_id, "average": average}), 200

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

@review_bp.route("/game/<int:game_id>", methods=["POST"])
def create_review(game_id):
    user = get_current_user()

    if user is None:
        return jsonify({"error": "Autenticação necessária."}), 401

    try:
        data = request.get_json()

        if not data or "score" not in data:
            raise ValidationError("Nota não informada.")

        review = get_review_service().create_review(
            user=user,
            game_id=game_id,
            score=data["score"],
            text=data.get("text"),
        )

        return jsonify(serialize_review(review)), 201

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except DuplicateError as error:
        return jsonify({"error": str(error)}), 409

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

@review_bp.route("/<int:review_id>", methods=["GET"])
def get_review(review_id):
    try:
        review = get_review_service().get_review(review_id)

        return jsonify(serialize_review(review)), 200

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

@review_bp.route("/<int:review_id>", methods=["PUT"])
def update_review(review_id):
    user = get_current_user()

    if user is None:
        return jsonify({"error": "Autenticação necessária."}), 401

    try:
        data = request.get_json()

        if not data or "score" not in data:
            raise ValidationError("Nota não informada.")

        review = get_review_service().update_review(
            user=user,
            review_id=review_id,
            score=data["score"],
            text=data.get("text"),
        )

        return jsonify(serialize_review(review)), 200

    except ValidationError as error:
        return jsonify({"error": str(error)}), 400

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

@review_bp.route("/<int:review_id>", methods=["DELETE"])
def remove_review(review_id):
    user = get_current_user()

    if user is None:
        return jsonify({"error": "Autenticação necessária."}), 401

    try:
        get_review_service().remove_review(user, review_id)

        return jsonify({"message": "Avaliação removida com sucesso."}), 200

    except NotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

@review_bp.route("/my", methods=["GET"])
def list_my_reviews():
    user = get_current_user()

    if user is None:
        return jsonify({"error": "Autenticação necessária."}), 401

    try:
        reviews = get_review_service().list_user_reviews(user)

        return jsonify(serialize_reviews(reviews)), 200

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403