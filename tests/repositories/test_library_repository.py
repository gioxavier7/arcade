from datetime import date
from app.domain.entities.library import Library
from app.domain.entities.library_item import LibraryItem
from app.domain.entities.regular_user import RegularUser
from app.domain.entities.game import Game
from app.repositories.user_repository import UserRepository
from app.repositories.game_repository import GameRepository


def test_save_and_find_library(
    app_context,
    library_repository
):
    # Arrange: cria e salva um usuário
    user = RegularUser(
        name="Gi",
        email="gi@example.com",
        password_hash="hashed_password"
    )

    user_repository = UserRepository()
    user_repository.save(user)

    # Arrange: cria e salva um jogo
    game = Game(
        name="The Witcher 3",
        description="RPG de mundo aberto",
        developer="CD Projekt Red",
        release_date=date(2015, 5, 19)
    )

    game_repository = GameRepository()
    game_repository.save(game)

    # Arrange: cria uma biblioteca com o jogo
    library = Library(user_id=user.id)

    item = LibraryItem(
        game_id=game.id
    )

    library.add_game(item)

    # Act: salva e recupera a biblioteca
    library_repository.save(library)

    recovered_library = library_repository.find_by_user_id(
        user.id
    )

    # Assert: verifica os resultados
    assert recovered_library is not None
    assert recovered_library.id == library.id
    assert recovered_library.user_id == user.id

    assert len(recovered_library.items) == 1
    assert recovered_library.items[0].game_id == game.id

# busca item da biblioteca
def test_find_item(
    app_context,
    library_repository
):
    user = RegularUser(
        "Gi", "gi@example.com", "hashed_password"
    )
    UserRepository().save(user)

    game = Game(
        "The Witcher 3",
        "RPG de mundo aberto",
        "CD Projekt Red",
        date(2015, 5, 19)
    )
    GameRepository().save(game)

    library = Library(user.id)
    library.add_game(LibraryItem(game.id))

    library_repository.save(library)

    item = library_repository.find_item(
        library.id,
        game.id
    )

    assert item is not None
    assert item.game_id == game.id

# listar todos os jogos da biblioteca
def test_list_items(
    app_context,
    library_repository
):
    user = RegularUser(
        "Gi", "gi@example.com", "hashed_password"
    )
    UserRepository().save(user)

    game = Game(
        "Minecraft",
        "Jogo de construção",
        "Mojang",
        date(2011, 11, 18)
    )
    GameRepository().save(game)

    library = Library(user.id)
    library.add_game(LibraryItem(game.id))

    library_repository.save(library)

    items = library_repository.list_items(library.id)

    assert len(items) == 1
    assert items[0].game_id == game.id

# remove item da biblioteca
def test_delete_item(
    app_context,
    library_repository
):
    user = RegularUser(
        "Gi", "gi@example.com", "hashed_password"
    )
    UserRepository().save(user)

    game = Game(
        "Stardew Valley",
        "Simulador de fazenda",
        "ConcernedApe",
        date(2016, 2, 26)
    )
    GameRepository().save(game)

    library = Library(user.id)
    library.add_game(LibraryItem(game.id))

    library_repository.save(library)

    library_repository.delete_item(
        library.id,
        game.id
    )

    items = library_repository.list_items(library.id)

    assert len(items) == 0