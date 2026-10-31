"""Storage abstraction for prospectus files, isolating filesystem paths from user input."""

import os
import uuid
from abc import ABC, abstractmethod
from pathlib import Path
from typing import BinaryIO

from django.conf import settings


class DocumentStorage(ABC):
    """Interface for saving, retrieving, and removing uploaded prospectus files."""

    @abstractmethod
    def save(self, file_obj: BinaryIO) -> str:
        """Save raw bytes to private storage and return an internal storage key/path."""

    @abstractmethod
    def get_absolute_path(self, storage_key: str) -> Path:
        """Return local filesystem path if available, or raise error if remote-only."""

    @abstractmethod
    def delete(self, storage_key: str) -> bool:
        """Permanently remove stored file."""


class LocalFileSystemStorage(DocumentStorage):
    """Local filesystem storage using randomized UUID filenames."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = base_dir or getattr(settings, "UPLOAD_STORAGE_DIR", Path("data/uploads"))
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save(self, file_obj: BinaryIO) -> str:
        # Generate random filename; never use original filename
        random_name = f"{uuid.uuid4().hex}.pdf"
        dest_path = self.base_dir / random_name

        with open(dest_path, "wb") as f:
            for chunk in file_obj.chunks() if hasattr(file_obj, "chunks") else [file_obj.read()]:
                f.write(chunk)

        return random_name

    def get_absolute_path(self, storage_key: str) -> Path:
        # Prevent directory traversal attacks
        safe_key = os.path.basename(storage_key)
        return self.base_dir / safe_key

    def delete(self, storage_key: str) -> bool:
        path = self.get_absolute_path(storage_key)
        if path.exists():
            try:
                path.unlink()
                return True
            except OSError:
                return False
        return False


class CloudStorageStub(DocumentStorage):
    """Documented stub for Google Cloud Storage or AWS S3 production integration."""

    def save(self, file_obj: BinaryIO) -> str:
        raise NotImplementedError("CloudStorageStub: configure GCS or S3 credentials in prod.")

    def get_absolute_path(self, storage_key: str) -> Path:
        raise NotImplementedError("CloudStorageStub does not provide local paths.")

    def delete(self, storage_key: str) -> bool:
        raise NotImplementedError("CloudStorageStub: delete hook.")


def get_document_storage() -> DocumentStorage:
    """Factory returning configured storage engine."""
    return LocalFileSystemStorage()
