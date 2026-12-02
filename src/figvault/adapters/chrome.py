"""Headless Chrome adapter: SVG to PNG.

Rendering the preview with a different engine than the one that produced the SVG
is deliberate: it catches SVG that only *looks* right inside LibreOffice.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from ..application.ports import RasterResult
from ..domain.errors import RenderError
from .locate import find_chrome, temp_root
from .process import run
from .svg_tidy import intrinsic_size, viewbox_aspect

DEFAULT_TIMEOUT = 120
MAX_SCALE = 4.0


class ChromeRasterizer:
    """Rasterise SVG files with headless Chrome."""

    def __init__(self, executable: str | None = None, timeout: int = DEFAULT_TIMEOUT) -> None:
        self._executable = executable
        self._timeout = timeout

    @property
    def executable(self) -> str:
        if self._executable is None:
            self._executable = find_chrome()
        return self._executable

    def plan(self, svg_text: str, width: int) -> tuple[int, int, float]:
        """Work out the window size and scale factor for a target width.

        An SVG that declares ``width="420px"`` is drawn at that size, not
        stretched to the window, so the window must match the artwork and the
        supersampling has to come from the device scale factor.
        """
        intrinsic = intrinsic_size(svg_text)
        if intrinsic is None:
            aspect = max(viewbox_aspect(svg_text), 1e-6)
            window_w = width
            window_h = max(1, round(window_w / aspect))
            return window_w, window_h, 1.0

        base_w, base_h = intrinsic
        scale = min(MAX_SCALE, max(1.0, width / base_w))
        window_w = max(1, round(base_w))
        window_h = max(1, round(base_h))
        return window_w, window_h, round(scale, 2)

    def command(
        self, svg: Path, destination: Path, window: tuple[int, int], scale: float, profile: str
    ) -> list[str]:
        """Build the Chrome command line (kept separate so it can be asserted)."""
        width, height = window
        return [
            self.executable,
            # The new headless mode can hang on some macOS builds and a single
            # screenshot of a local file needs nothing from it.
            "--headless",
            "--disable-gpu",
            "--disable-extensions",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={profile}",
            "--default-background-color=00000000",
            f"--force-device-scale-factor={scale}",
            f"--window-size={width},{height}",
            f"--screenshot={destination}",
            svg.resolve().as_uri(),
        ]

    def to_png(self, svg: Path, destination: Path, width: int = 900) -> RasterResult:
        """Render ``svg`` to a transparent PNG roughly ``width`` pixels wide."""
        if not svg.exists():
            raise RenderError(f"svg missing: {svg}")
        text = svg.read_text(encoding="utf-8")
        window_w, window_h, scale = self.plan(text, width)
        destination.parent.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory(dir=temp_root(), prefix="chrome-") as profile:
            completed = run(
                self.command(svg, destination, (window_w, window_h), scale, profile),
                timeout=self._timeout,
                label=f"Chrome ({svg.name})",
            )
        if not destination.exists():
            raise RenderError(
                f"Chrome produced no screenshot for {svg.name}: {completed.output[:300]}"
            )
        return RasterResult(
            path=destination,
            width=round(window_w * scale),
            height=round(window_h * scale),
        )