from datetime import date
import pytest
from sqlalchemy import text
from app.domain.entities.game import Game
from app.domain.entities.library import Library
from app.domain.entities.library_item import LibraryItem
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform
from app.domain.enums.game_status import GameStatus
from app.domain.exceptions.domain_exceptions import (ValidationError, DuplicateError)
from app.persistence.database import db
from app.persistence.models import UserModel
from app.repositories.game_repository import GameRepository
from app.repositories.library_repository import LibraryRepository
from app.domain.entities.review import Review
from app.repositories.review_repository import ReviewRepository
from app.domain.entities.regular_user import RegularUser
from app.domain.entities.admin_user import AdminUser
from app.repositories.user_repository import UserRepository
from app.persistence.models import (LibraryModel, LibraryItemModel, ReviewModel, GameModel)

def create_user_and_game():
    user = UserModel(
        name="Test User",
        email="test@arcadia.com",
        password_hash="test-hash",
        user_type="regular"
    )

    db.session.add(user)
    db.session.commit()

    game = Game(
        name="Test Game",
        description="Game for integration tests.",
        developer="Test Studio",
        release_date=date(2024, 1, 10)
    )

    GameRepository().save(game)

    return user, game

def test_postgres_connection(postgres_app_context):
    result = db.session.execute(text("SELECT 1")).scalar()

    assert result == 1

def test_save_and_find_game_postgres(postgres_app_context):
    repository = GameRepository()

    game = Game(
        name="The Witcher 3",
        description="RPG de mundo aberto.",
        developer="CD Projekt Red",
        release_date=date(2015, 5, 18),
        cover_url="https://example.com/witcher3.jpg"
    )

    saved_game = repository.save(game)

    assert saved_game.id is not None

    found_game = repository.find_by_id(saved_game.id)

    assert found_game is not None
    assert found_game.name == "The Witcher 3"
    assert found_game.developer == "CD Projekt Red"

def test_save_game_with_genres_and_platforms_postgres(
    postgres_app_context
):
    repository = GameRepository()

    game = Game(
        name="Cyberpunk 2077",
        description="RPG futurista.",
        developer="CD Projekt Red",
        release_date=date(2020, 12, 10)
    )

    game.add_genre(Genre.RPG)
    game.add_genre(Genre.ACTION)
    game.add_platform(Platform.PC)
    game.add_platform(Platform.PLAYSTATION_5)

    repository.save(game)

    found_game = repository.find_by_id(game.id)

    assert found_game is not None
    assert set(found_game.genres) == {Genre.RPG, Genre.ACTION}
    assert set(found_game.platforms) == {
        Platform.PC,
        Platform.PLAYSTATION_5
    }

def test_update_game_relationships_postgres(postgres_app_context):
    repository = GameRepository()

    game = Game(
        name="Elden Ring",
        description="RPG de fantasia.",
        developer="FromSoftware",
        release_date=date(2022, 2, 25)
    )

    game.add_genre(Genre.RPG)
    game.add_platform(Platform.PC)

    repository.save(game)

    game.add_genre(Genre.ACTION)
    game.add_platform(Platform.PLAYSTATION_5)

    repository.save(game)

    updated_game = repository.find_by_id(game.id)

    assert set(updated_game.genres) == {
        Genre.RPG,
        Genre.ACTION
    }

    assert set(updated_game.platforms) == {
        Platform.PC,
        Platform.PLAYSTATION_5
    }

def test_filter_games_by_genre_postgres(postgres_app_context):
    repository = GameRepository()

    game = Game(
        name="Resident Evil 4",
        description="Jogo de terror e ação.",
        developer="Capcom",
        release_date=date(2023, 3, 24)
    )

    game.add_genre(Genre.HORROR)
    repository.save(game)

    results = repository.filter_by_genre(Genre.HORROR)

    assert len(results) == 1
    assert results[0].name == "Resident Evil 4"

def test_filter_games_by_platform_postgres(postgres_app_context):
    repository = GameRepository()

    game = Game(
        name="God of War Ragnarök",
        description="Aventura mitológica.",
        developer="Santa Monica Studio",
        release_date=date(2022, 11, 9)
    )

    game.add_platform(Platform.PLAYSTATION_5)
    repository.save(game)

    results = repository.filter_by_platform(
        Platform.PLAYSTATION_5
    )

    assert len(results) == 1
    assert results[0].name == "God of War Ragnarök"

