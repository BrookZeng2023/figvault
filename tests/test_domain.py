"""Domain behaviour: identifiers, licences and the JSON-LD manifest."""

from __future__ import annotations

import pytest

from figvault.domain.asset import Asset, Derivative, DerivativeKind, Geometry, Provenance
from figvault.domain.errors import InvalidAsset
from figvault.domain.license import CC0, PROPRIETARY, resolve_license
from figvault.domain.manifest import asset_document


def make_asset(**overrides) -> Asset:
    defaults = {
        "identifier": "main-003_c01",
        "name": "烧杯",
        "geometry": Geometry(21750, 23390),
        "provenance": Provenance(deck="main", slide=3, source_sha256="abc"),
        "license": CC0,
        "derivatives": (
            Derivative(DerivativeKind.SVG, "canonical.svg", "image/svg+xml", 120),
            Derivative(DerivativeKind.PNG, "preview.png", "image/png", 340),
        ),
    }
    defaults.update(overrides)
    return Asset(**defaults)


def test_primary_derivative_is_the_svg():
    assert make_asset().primary.filename == "canonical.svg"


def test_total_bytes_sums_derivatives():
    assert make_asset().total_bytes == 460


def test_identifier_rejects_path_separators():
    with pytest.raises(InvalidAsset):
        make_asset(identifier="main/003")


def test_asset_needs_a_derivative():
    with pytest.raises(InvalidAsset):
        make_asset(derivatives=())


def test_geometry_must_be_positive():
    with pytest.raises(InvalidAsset):
        Geometry(0, 10)


def test_unknown_licence_is_conservative():
    assert resolve_license("WTFPL") is PROPRIETARY
    assert resolve_license(None) is PROPRIETARY


def test_known_licence_resolves():
    assert resolve_license("cc0-1.0") is CC0


def test_manifest_carries_licence_and_provenance():
    document = asset_document(make_asset())
    assert document["identifier"] == "main-003_c01"
    assert document["contentUrl"] == "canonical.svg"
    assert document["fv:licenseId"] == "CC0-1.0"
    assert document["provenance"]["slide"] == 3
    assert document["geometry"]["aspectRatio"] == pytest.approx(21750 / 23390, rel=1e-5)
    assert len(document["encoding"]) == 2


def test_manifest_marks_the_canonical_file():
    roles = {d["name"]: d.get("fv:role") for d in asset_document(make_asset())["encoding"]}
    assert roles["canonical.svg"] == "canonical"
    assert roles["preview.png"] is None