"""LibreOffice adapter: deck page to SVG."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from ..domain.errors import RenderError
from .locate import find_soffice, soffice_profile, temp_root
from .process import run

DEFAULT_TIMEOUT = 180


class LibreOfficeExporter:
    """Convert presentation pages with headless LibreOffice.

    A private user profile is used so parallel runs do not fight over the
    single-instance lock LibreOffice otherwise takes.
    """

    def __init__(self, executable: str | None = None, timeout: int = DEFAULT_TIMEOUT) -> None:
        self._executable = executable
        self._timeout = timeout

    @property
    def executable(self) -> str:
        if self._executable is None:
            self._executable = find_soffice()
        return self._executable

    def command(self, source: Path, target: str, outdir: Path) -> list[str]:
        """Build the LibreOffice command line (kept separate so it can be asserted)."""
        return [
            self.executable,
            f"-env:UserInstallation={soffice_profile().as_uri()}",
            "--headless",
            "--norestore",
            "--convert-to",
            target,
            "--outdir",
            str(outdir),
            str(source),
        ]

    def convert(self, source: Path, target: str) -> Path:
        """Convert ``source`` to ``target`` and return the produced file."""
        if not source.exists():
            raise RenderError(f"input missing: {source}")
        outdir = Path(tempfile.mkdtemp(dir=temp_root(), prefix="convert-"))
        completed = run(
            self.command(source, target, outdir),
            timeout=self._timeout,
            label=f"LibreOffice ({source.name})",
        )
        produced = outdir / f"{source.stem}.{target}"
        if not completed.ok or not produced.exists():
            raise RenderError(
                f"LibreOffice failed for {source.name}: {completed.output[:300]}"
            )
        return produced

    def to_svg(self, source: Path, destination: Path) -> None:
        """Write an SVG rendering of ``source`` to ``destination``."""
        produced = self.convert(source, "svg")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(produced), str(destination))