def test_save_and_find_library_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = LibraryRepository()

    library = Library(user_id=user.id)
    library.add_game(LibraryItem(game_id=game.id))

    repository.save(library)

    found_library = repository.find_by_id(library.id)

    assert found_library is not None
    assert found_library.user_id == user.id
    assert len(found_library.items) == 1
    assert found_library.items[0].game_id == game.id

def test_find_library_by_user_id_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = LibraryRepository()

    library = Library(user_id=user.id)
    library.add_game(LibraryItem(game_id=game.id))

    repository.save(library)

    found_library = repository.find_by_user_id(user.id)

    assert found_library is not None
    assert found_library.id == library.id

def test_update_library_item_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = LibraryRepository()

    library = Library(user_id=user.id)

    item = LibraryItem(
        game_id=game.id,
        status=GameStatus.BACKLOG,
        hours_played=5,
        note="Começar depois."
    )

    library.add_game(item)
    repository.save(library)

    item.change_status(GameStatus.PLAYING)
    item.register_hours(3)
    item.update_note("Jogando atualmente.")

    repository.save(library)

    updated_item = repository.find_item(library.id, game.id)

    assert updated_item is not None
    assert updated_item.status == GameStatus.PLAYING
    assert updated_item.hours_played == 8
    assert updated_item.note == "Jogando atualmente."

def test_list_library_items_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = LibraryRepository()

    library = Library(user_id=user.id)
    library.add_game(
        LibraryItem(
            game_id=game.id,
            status=GameStatus.COMPLETED,
            hours_played=20
        )
    )

    repository.save(library)

    items = repository.list_items(library.id)

    assert len(items) == 1
    assert items[0].game_id == game.id
    assert items[0].hours_played == 20

def test_delete_library_item_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = LibraryRepository()

    library = Library(user_id=user.id)
    library.add_game(LibraryItem(game_id=game.id))

    repository.save(library)

    repository.delete_item(library.id, game.id)

    assert repository.find_item(library.id, game.id) is None
    assert repository.list_items(library.id) == []

def test_save_and_find_review_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = ReviewRepository()

    review = Review(
        user_id=user.id,
        game_id=game.id,
        score=9,
        text="Excelente jogo!"
    )

    repository.save(review)

    found_review = repository.find_by_id(review.id)

    assert found_review is not None
    assert found_review.user_id == user.id
    assert found_review.game_id == game.id
    assert found_review.score == 9
    assert found_review.text == "Excelente jogo!"

def test_find_review_by_user_and_game_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = ReviewRepository()

    review = Review(user_id=user.id, game_id=game.id, score=8)
    repository.save(review)

    found_review = repository.find_by_user_and_game(user.id, game.id)

    assert found_review is not None
    assert found_review.id == review.id

def test_list_reviews_by_game_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = ReviewRepository()

    review = Review(user_id=user.id, game_id=game.id, score=9)
    repository.save(review)

    reviews = repository.list_by_game(game.id)

    assert len(reviews) == 1
    assert reviews[0].user_id == user.id

def test_list_reviews_by_user_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = ReviewRepository()

    review = Review(user_id=user.id, game_id=game.id, score=8)
    repository.save(review)

    reviews = repository.list_by_user(user.id)

    assert len(reviews) == 1
    assert reviews[0].game_id == game.id

def test_list_all_reviews_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = ReviewRepository()

    repository.save(
        Review(user_id=user.id, game_id=game.id, score=10)
    )

    reviews = repository.list_all()

    assert len(reviews) == 1
    assert reviews[0].score == 10

def test_update_review_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = ReviewRepository()

    review = Review(
        user_id=user.id,
        game_id=game.id,
        score=7,
        text="Bom jogo."
    )
    repository.save(review)

    review.change_score(10)
    review.edit_text("Excelente jogo!")

    repository.save(review)

    updated_review = repository.find_by_id(review.id)

    assert updated_review is not None
    assert updated_review.score == 10
    assert updated_review.text == "Excelente jogo!"
    assert updated_review.updated_at >= updated_review.created_at

def test_get_average_score_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = ReviewRepository()

    repository.save(
        Review(user_id=user.id, game_id=game.id, score=8)
    )

    assert repository.get_average_score(game.id) == 8.0

