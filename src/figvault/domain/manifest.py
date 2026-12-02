"""Render an :class:`Asset` as JSON-LD.

The manifest is the contract with everything downstream (search, a website, a
publishing pipeline), so it is generated in one place and never hand-edited.
"""

from __future__ import annotations

from typing import Any

from .asset import Asset, Derivative

CONTEXT = {
    "@vocab": "https://schema.org/",
    "fv": "https://figvault.dev/schema/",
    "identifier": "identifier",
    "derivatives": "fv:derivatives",
    "geometry": "fv:geometry",
    "provenance": "fv:provenance",
}


def derivative_document(derivative: Derivative) -> dict[str, Any]:
    """Describe one file of an asset."""
    doc: dict[str, Any] = {
        "@type": "MediaObject",
        "contentUrl": derivative.filename,
        "encodingFormat": derivative.media_type,
        "name": derivative.filename,
    }
    if derivative.bytes_:
        doc["contentSize"] = derivative.bytes_
    if derivative.is_primary:
        doc["fv:role"] = "canonical"
    return doc


def asset_document(asset: Asset) -> dict[str, Any]:
    """Build the JSON-LD document for a single asset."""
    doc: dict[str, Any] = {
        "@context": CONTEXT,
        "@type": "ImageObject",
        "identifier": asset.identifier,
        "name": asset.name,
        "keywords": list(asset.keywords),
        "category": asset.category,
        "license": asset.license.url,
        "fv:licenseId": asset.license.identifier,
        "fv:attributionRequired": asset.license.attribution_required,
        "fv:textLive": asset.text_is_live,
        "encoding": [derivative_document(d) for d in asset.derivatives],
        "derivatives": [d.filename for d in asset.derivatives],
        "geometry": {
            "width": asset.geometry.width_emu,
            "height": asset.geometry.height_emu,
            "unit": "emu",
            "aspectRatio": round(asset.geometry.aspect_ratio, 6),
        },
        "provenance": {
            "deck": asset.provenance.deck,
            "slide": asset.provenance.slide,
            "sourceSha256": asset.provenance.source_sha256,
            "tool": asset.provenance.tool,
        },
    }
    primary = asset.primary
    doc["contentUrl"] = primary.filename
    doc["encodingFormat"] = primary.media_type
    return doc


def collection_document(
    *,
    title: str,
    description: str = "",
    assets: list[dict[str, Any]],
    source: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the JSON-LD document for a whole vault (an ``ImageGallery``)."""
    doc: dict[str, Any] = {
        "@context": CONTEXT,
        "@type": "ImageGallery",
        "name": title,
        "numberOfItems": len(assets),
        "itemListElement": assets,
    }
    if description:
        doc["description"] = description
    if source:
        doc["fv:source"] = source
    return doc