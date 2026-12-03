"""Ports: the interfaces the application needs from the outside world.

The application layer talks only to these protocols, so LibreOffice, headless
Chrome or the filesystem can be swapped without touching use-case code.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True, slots=True)
class DeckInfo:
    """What we can learn about a single-slide package before rendering."""

    slide_count: int
    width_emu: int
    height_emu: int
    shape_count: int
    picture_count: int
    text: str = ""


@dataclass(frozen=True, slots=True)
class RasterResult:
    """Result of rasterising a vector file."""

    path: Path
    width: int
    height: int


class DeckReader(Protocol):
    """Reads structural facts out of a pptx without rendering it."""

    def describe(self, source: Path) -> DeckInfo:
        """Return size and shape statistics for ``source``."""


class VectorExporter(Protocol):
    """Turns a deck page into vector output."""

    def to_svg(self, source: Path, destination: Path) -> None:
        """Write an SVG rendering of ``source`` to ``destination``."""


class SvgTidier(Protocol):
    """Rewrites renderer-specific SVG into portable SVG."""

    def tidy(self, raw: str) -> str:
        """Return normalised SVG text."""


class SvgRasterizer(Protocol):
    """Rasterises SVG for previews and fidelity checks."""

    def to_png(self, svg: Path, destination: Path, width: int = 900) -> RasterResult:
        """Render ``svg`` to ``destination`` at approximately ``width`` pixels."""


class AssetWriter(Protocol):
    """Persists an asset directory."""

    def write(self, asset_id: str, files: Mapping[str, bytes]) -> Path | None:
        """Write ``files`` (name -> bytes) under the asset directory.

        Returns ``None`` when the writer keeps existing assets and this one was
        already there; callers report that as skipped, not as a failure.
        """


class ImageComparator(Protocol):
    """Compares two rasters."""

    def difference_ratio(
        self, left: Path, right: Path, tolerance: int = 24
    ) -> float:
        """Return the share of pixels differing by more than ``tolerance``."""