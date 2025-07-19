import shutil
from abc import ABC, abstractmethod
from pathlib import Path


class BaseFileConnector(ABC):
    @abstractmethod
    def get(self, _id: str) -> Path: ...

    @abstractmethod
    def create(self, _id: str, path: Path) -> Path: ...

    @abstractmethod
    def update(self, _id: str, path: Path) -> Path: ...

    @abstractmethod
    def delete(self, _id: str) -> bool: ...


class LocalFileConnector(BaseFileConnector):
    def __init__(self, base_dir: str):
        self.base_path = Path(base_dir)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _resolve_path(self, _id: str) -> Path:
        return self.base_path / _id

    def get(self, _id: str) -> Path:
        file_path = self._resolve_path(_id)
        if not file_path.exists():
            raise FileNotFoundError(f"File '{_id}' not found.")
        return file_path

    def create(self, _id: str, path: Path) -> Path:
        target_path = self._resolve_path(_id)
        if target_path.exists():
            raise FileExistsError(f"File '{_id}' already exists.")
        shutil.move(str(path), target_path)
        return target_path

    def update(self, _id: str, path: Path) -> Path:
        target_path = self._resolve_path(_id)
        if not target_path.exists():
            raise FileNotFoundError(f"File '{_id}' does not exist.")
        # Remplacer le fichier existant
        target_path.unlink()
        shutil.move(str(path), target_path)
        return target_path

    def delete(self, _id: str) -> bool:
        file_path = self._resolve_path(_id)
        if not file_path.exists():
            return False
        file_path.unlink()
        return True
