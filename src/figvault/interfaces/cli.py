"""Command line interface for figvault."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from ..adapters.chrome import ChromeRasterizer
from ..adapters.fs_writer import FileSystemAssetWriter
from ..adapters.libreoffice import LibreOfficeExporter
from ..adapters.locate import find_chrome, find_pdftocairo, find_soffice
from ..adapters.ooxml import PptxDeckReader
from ..adapters.pixels import PillowComparator
from ..adapters.poppler import LibreOfficePdfVector, PdfToSvg
from ..adapters.svg_tidy import tidy_svg
from ..application.catalogue import build_catalogue, statistics, write_catalogue
from ..application.export import AssetRequest, build_asset, publish
from ..application.verify import summarise, verify_rendering
from ..domain.errors import FigvaultError
from ..domain.license import resolve_license


def _repo_root() -> Path:
    """Directory that holds the pyproject, for the self-check command."""
    return Path(__file__).resolve().parents[3]


def _assets(source: Path) -> list[Path]:
    files = sorted(source.glob("*.pptx"))
    if not files:
        raise FigvaultError(f"no .pptx files in {source}")
    return files


def cmd_export(args: argparse.Namespace) -> int:
    """Export every single-page deck in a directory as an asset."""
    source_dir = Path(args.source).expanduser()
    out_dir = Path(args.out).expanduser()
    writer = FileSystemAssetWriter(out_dir, overwrite=not args.skip_existing)
    reader = PptxDeckReader()
    exporter = LibreOfficePdfVector(LibreOfficeExporter(), PdfToSvg())
    rasterizer = ChromeRasterizer()
    license_ = resolve_license(args.license)

    files = _assets(source_dir)
    if args.limit:
        files = files[: args.limit]

    failures = 0
    skipped = 0
    for index, source in enumerate(files, start=1):
        request = AssetRequest(
            identifier=source.stem,
            source=source,
            name=args.name_prefix + source.stem if args.name_prefix else source.stem,
            deck=args.deck,
            slide=_slide_number(source.stem, index),
            category=args.category,
            license=license_,
            preview_width=args.preview_width,
        )
        try:
            asset, payload = build_asset(
                request, reader=reader, exporter=exporter, tidier=_Tidy(),
                rasterizer=rasterizer,
            )
            if publish(asset, payload, writer) is None:
                skipped += 1
                print(f"[{index}/{len(files)}] {asset.identifier}: already present, skipped",
                      file=sys.stderr)
                continue
            print(f"[{index}/{len(files)}] {asset.identifier} "
                  f"({asset.primary.filename}, text_live={asset.text_is_live})",
                  file=sys.stderr)
        except FigvaultError as exc:
            failures += 1
            print(f"[{index}/{len(files)}] {source.stem}: {exc}", file=sys.stderr)
    print(json.dumps(
        {"exported": len(files) - failures - skipped, "skipped": skipped, "failed": failures},
        ensure_ascii=False,
    ))
    return 1 if failures else 0


def cmd_catalogue(args: argparse.Namespace) -> int:
    """Collect asset manifests into one gallery document."""
    root = Path(args.root).expanduser()
    document = build_catalogue(root, title=args.title, description=args.description)
    destination = write_catalogue(document, Path(args.out).expanduser())
    print(json.dumps({"written": str(destination), **statistics(document)}, ensure_ascii=False))
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    """Check rendered previews against reference rasters."""
    vault = Path(args.root).expanduser()
    pairs = _verification_pairs(vault, Path(args.reference).expanduser() if args.reference else None)
    comparator = PillowComparator()
    verdicts = [
        verify_rendering(
            identifier, reference=reference, candidate=preview,
            comparator=comparator, threshold=args.threshold,
        )
        for identifier, reference, preview in pairs
    ]
    report = summarise(verdicts)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["failed"] == 0 else 1


def _slide_number(stem: str, fallback: int) -> int:
    """Read the page number out of a snippet name such as ``main-003_c01``.

    Falls back to the position in the batch, which is all a plain file name
    offers. The identifier is authoritative because it survives re-batching.
    """
    match = re.search(r"-(\d+)(?:_c\d+)?$", stem)
    return int(match.group(1)) if match else fallback


def _verification_pairs(vault: Path, reference_root: Path | None):
    for manifest in sorted(vault.rglob("asset.json")):
        asset_dir = manifest.parent
        preview = asset_dir / "preview.png"
        if not preview.exists():
            continue
        if reference_root is not None:
            reference = reference_root / f"{asset_dir.name}.png"
        else:
            reference = preview
        if reference.exists():
            yield asset_dir.name, reference, preview


def cmd_doctor(_: argparse.Namespace) -> int:
    """Report which external renderers are available."""
    report: dict[str, str] = {}
    finders = (("soffice", find_soffice), ("pdftocairo", find_pdftocairo),
               ("chrome", find_chrome))
    for label, finder in finders:
        try:
            report[label] = finder()
        except FigvaultError as exc:
            report[label] = f"MISSING ({exc})"
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if all(not v.startswith("MISSING") for v in report.values()) else 1


class _Tidy:
    """Adapter binding :func:`tidy_svg` to the ``SvgTidier`` port."""

    def tidy(self, raw: str) -> str:
        return tidy_svg(raw)


def build_parser() -> argparse.ArgumentParser:
    """Construct the argument parser."""
    parser = argparse.ArgumentParser(prog="figvault", description=__doc__)
    parser.add_argument("--version", action="store_true", help="print the version and exit")
    sub = parser.add_subparsers(dest="command", required=False)

    export = sub.add_parser("export", help="export single-page decks as assets")
    export.add_argument("--source", required=True, help="directory of single-page .pptx files")
    export.add_argument("--out", required=True, help="vault directory to write")
    export.add_argument("--deck", default="", help="deck identifier recorded in provenance")
    export.add_argument("--category", default="uncategorised")
    export.add_argument("--license", default=None, help="SPDX id, e.g. CC0-1.0 or CC-BY-4.0")
    export.add_argument("--name-prefix", default="")
    export.add_argument("--preview-width", type=int, default=900)
    export.add_argument("--limit", type=int, default=0)
    export.add_argument("--skip-existing", action="store_true")
    export.set_defaults(func=cmd_export)

    catalogue = sub.add_parser("catalogue", help="build the vault gallery document")
    catalogue.add_argument("--root", required=True)
    catalogue.add_argument("--out", required=True)
    catalogue.add_argument("--title", default="figvault")
    catalogue.add_argument("--description", default="")
    catalogue.set_defaults(func=cmd_catalogue)

    verify = sub.add_parser("verify", help="compare previews against references")
    verify.add_argument("--root", required=True)
    verify.add_argument("--reference", default=None)
    verify.add_argument("--threshold", type=float, default=0.02)
    verify.set_defaults(func=cmd_verify)

    doctor = sub.add_parser("doctor", help="report available renderers")
    doctor.set_defaults(func=cmd_doctor)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "version", False):
        from .. import __version__

        print(__version__)
        return 0
    if not getattr(args, "command", None):
        parser.print_help()
        return 2
    try:
        return int(args.func(args))
    except FigvaultError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())