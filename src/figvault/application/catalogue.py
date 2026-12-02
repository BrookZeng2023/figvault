"""Use case: collect asset manifests into one vault catalogue."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from ..domain.manifest import collection_document


@dataclass(frozen=True, slots=True)
class CatalogueEntry:
    """A manifest read back from disk."""

    identifier: str
    document: dict[str, object]


def read_manifests(root: Path, filename: str = "asset.json") -> list[CatalogueEntry]:
    """Read every ``asset.json`` below ``root``, sorted by identifier."""
    entries: list[CatalogueEntry] = []
    for path in sorted(root.rglob(filename)):
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:  # a broken manifest must not stop the build
            raise ValueError(f"{path} is not valid JSON: {exc}") from exc
        identifier = str(document.get("identifier") or path.parent.name)
        entries.append(CatalogueEntry(identifier=identifier, document=document))
    entries.sort(key=lambda entry: entry.identifier)
    return entries


def build_catalogue(
    root: Path,
    *,
    title: str,
    description: str = "",
    source: dict[str, object] | None = None,
) -> dict[str, object]:
    """Build the JSON-LD gallery document for a vault on disk."""
    entries = read_manifests(root)
    return collection_document(
        title=title,
        description=description,
        assets=[entry.document for entry in entries],
        source=source,
    )


def write_catalogue(document: dict[str, object], destination: Path) -> Path:
    """Write the gallery document next to the assets."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return destination


def statistics(document: dict[str, object]) -> dict[str, object]:
    """Small summary used by the CLI and by CI logs."""
    items = document.get("itemListElement") or []
    categories: dict[str, int] = {}
    for item in items:
        if isinstance(item, dict):
            key = str(item.get("category") or "uncategorised")
            categories[key] = categories.get(key, 0) + 1
    return {
        "assets": len(items),
        "categories": dict(sorted(categories.items(), key=lambda kv: -kv[1])),
    }