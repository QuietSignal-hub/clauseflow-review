"""Where uploaded contract files live: a local folder, or Azure Blob Storage in the cloud."""

import re
from pathlib import Path
from typing import Protocol

from .config import Settings


class Storage(Protocol):
    def save(self, path: str, data: bytes, content_type: str) -> str: ...

    def load(self, path: str) -> bytes: ...


def safe_filename(filename: str) -> str:
    name = Path(filename or "contract").name
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._") or "contract"
    return name[:120]


class LocalStorage:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir.resolve()

    def _resolve(self, path: str) -> Path:
        target = (self.base_dir / path).resolve()
        if self.base_dir not in target.parents:
            raise ValueError("Path escapes the storage folder")
        return target

    def save(self, path: str, data: bytes, content_type: str) -> str:
        target = self._resolve(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return path

    def load(self, path: str) -> bytes:
        return self._resolve(path).read_bytes()


class AzureBlobStorage:
    """Uses the app's managed identity (DefaultAzureCredential); no storage keys in config."""

    def __init__(self, account_url: str, container: str):
        from azure.identity import DefaultAzureCredential
        from azure.storage.blob import BlobServiceClient

        if not account_url:
            raise RuntimeError("STORAGE_BACKEND=azure_blob needs AZURE_STORAGE_ACCOUNT_URL.")
        service = BlobServiceClient(account_url=account_url, credential=DefaultAzureCredential())
        self.container = service.get_container_client(container)

    def save(self, path: str, data: bytes, content_type: str) -> str:
        from azure.storage.blob import ContentSettings

        self.container.upload_blob(
            name=path, data=data, overwrite=True, content_settings=ContentSettings(content_type=content_type)
        )
        return path

    def load(self, path: str) -> bytes:
        return self.container.download_blob(path).readall()


def build_storage(settings: Settings) -> Storage:
    if settings.storage_backend == "azure_blob":
        return AzureBlobStorage(settings.azure_storage_account_url, settings.azure_storage_container)
    return LocalStorage(settings.local_storage_dir)
