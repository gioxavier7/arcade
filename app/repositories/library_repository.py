from sqlalchemy.exc import IntegrityError
from app.repositories.repository import Repository
from app.persistence.database import db
from app.persistence.models import LibraryModel, LibraryItemModel
from app.domain.entities.library import Library
from app.domain.entities.library_item import LibraryItem
from app.domain.enums.game_status import GameStatus
from app.domain.exceptions.domain_exceptions import (DuplicateError)

class LibraryRepository(Repository):
    #gerencia a persistência das bibliotecas dos usuários

    def save(self, entity: Library) -> Library:
        if not isinstance(entity, Library):
            raise TypeError("A entidade precisa ser uma Library.")

        library_model = None

        if entity.id is not None:
            library_model = db.session.get(LibraryModel, entity.id)

        if library_model is None:
            library_model = db.session.scalar(
                db.select(LibraryModel).where(
                    LibraryModel.user_id == entity.user_id
                )
            )

        if library_model is None:
            library_model = LibraryModel(user_id=entity.user_id)
            db.session.add(library_model)

        library_model.user_id = entity.user_id

        try:
            db.session.flush()

            existing_items = {
                item.id: item
                for item in library_model.items
            }

            desired_ids = set()

            for item in entity.items:
                item_model = None

                if item.id is not None:
                    item_model = existing_items.get(item.id)

                if item_model is None:
                    item_model = next(
                        (
                            existing
                            for existing in library_model.items
                            if existing.game_id == item.game_id
                        ),
                        None
                    )

                if item_model is None:
                    item_model = LibraryItemModel(
                        game_id=item.game_id
                    )
                    library_model.items.append(item_model)

                item_model.game_id = item.game_id
                item_model.status = item.status.value
                item_model.hours_played = item.hours_played
                item_model.note = item.note

                if item.id is None:
                    item_model.added_at = item.added_at

                db.session.flush()

                item.id = item_model.id
                item.library_id = library_model.id
                desired_ids.add(item_model.id)

            # remove do banco os itens que não estão mais na entidade
            for existing in list(library_model.items):
                if existing.id not in desired_ids:
                    library_model.items.remove(existing)

            db.session.commit()

            entity.id = library_model.id

            return entity

        except IntegrityError as error:
            db.session.rollback()
            raise DuplicateError(
                "Essa biblioteca ou um de seus jogos já está cadastrado."
            ) from error

        except Exception:
            db.session.rollback()
            raise

    def find_by_id(self, entity_id: int) -> Library | None:
        library_model = db.session.get(LibraryModel, entity_id)

        if library_model is None:
            return None

        return self._to_domain(library_model)

    def find_by_user_id(self, user_id: int) -> Library | None:
        library_model = db.session.scalar(
            db.select(LibraryModel).where(
                LibraryModel.user_id == user_id
            )
        )

        if library_model is None:
            return None

        return self._to_domain(library_model)

    def find_item(
        self,
        library_id: int,
        game_id: int
    ) -> LibraryItem | None:

        item_model = db.session.scalar(
            db.select(LibraryItemModel).where(
                LibraryItemModel.library_id == library_id,
                LibraryItemModel.game_id == game_id
            )
        )

        if item_model is None:
            return None

        return self._item_to_domain(item_model)

    def list_items(self, library_id: int) -> list[LibraryItem]:
        library_model = db.session.get(LibraryModel, library_id)

        if library_model is None:
            return []

        return [
            self._item_to_domain(item)
            for item in library_model.items
        ]

    def list_all(self) -> list[Library]:
        """Retorna todas as bibliotecas cadastradas."""

        library_models = db.session.scalars(
            db.select(LibraryModel).order_by(LibraryModel.user_id)
        ).all()

        return [
            self._to_domain(library_model)
            for library_model in library_models
        ]

    def delete_item(self, library_id: int, game_id: int) -> None:
        item_model = db.session.scalar(
            db.select(LibraryItemModel).where(
                LibraryItemModel.library_id == library_id,
                LibraryItemModel.game_id == game_id
            )
        )

        if item_model is None:
            return

        try:
            db.session.delete(item_model)
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

    def delete(self, entity: Library) -> None:
        library_model = db.session.get(LibraryModel, entity.id)

        if library_model is None:
            return

        try:
            db.session.delete(library_model)
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def _to_domain(library_model: LibraryModel) -> Library:
        library = Library(user_id=library_model.user_id)
        library.id = library_model.id

        for item_model in library_model.items:
            library.add_game(
                LibraryRepository._item_to_domain(item_model)
            )

        return library

    @staticmethod
    def _item_to_domain(item_model: LibraryItemModel) -> LibraryItem:
        item = LibraryItem(
            game_id=item_model.game_id,
            status=GameStatus(item_model.status),
            hours_played=item_model.hours_played,
            note=item_model.note
        )

        item.id = item_model.id
        item.library_id = item_model.library_id
        item.added_at = item_model.added_at

        return item
