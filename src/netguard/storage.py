"""Artifact storage: Azure Blob Storage in the cloud, a local folder otherwise.

When the environment variable AZURE_STORAGE_CONNECTION_STRING is set, every
operation goes to Azure Blob Storage. Without it (developer laptop, unit tests)
the same API works on ``storage_local/<container>/<blob>``, so pipelines run
unchanged in both environments.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from .config import ROOT

DATA_CONTAINER = os.getenv("NETGUARD_DATA_CONTAINER", "netguard-data")
MODELS_CONTAINER = os.getenv("NETGUARD_MODELS_CONTAINER", "netguard-models")


class Storage:
    def __init__(self, connection_string: str | None = None, local_root: Path | None = None):
        self.connection_string = connection_string or os.getenv("AZURE_STORAGE_CONNECTION_STRING")
        self.local_root = Path(local_root or os.getenv("NETGUARD_LOCAL_STORAGE", ROOT / "storage_local"))
        self._client = None
        if self.connection_string:
            from azure.storage.blob import BlobServiceClient

            self._client = BlobServiceClient.from_connection_string(self.connection_string)

    @property
    def backend(self) -> str:
        return "azure-blob" if self._client else "local"

    # ---- helpers -------------------------------------------------------
    def _container(self, name: str):
        c = self._client.get_container_client(name)
        if not c.exists():
            c.create_container()
        return c

    def _local(self, container: str, blob: str) -> Path:
        return self.local_root / container / blob

    # ---- API -------------------------------------------------------------
    def upload(self, container: str, blob: str, file: Path) -> None:
        if self._client:
            with open(file, "rb") as fh:
                self._container(container).upload_blob(blob, fh, overwrite=True)
        else:
            dst = self._local(container, blob)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, dst)

    def download(self, container: str, blob: str, file: Path) -> bool:
        Path(file).parent.mkdir(parents=True, exist_ok=True)
        if self._client:
            bc = self._container(container).get_blob_client(blob)
            if not bc.exists():
                return False
            with open(file, "wb") as fh:
                fh.write(bc.download_blob().readall())
            return True
        src = self._local(container, blob)
        if not src.exists():
            return False
        shutil.copyfile(src, file)
        return True

    def exists(self, container: str, blob: str) -> bool:
        if self._client:
            return self._container(container).get_blob_client(blob).exists()
        return self._local(container, blob).exists()

    def list(self, container: str, prefix: str = "") -> list[str]:
        if self._client:
            return sorted(b.name for b in self._container(container).list_blobs(name_starts_with=prefix))
        base = self.local_root / container
        if not base.exists():
            return []
        names = [p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file()]
        return sorted(n for n in names if n.startswith(prefix))

    def upload_dir(self, container: str, prefix: str, directory: Path) -> None:
        for p in Path(directory).rglob("*"):
            if p.is_file():
                self.upload(container, f"{prefix}/{p.relative_to(directory).as_posix()}", p)

    def download_prefix(self, container: str, prefix: str, directory: Path) -> int:
        n = 0
        for name in self.list(container, prefix + "/"):
            rel = name[len(prefix) + 1:]
            if self.download(container, name, Path(directory) / rel):
                n += 1
        return n
