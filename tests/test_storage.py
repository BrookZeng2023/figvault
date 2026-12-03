"""Storage limits: no path escape, no half-written files."""

from __future__ import annotations

import pytest

from figvault.adapters.fs_writer import FileSystemAssetWriter
from figvault.domain.errors import InvalidAsset


def test_writes_every_file(tmp_path):
    writer = FileSystemAssetWriter(tmp_path)
    target = writer.write("main-001_c01", {"asset.json": b"{}", "canonical.svg": b"<svg/>"})
    assert target == tmp_path / "main-001_c01"
    assert sorted(p.name for p in target.iterdir()) == ["asset.json", "canonical.svg"]


def test_manifest_is_required(tmp_path):
    writer = FileSystemAssetWriter(tmp_path)
    with pytest.raises(InvalidAsset):
        writer.write("a", {"canonical.svg": b"<svg/>"})


def test_identifier_cannot_escape_the_vault(tmp_path):
    writer = FileSystemAssetWriter(tmp_path)
    for bad in ("../etc", "a/b", ".hidden"):
        with pytest.raises(InvalidAsset):
            writer.write(bad, {"asset.json": b"{}"})


def test_filename_cannot_escape_the_asset(tmp_path):
    writer = FileSystemAssetWriter(tmp_path)
    with pytest.raises(InvalidAsset):
        writer.write("a", {"asset.json": b"{}", "../x.svg": b""})


def test_existing_asset_is_kept_and_reported_as_skipped(tmp_path):
    """Keeping existing work is a skip, not a failure — otherwise resume runs die."""
    FileSystemAssetWriter(tmp_path).write("a", {"asset.json": b'{"v":1}'})
    guarded = FileSystemAssetWriter(tmp_path, overwrite=False)
    assert guarded.write("a", {"asset.json": b'{"v":2}'}) is None
    assert (tmp_path / "a" / "asset.json").read_bytes() == b'{"v":1}'


def test_overwrite_leaves_no_partial_files(tmp_path):
    writer = FileSystemAssetWriter(tmp_path)
    writer.write("a", {"asset.json": b'{"v":1}'})
    writer.write("a", {"asset.json": b'{"v":2}'})
    assert (tmp_path / "a" / "asset.json").read_bytes() == b'{"v":2}'
    assert not list((tmp_path / "a").glob("*.part"))