from abc import ABC, abstractmethod

from shared.database.schemas.documents.schema import Document


class BaseLoader(ABC):
    @abstractmethod
    def load(self, path: str) -> list[Document]: ...