def test_delete_review_postgres(postgres_app_context):
    user, game = create_user_and_game()
    repository = ReviewRepository()

    review = Review(user_id=user.id, game_id=game.id, score=9)
    repository.save(review)

    repository.delete(review)

    assert repository.find_by_id(review.id) is None
    assert repository.list_by_game(game.id) == []

def test_save_and_find_regular_user_postgres(postgres_app_context):
    repository = UserRepository()

    user = RegularUser(
        name="Giovana",
        email="giovana@arcadia.com",
        password_hash="hashed-password"
    )

    repository.save(user)

    found_user = repository.find_by_id(user.id)

    assert found_user is not None
    assert isinstance(found_user, RegularUser)
    assert found_user.name == "Giovana"
    assert found_user.email == "giovana@arcadia.com"

def test_save_and_find_admin_user_postgres(postgres_app_context):
    repository = UserRepository()

    admin = AdminUser(
        name="Admin",
        email="admin@arcadia.com",
        password_hash="hashed-password"
    )

    repository.save(admin)

    found_user = repository.find_by_id(admin.id)

    assert found_user is not None
    assert isinstance(found_user, AdminUser)
    assert found_user.access_resource("admin")

def test_find_user_by_email_postgres(postgres_app_context):
    repository = UserRepository()

    user = RegularUser(
        name="Test User",
        email="test@arcadia.com",
        password_hash="hashed-password"
    )

    repository.save(user)

    found_user = repository.find_by_email("TEST@ARCADIA.COM")

    assert found_user is not None
    assert found_user.id == user.id

def test_list_all_users_postgres(postgres_app_context):
    repository = UserRepository()

    regular = RegularUser(
        name="Ana",
        email="ana@arcadia.com",
        password_hash="hash-1"
    )

    admin = AdminUser(
        name="Bruno",
        email="bruno@arcadia.com",
        password_hash="hash-2"
    )

    repository.save(regular)
    repository.save(admin)

    users = repository.list_all()

    assert len(users) == 2
    assert [user.name for user in users] == ["Ana", "Bruno"]

def test_update_user_postgres(postgres_app_context):
    repository = UserRepository()

    user = RegularUser(
        name="Original Name",
        email="original@arcadia.com",
        password_hash="old-hash"
    )

    repository.save(user)

    user.change_name("Updated Name")
    user.change_email("updated@arcadia.com")
    user.change_password("new-hash")
    user.deactivate()

    repository.save(user)

    updated_user = repository.find_by_id(user.id)

    assert updated_user is not None
    assert updated_user.name == "Updated Name"
    assert updated_user.email == "updated@arcadia.com"
    assert updated_user.password_hash == "new-hash"
    assert updated_user.is_active is False

def test_delete_user_postgres(postgres_app_context):
    repository = UserRepository()

    user = RegularUser(
        name="Delete User",
        email="delete@arcadia.com",
        password_hash="hashed-password"
    )

    repository.save(user)
    repository.delete(user)

    assert repository.find_by_id(user.id) is None

def test_user_created_at_persists_postgres(postgres_app_context):
    repository = UserRepository()

    user = RegularUser(
        name="Date User",
        email="date@arcadia.com",
        password_hash="hashed-password"
    )

    original_created_at = user.created_at
    repository.save(user)

    found_user = repository.find_by_id(user.id)

    assert found_user is not None
    assert found_user.created_at == original_created_at

def test_deactivated_user_persists_postgres(postgres_app_context):
    repository = UserRepository()

    user = AdminUser(
        name="Inactive Admin",
        email="inactive@arcadia.com",
        password_hash="hashed-password"
    )

    user.deactivate()
    repository.save(user)

    found_user = repository.find_by_id(user.id)

    assert found_user is not None
    assert found_user.is_active is False
    assert found_user.access_resource("admin") is False

def test_delete_user_cascades_library_and_reviews_postgres(
    postgres_app_context
):
    user, game = create_user_and_game()

    library_repository = LibraryRepository()
    review_repository = ReviewRepository()
    user_repository = UserRepository()

    library = Library(user_id=user.id)
    library.add_game(LibraryItem(game_id=game.id))
    library_repository.save(library)

    review = Review(
        user_id=user.id,
        game_id=game.id,
        score=9
    )
    review_repository.save(review)

    user_repository.delete(
        UserRepository().find_by_id(user.id)
    )

    assert db.session.get(UserModel, user.id) is None
    assert db.session.get(LibraryModel, library.id) is None
    assert db.session.get(LibraryItemModel, library.items[0].id) is None
    assert db.session.get(ReviewModel, review.id) is None

