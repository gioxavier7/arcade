from enum import StrEnum


class GameStatus(StrEnum):
    BACKLOG = "backlog"
    PLAYING = "playing"
    COMPLETED = "completed"
    ABANDONED = "abandoned"
