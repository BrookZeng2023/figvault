"""The asset model: what a reusable figure asset is, independent of storage."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .errors import InvalidAsset
from .license import License


class DerivativeKind(str, Enum):
    """A rendering of the same asset in a particular format."""

    SVG = "svg"
    PNG = "png"
    PPTX = "pptx"
    PDF = "pdf"


@dataclass(frozen=True, slots=True)
class Derivative:
    """One file that belongs to an asset.

    Attributes:
        kind: Format of the file.
        filename: Name relative to the asset directory.
        media_type: IANA media type.
        bytes_: Size on disk, filled in after writing.
    """

    kind: DerivativeKind
    filename: str
    media_type: str
    bytes_: int = 0

    def __post_init__(self) -> None:
        if "/" in self.filename or self.filename.startswith("."):
            raise InvalidAsset(f"derivative name must be a plain filename: {self.filename!r}")
        if self.bytes_ < 0:
            raise InvalidAsset("derivative size cannot be negative")

    @property
    def is_primary(self) -> bool:
        """The canonical vector file is the primary derivative."""
        return self.kind is DerivativeKind.SVG


@dataclass(frozen=True, slots=True)
class Geometry:
    """Size of the artwork in slide units (English Metric Units)."""

    width_emu: int
    height_emu: int

    def __post_init__(self) -> None:
        if self.width_emu <= 0 or self.height_emu <= 0:
            raise InvalidAsset("geometry must be positive")

    @property
    def aspect_ratio(self) -> float:
        return self.width_emu / self.height_emu


@dataclass(frozen=True, slots=True)
class Provenance:
    """Where an asset came from, so a user can trace and re-derive it.

    Attributes:
        deck: Identifier of the source deck.
        slide: One-based page number inside that deck.
        source_sha256: Digest of the source deck file.
        tool: Producer string, e.g. ``figvault 0.1.0``.
    """

    deck: str
    slide: int
    source_sha256: str = ""
    tool: str = ""

    def __post_init__(self) -> None:
        if self.slide < 1:
            raise InvalidAsset("slide numbers are one-based")


@dataclass(frozen=True, slots=True)
class Asset:
    """A single reusable figure, ready to be published.

    Attributes:
        identifier: Stable id, unique inside a vault, e.g. ``main-003_c01``.
        name: Human label, ideally in the source language.
        category: Coarse bucket used for browsing.
        keywords: Extra search terms (synonyms, aliases).
        geometry: Artwork size.
        provenance: Where it came from.
        license: Licence the asset is published under.
        derivatives: Files that make up the asset.
        text_is_live: True when text stays editable rather than being outlined.
    """

    identifier: str
    name: str
    geometry: Geometry
    provenance: Provenance
    license: License
    category: str = "uncategorised"
    keywords: tuple[str, ...] = ()
    derivatives: tuple[Derivative, ...] = field(default_factory=tuple)
    text_is_live: bool = True

    def __post_init__(self) -> None:
        if not self.identifier or "/" in self.identifier or " " in self.identifier:
            raise InvalidAsset(f"invalid asset id: {self.identifier!r}")
        if not self.name.strip():
            raise InvalidAsset("asset needs a name")
        if not self.derivatives:
            raise InvalidAsset("asset needs at least one derivative")

    @property
    def primary(self) -> Derivative:
        """The canonical file a consumer should open first."""
        for derivative in self.derivatives:
            if derivative.is_primary:
                return derivative
        return self.derivatives[0]

    @property
    def total_bytes(self) -> int:
        return sum(d.bytes_ for d in self.derivatives)

    def with_derivatives(self, derivatives: tuple[Derivative, ...]) -> Asset:
        """Return a copy carrying a new derivative set."""
        return Asset(
            identifier=self.identifier,
            name=self.name,
            geometry=self.geometry,
            provenance=self.provenance,
            license=self.license,
            category=self.category,
            keywords=self.keywords,
            derivatives=derivatives,
            text_is_live=self.text_is_live,
        )