"""The export use case, exercised through its ports with fakes."""

from __future__ import annotations

import json

import pytest

from figvault.application.export import AssetRequest, build_asset, publish
from figvault.application.ports import DeckInfo, RasterResult
from figvault.domain.errors import UnsupportedSource
from figvault.domain.license import CC0

SVG_WITH_TEXT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50">'
    '<text x="1" y="1">hi</text></svg>'
)


class FakeReader:
    def __init__(self, slides: int = 1) -> None:
        self.slides = slides

    def describe(self, source):
        return DeckInfo(self.slides, 21750, 23390, 5, 0, "hi")


class FakeExporter:
    def __init__(self, payload: str = SVG_WITH_TEXT) -> None:
        self.payload = payload

    def to_svg(self, source, destination):
        destination.write_text(self.payload, encoding="utf-8")


class FakeTidier:
    def tidy(self, raw: str) -> str:
        return raw


class FakeRasterizer:
    def to_png(self, svg, destination, width: int = 900):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(b"\x89PNG\r\n\x1a\n")
        return RasterResult(destination, width, width // 2)


class FakeWriter:
    def __init__(self) -> None:
        self.written: dict[str, dict[str, bytes]] = {}

    def write(self, asset_id, files):
        self.written[asset_id] = dict(files)
        return None


@pytest.fixture()
def page(tmp_path):
    path = tmp_path / "main-003_c01.pptx"
    path.write_bytes(b"fake-pptx")
    return path


def request(page, **overrides) -> AssetRequest:
    params = {
        "identifier": "main-003_c01",
        "source": page,
        "name": "烧杯",
        "deck": "main",
        "slide": 3,
        "license": CC0,
    }
    params.update(overrides)
    return AssetRequest(**params)


def build(page, **overrides):
    return build_asset(
        request(page, **overrides),
        reader=FakeReader(),
        exporter=FakeExporter(),
        tidier=FakeTidier(),
        rasterizer=FakeRasterizer(),
    )


def test_asset_carries_every_derivative(page):
    asset, files = build(page)
    assert set(files) == {"canonical.svg", "preview.png", "source.pptx", "asset.json"}
    assert {d.filename for d in asset.derivatives} == {"canonical.svg", "preview.png", "source.pptx"}


def test_derivative_sizes_match_the_payload(page):
    asset, files = build(page)
    sizes = {d.filename: d.bytes_ for d in asset.derivatives}
    assert sizes["canonical.svg"] == len(files["canonical.svg"])


def test_manifest_is_written_into_the_payload(page):
    asset, files = build(page)
    document = json.loads(files["asset.json"])
    assert document["identifier"] == asset.identifier
    assert document["fv:licenseId"] == "CC0-1.0"


def test_live_text_is_detected(page):
    asset, _ = build(page)
    assert asset.text_is_live is True


def test_outlined_text_is_reported_as_such(page):
    outlined = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><path d="M0 0"/></svg>'
    asset, _ = build_asset(
        request(page),
        reader=FakeReader(),
        exporter=FakeExporter(outlined),
        tidier=FakeTidier(),
        rasterizer=FakeRasterizer(),
    )
    assert asset.text_is_live is False


def test_multi_page_deck_is_refused(page):
    with pytest.raises(UnsupportedSource):
        build_asset(
            request(page),
            reader=FakeReader(slides=410),
            exporter=FakeExporter(),
            tidier=FakeTidier(),
            rasterizer=FakeRasterizer(),
        )


def test_publish_hands_files_to_the_writer(page):
    asset, files = build(page)
    writer = FakeWriter()
    publish(asset, files, writer)
    assert set(writer.written[asset.identifier]) == set(files)

def test_page_number_comes_from_the_snippet_name():
    """Re-batching must not renumber what the asset claims about itself."""
    from figvault.interfaces.cli import _slide_number

    assert _slide_number("main-003_c01", fallback=99) == 3
    assert _slide_number("toc33-041", fallback=99) == 41
    assert _slide_number("upd-7_c2", fallback=99) == 7


def test_unnumbered_name_falls_back_to_position():
    from figvault.interfaces.cli import _slide_number

    assert _slide_number("furnace", fallback=7) == 7
