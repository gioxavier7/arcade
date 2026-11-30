from enum import StrEnum

import pytest

from app.domain.enums.game_status import GameStatus
from app.domain.enums.genre import Genre
from app.domain.enums.platform import Platform


@pytest.mark.parametrize(
    ("enum_type", "expected_members"),
    [
        (
            Genre,
            (
                ("ACTION", "action"),
                ("ADVENTURE", "adventure"),
                ("RPG", "rpg"),
                ("FPS", "fps"),
                ("STRATEGY", "strategy"),
                ("SIMULATION", "simulation"),
                ("RACING", "racing"),
                ("HORROR", "horror"),
                ("INDIE", "indie"),
            ),
        ),
        (
            Platform,
            (
                ("PC", "pc"),
                ("PLAYSTATION_4", "playstation_4"),
                ("PLAYSTATION_5", "playstation_5"),
                ("XBOX_ONE", "xbox_one"),
                ("XBOX_SERIES", "xbox_series"),
                ("NINTENDO_SWITCH", "nintendo_switch"),
            ),
        ),
        (
            GameStatus,
            (
                ("BACKLOG", "backlog"),
                ("PLAYING", "playing"),
                ("COMPLETED", "completed"),
                ("ABANDONED", "abandoned"),
            ),
        ),
    ],
)
def test_enum_members_have_expected_string_values(
    enum_type: type[StrEnum],
    expected_members: tuple[tuple[str, str], ...],
) -> None:
    members = list(enum_type)

    assert [(member.name, member.value) for member in members] == list(expected_members)
    assert all(isinstance(member, str) for member in members)


@pytest.mark.parametrize("enum_type", [Genre, Platform, GameStatus])
def test_unknown_enum_values_are_rejected(enum_type: type[StrEnum]) -> None:
    with pytest.raises(ValueError):
        enum_type("unknown")