def test_delete_library_cascades_items_postgres(
    postgres_app_context
):
    user, game = create_user_and_game()

    repository = LibraryRepository()

    library = Library(user_id=user.id)
    library.add_game(LibraryItem(game_id=game.id))
    repository.save(library)

    item_id = library.items[0].id

    repository.delete(library)

    assert db.session.get(LibraryModel, library.id) is None
    assert db.session.get(LibraryItemModel, item_id) is None

def test_delete_game_with_related_records_is_blocked_postgres(
    postgres_app_context
):
    user, game = create_user_and_game()

    library_repository = LibraryRepository()
    review_repository = ReviewRepository()
    game_repository = GameRepository()

    library = Library(user_id=user.id)
    library.add_game(LibraryItem(game_id=game.id))
    library_repository.save(library)

    review = Review(
        user_id=user.id,
        game_id=game.id,
        score=10
    )
    review_repository.save(review)

    with pytest.raises(ValidationError):
        game_repository.delete(game)

    assert game_repository.find_by_id(game.id) is not None
    assert library_repository.find_item(
        library.id, game.id
    ) is not None
    assert review_repository.find_by_id(review.id) is not None

def test_delete_game_with_library_item_is_blocked_postgres(
    postgres_app_context
):
    user, game = create_user_and_game()

    library_repository = LibraryRepository()
    game_repository = GameRepository()

    library = Library(user_id=user.id)
    library.add_game(LibraryItem(game_id=game.id))
    library_repository.save(library)

    with pytest.raises(ValidationError):
        game_repository.delete(game)

    assert game_repository.find_by_id(game.id) is not None
    assert db.session.get(UserModel, user.id) is not None
    assert db.session.get(LibraryModel, library.id) is not None
    assert library_repository.find_item(
        library.id, game.id
    ) is not None

def test_duplicate_user_email_postgres(postgres_app_context):
    repository = UserRepository()

    first_user = RegularUser(
        name="First User",
        email="duplicate@arcadia.com",
        password_hash="hash-1"
    )

    second_user = RegularUser(
        name="Second User",
        email="duplicate@arcadia.com",
        password_hash="hash-2"
    )

    repository.save(first_user)

    with pytest.raises(DuplicateError):
        repository.save(second_user)

    found_user = repository.find_by_email("duplicate@arcadia.com")

    assert found_user is not None
    assert found_user.id == first_user.id
    assert found_user.name == "First User"
    assert len(repository.list_all()) == 1

def test_duplicate_game_in_library_postgres(postgres_app_context):
    user, game = create_user_and_game()

    repository = LibraryRepository()
    library = Library(user_id=user.id)

    library.add_game(LibraryItem(game_id=game.id))

    with pytest.raises(DuplicateError):
        library.add_game(LibraryItem(game_id=game.id))

    repository.save(library)

    items = repository.list_items(library.id)

    assert len(items) == 1
    assert items[0].game_id == game.id

def test_duplicate_review_updates_existing_postgres(
    postgres_app_context
):
    user, game = create_user_and_game()

    repository = ReviewRepository()

    first_review = Review(
        user_id=user.id,
        game_id=game.id,
        score=7,
        text="Bom jogo."
    )

    repository.save(first_review)

    second_review = Review(
        user_id=user.id,
        game_id=game.id,
        score=10,
        text="Excelente jogo!"
    )

    repository.save(second_review)

    reviews = repository.list_by_game(game.id)

    assert len(reviews) == 1
    assert second_review.id == first_review.id
    assert reviews[0].score == 10
    assert reviews[0].text == "Excelente jogo!"

def test_library_save_rolls_back_on_invalid_game_postgres(
    postgres_app_context
):
    user = UserModel(
        name="Transaction User",
        email="transaction@arcadia.com",
        password_hash="test-hash",
        user_type="regular"
    )

    db.session.add(user)
    db.session.commit()

    repository = LibraryRepository()
    library = Library(user_id=user.id)

    library.add_game(
        LibraryItem(game_id=999999)
    )

    with pytest.raises(DuplicateError):
        repository.save(library)

    assert repository.find_by_user_id(user.id) is None

    # confirma que a sessão continua utilizável após o rollback
    assert db.session.get(UserModel, user.id) is not None
