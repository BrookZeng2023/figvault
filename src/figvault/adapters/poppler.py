"""Poppler adapter: PDF to SVG.

LibreOffice's own SVG export is lossy -- measured on a deck where it silently
dropped two of four switches -- while its PDF export is faithful. So the vector
path runs through PDF and is converted with ``pdftocairo``.

Text arrives as outlines and shaded effects arrive as embedded bitmaps, which is
exactly what the PDF contains. That trades editability for fidelity and font
independence; the editable original travels beside the asset as ``source.pptx``.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from ..domain.errors import RenderError
from .locate import find_pdftocairo, temp_root
from .process import run

DEFAULT_TIMEOUT = 120


class PdfToSvg:
    """Convert a PDF page to SVG with poppler."""

    def __init__(self, executable: str | None = None, timeout: int = DEFAULT_TIMEOUT) -> None:
        self._executable = executable
        self._timeout = timeout

    @property
    def executable(self) -> str:
        if self._executable is None:
            self._executable = find_pdftocairo()
        return self._executable

    def convert(self, pdf: Path, destination: Path) -> None:
        """Write the first page of ``pdf`` as SVG to ``destination``."""
        if not pdf.exists():
            raise RenderError(f"pdf missing: {pdf}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        completed = run(
            [self.executable, "-svg", str(pdf), str(destination)],
            timeout=self._timeout,
            label=f"pdftocairo ({pdf.name})",
        )
        if not completed.ok or not destination.exists():
            raise RenderError(
                f"pdftocairo failed for {pdf.name}: {completed.output[:300]}"
            )


class LibreOfficePdfVector:
    """Export a deck page as SVG via LibreOffice PDF and poppler."""

    def __init__(self, libreoffice, pdf_to_svg: PdfToSvg) -> None:
        self._libreoffice = libreoffice
        self._pdf_to_svg = pdf_to_svg

    def to_svg(self, source: Path, destination: Path) -> None:
        """Render ``source`` to a faithful SVG at ``destination``."""
        with tempfile.TemporaryDirectory(dir=temp_root(), prefix="pdf-") as scratch:
            pdf = self._libreoffice.convert(source, "pdf")
            staged = Path(scratch) / "page.svg"
            self._pdf_to_svg.convert(pdf, staged)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(staged, destination)