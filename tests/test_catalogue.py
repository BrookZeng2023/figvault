"""Catalogue building: manifests in, one gallery document out."""

from __future__ import annotations

import json

import pytest

from figvault.application.catalogue import (
    build_catalogue,
    read_manifests,
    statistics,
    write_catalogue,
)


def make_vault(root, entries):
    for identifier, category in entries:
        asset_dir = root / identifier
        asset_dir.mkdir(parents=True)
        (asset_dir / "asset.json").write_text(
            json.dumps({"identifier": identifier, "category": category}), encoding="utf-8"
        )
    return root


def test_manifests_are_read_in_identifier_order(tmp_path):
    vault = make_vault(tmp_path, [("b-1", "x"), ("a-1", "y")])
    assert [entry.identifier for entry in read_manifests(vault)] == ["a-1", "b-1"]


def test_catalogue_counts_items(tmp_path):
    vault = make_vault(tmp_path, [("a-1", "器材"), ("a-2", "器材"), ("a-3", "结构")])
    document = build_catalogue(vault, title="demo")
    assert document["numberOfItems"] == 3
    assert document["@type"] == "ImageGallery"


def test_statistics_group_by_category(tmp_path):
    vault = make_vault(tmp_path, [("a-1", "器材"), ("a-2", "器材"), ("a-3", "结构")])
    report = statistics(build_catalogue(vault, title="demo"))
    assert report["assets"] == 3
    assert report["categories"] == {"器材": 2, "结构": 1}


def test_missing_category_falls_back(tmp_path):
    vault = make_vault(tmp_path, [("a-1", None)])
    report = statistics(build_catalogue(vault, title="demo"))
    assert report["categories"] == {"uncategorised": 1}


def test_broken_manifest_names_the_file(tmp_path):
    vault = make_vault(tmp_path, [("a-1", "x")])
    (vault / "a-1" / "asset.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="not valid JSON"):
        read_manifests(vault)


def test_catalogue_is_written_to_disk(tmp_path):
    vault = make_vault(tmp_path, [("a-1", "x")])
    destination = write_catalogue(build_catalogue(vault, title="demo"), tmp_path / "out.json")
    assert json.loads(destination.read_text(encoding="utf-8"))["numberOfItems"] == 1