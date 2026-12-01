from abc import ABC, abstractmethod
from typing import Any

class Repository(ABC):
    #define o contrato básico para os repositórios

    @abstractmethod
    def save(self, entity: Any) -> Any:
        pass

    @abstractmethod
    def find_by_id(self, entity_id: int) -> Any:
        pass

    @abstractmethod
    def list_all(self) -> list:
        pass

    @abstractmethod
    def delete(self, entity: Any) -> None:
        pass
