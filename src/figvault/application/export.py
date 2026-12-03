"""Use case: turn one deck page into a published asset directory."""

from __future__ import annotations

import hashlib
import json
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .. import __version__
from ..domain.asset import Asset, Derivative, DerivativeKind, Geometry, Provenance
from ..domain.errors import UnsupportedSource
from ..domain.license import License
from ..domain.manifest import asset_document
from .ports import AssetWriter, DeckReader, SvgRasterizer, SvgTidier, VectorExporter

SVG_MEDIA_TYPE = "image/svg+xml"
PNG_MEDIA_TYPE = "image/png"
PPTX_MEDIA_TYPE = (
    "application/vnd.openxmlformats-officedocument.presentationml.presentation"
)


@dataclass(frozen=True, slots=True)
class AssetRequest:
    """Everything needed to build a single asset.

    Attributes:
        identifier: Stable id for the produced asset.
        source: Single-page pptx to export.
        name: Human label.
        category: Browsing bucket.
        keywords: Extra search terms.
        deck: Deck identifier recorded in provenance.
        slide: Page number inside the deck.
        license: Licence the asset is published under.
        preview_width: Target width of the PNG preview in pixels.
    """

    identifier: str
    source: Path
    name: str
    deck: str
    slide: int
    category: str = "uncategorised"
    keywords: tuple[str, ...] = ()
    license: License | None = None
    preview_width: int = 900


def _digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _manifest_bytes(asset: Asset) -> bytes:
    return json.dumps(asset_document(asset), ensure_ascii=False, indent=2).encode("utf-8")


def _files_with_sizes(files: dict[str, bytes]) -> dict[str, bytes]:
    if "canonical.svg" not in files:
        raise UnsupportedSource("export produced no canonical.svg")
    return files


def _render_page(
    request: AssetRequest,
    exporter: VectorExporter,
    tidier: SvgTidier,
    rasterizer: SvgRasterizer,
) -> dict[str, bytes]:
    """Render one page into the files that make up the asset."""
    with tempfile.TemporaryDirectory(prefix="figvault-") as workspace:
        raw_svg = Path(workspace) / "raw.svg"
        exporter.to_svg(request.source, raw_svg)
        canonical = tidier.tidy(raw_svg.read_text(encoding="utf-8"))

        svg_path = Path(workspace) / "canonical.svg"
        svg_path.write_text(canonical, encoding="utf-8")
        png_path = Path(workspace) / "preview.png"
        rasterizer.to_png(svg_path, png_path, width=request.preview_width)

        return {
            "canonical.svg": canonical.encode("utf-8"),
            "preview.png": png_path.read_bytes(),
            "source.pptx": request.source.read_bytes(),
        }


def _derivatives(files: dict[str, bytes]) -> tuple[Derivative, ...]:
    """Describe the rendered files, with their sizes."""
    return (
        Derivative(DerivativeKind.SVG, "canonical.svg", SVG_MEDIA_TYPE, len(files["canonical.svg"])),
        Derivative(DerivativeKind.PNG, "preview.png", PNG_MEDIA_TYPE, len(files["preview.png"])),
        Derivative(DerivativeKind.PPTX, "source.pptx", PPTX_MEDIA_TYPE, len(files["source.pptx"])),
    )


def build_asset(
    request: AssetRequest,
    *,
    reader: DeckReader,
    exporter: VectorExporter,
    tidier: SvgTidier,
    rasterizer: SvgRasterizer,
) -> tuple[Asset, dict[str, bytes]]:
    """Export one deck page and return the asset plus the bytes to persist."""
    info = reader.describe(request.source)
    if info.slide_count != 1:
        raise UnsupportedSource(
            f"{request.source.name} has {info.slide_count} pages; export single-page snippets"
        )

    files = _files_with_sizes(_render_page(request, exporter, tidier, rasterizer))
    asset = Asset(
        identifier=request.identifier,
        name=request.name,
        geometry=Geometry(info.width_emu, info.height_emu),
        provenance=Provenance(
            deck=request.deck,
            slide=request.slide,
            source_sha256=_digest(request.source),
            tool=f"figvault {__version__}",
        ),
        license=request.license or _default_license(),
        category=request.category,
        keywords=request.keywords,
        derivatives=_derivatives(files),
        text_is_live="<text" in files["canonical.svg"].decode("utf-8", "ignore"),
    )
    files["asset.json"] = _manifest_bytes(asset)
    return asset, files


def _default_license() -> License:
    from ..domain.license import PROPRIETARY

    return PROPRIETARY


def publish(asset: Asset, files: dict[str, bytes], writer: AssetWriter) -> Path | None:
    """Persist an asset produced by :func:`build_asset`.

    Returns ``None`` when the asset was left alone because it already existed.
    """
    return writer.write(asset.identifier, files)