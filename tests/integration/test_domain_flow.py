
from datetime import date

from app.domain.entities.game import Game
from app.domain.entities.library import Library
from app.domain.entities.library_item import LibraryItem
from app.domain.entities.review import Review
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform
from app.domain.enums.game_status import GameStatus


def test_complete_game_flow():
    # 1. criação do jogo
    game = Game(
        name="Red Dead Redemption 2",
        description="Jogo de ação e aventura em mundo aberto.",
        developer="Rockstar Games",
        release_date=date(2018, 10, 26)
    )

    # 2. config do catálogo
    game.add_genre(Genre.ACTION)
    game.add_genre(Genre.ADVENTURE)
    game.add_platform(Platform.PC)

    # 3. criação da biblioteca
    library = Library(user_id=1)

    # 4. adição do jogo na biblioteca
    item = LibraryItem(game_id=1)
    library.add_game(item)

    # 5. interação com a biblioteca
    item.change_status(GameStatus.PLAYING)
    item.register_hours(10)
    item.register_hours(5)

    # 6. criação de avaliação
    review = Review(
        user_id=1,
        game_id=1,
        score=9,
        text="Excelente experiência!"
    )

    # verificações
    assert game.name == "Red Dead Redemption 2"
    assert Genre.ACTION in game.genres
    assert Platform.PC in game.platforms

    assert len(library.list_games()) == 1
    assert library.find_game(1).status == GameStatus.PLAYING
    assert library.calculate_total_hours() == 15

    assert review.user_id == library.user_id
    assert review.game_id == item.game_id
    assert review.score == 9
