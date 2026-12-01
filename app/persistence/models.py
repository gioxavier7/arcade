from app.persistence.database import db
from datetime import datetime, timezone

class GameModel(db.Model):
    #representa um jogo armazenado no banco de dados

    __tablename__ = "games"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    developer = db.Column(db.String(120), nullable=False)
    release_date = db.Column(db.Date, nullable=True)
    cover_url = db.Column(db.String(500), nullable=True)

    genres = db.relationship(
        "GameGenreModel",
        back_populates="game",
        cascade="all, delete-orphan"
    )

    platforms = db.relationship(
        "GamePlatformModel",
        back_populates="game",
        cascade="all, delete-orphan"
    )

    library_items = db.relationship(
        "LibraryItemModel",
        back_populates="game",
        cascade="all, delete-orphan"
    )

    reviews = db.relationship(
        "ReviewModel",
        back_populates="game",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<GameModel {self.name}>"

class GameGenreModel(db.Model):
    #representa um gênero associado a um jogo

    __tablename__ = "game_genre_items"

    __table_args__ = (
        db.UniqueConstraint("game_id", "genre"),
    )

    id = db.Column(db.Integer, primary_key=True)

    game_id = db.Column(
        db.Integer,
        db.ForeignKey("games.id"),
        nullable=False
    )

    genre = db.Column(db.String(50), nullable=False)

    game = db.relationship(
        "GameModel",
        back_populates="genres"
    )

class GamePlatformModel(db.Model):
    #representa uma plataforma associada a um jogo

    __tablename__ = "game_platform_items"

    __table_args__ = (
        db.UniqueConstraint("game_id", "platform"),
    )

    id = db.Column(db.Integer, primary_key=True)

    game_id = db.Column(
        db.Integer,
        db.ForeignKey("games.id"),
        nullable=False
    )

    platform = db.Column(db.String(50), nullable=False)

    game = db.relationship(
        "GameModel",
        back_populates="platforms"
    )

class UserModel(db.Model):
    #representa um usuário armazenado no banco

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(120), nullable=False)

    email = db.Column(
        db.String(150),
        nullable=False,
        unique=True,
        index=True
    )

    password_hash = db.Column(db.String(255), nullable=False)

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    user_type = db.Column(
        db.String(20),
        nullable=False
    )

    library = db.relationship(
        "LibraryModel",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )

    reviews = db.relationship(
        "ReviewModel",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<UserModel {self.email}>"

class LibraryModel(db.Model):
    #representa a biblioteca pessoal de um usuário

    __tablename__ = "libraries"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        unique=True
    )

    user = db.relationship(
        "UserModel",
        back_populates="library"
    )

    items = db.relationship(
        "LibraryItemModel",
        back_populates="library",
        cascade="all, delete-orphan"
    )

class LibraryItemModel(db.Model):
    #representa um jogo dentro da biblioteca de um usuário

    __tablename__ = "library_items"

    __table_args__ = (
        db.UniqueConstraint("library_id", "game_id"),
    )

    id = db.Column(db.Integer, primary_key=True)

    library_id = db.Column(
        db.Integer,
        db.ForeignKey("libraries.id"),
        nullable=False
    )

    game_id = db.Column(
        db.Integer,
        db.ForeignKey("games.id"),
        nullable=False
    )

    status = db.Column(db.String(30), nullable=False)

    hours_played = db.Column(
        db.Float,
        nullable=False,
        default=0.0
    )

    note = db.Column(db.Text, nullable=True)

    added_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    library = db.relationship(
        "LibraryModel",
        back_populates="items"
    )

    game = db.relationship(
        "GameModel",
        back_populates="library_items"
    )

class ReviewModel(db.Model):
    #representa uma avaliação feita por um usuário

    __tablename__ = "reviews"

    __table_args__ = (
        db.UniqueConstraint("user_id", "game_id"),
    )

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    game_id = db.Column(
        db.Integer,
        db.ForeignKey("games.id"),
        nullable=False
    )

    score = db.Column(db.Integer, nullable=False)

    text = db.Column(db.Text, nullable=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    user = db.relationship(
        "UserModel",
        back_populates="reviews"
    )

    game = db.relationship(
        "GameModel",
        back_populates="reviews"
    )