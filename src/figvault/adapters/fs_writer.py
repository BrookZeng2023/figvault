"""Filesystem storage for assets."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

from ..domain.errors import InvalidAsset

MANIFEST_NAME = "asset.json"


class FileSystemAssetWriter:
    """Write one directory per asset under a vault root."""

    def __init__(self, root: Path, overwrite: bool = True) -> None:
        self._root = root
        self._overwrite = overwrite

    @property
    def root(self) -> Path:
        return self._root

    def _target(self, asset_id: str) -> Path:
        if "/" in asset_id or "\\" in asset_id or asset_id.startswith("."):
            raise InvalidAsset(f"unsafe asset id: {asset_id!r}")
        return self._root / asset_id

    def write(self, asset_id: str, files: Mapping[str, bytes]) -> Path | None:
        """Write ``files`` into the asset directory and return it.

        Returns ``None`` when the asset is already present and this writer is not
        allowed to overwrite it. Rewriting is the destructive choice, so it stays
        opt-in, but being told to keep existing work is not an error.
        """
        if MANIFEST_NAME not in files:
            raise InvalidAsset("asset files must include asset.json")
        target = self._target(asset_id)
        if target.exists() and not self._overwrite:
            return None

        target.mkdir(parents=True, exist_ok=True)
        for name, payload in files.items():
            if "/" in name or "\\" in name or name.startswith("."):
                raise InvalidAsset(f"unsafe filename in asset {asset_id}: {name!r}")
            destination = target / name
            temporary = destination.with_suffix(destination.suffix + ".part")
            temporary.write_bytes(payload)
            os.replace(temporary, destination)
        return target