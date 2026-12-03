"""Locate external renderer binaries."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from ..domain.errors import MissingDependency

SOFFICE_CANDIDATES = (
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    "/usr/bin/soffice",
    "/usr/bin/libreoffice",
    "/snap/bin/libreoffice",
    "/usr/local/bin/soffice",
)

CHROME_CANDIDATES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/snap/bin/chromium",
)


PDFTOCAIRO_CANDIDATES = (
    "/opt/homebrew/bin/pdftocairo",
    "/usr/local/bin/pdftocairo",
    "/usr/bin/pdftocairo",
)


def _first_env(*names: str) -> str | None:
    for name in names:
        value = os.environ.get(name)
        if value and Path(value).exists():
            return value
    return None


def find_soffice() -> str:
    """Return the LibreOffice executable path.

    Raises:
        MissingDependency: when no executable can be found.
    """
    override = _first_env("FIGVAULT_SOFFICE", "SOFFICE_BIN")
    if override:
        return override
    for candidate in SOFFICE_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    found = shutil.which("soffice") or shutil.which("libreoffice")
    if found:
        return found
    raise MissingDependency(
        "LibreOffice not found; set FIGVAULT_SOFFICE to the soffice executable"
    )


def find_chrome() -> str:
    """Return a headless-capable Chrome/Chromium executable path."""
    override = _first_env("FIGVAULT_CHROME", "CHROME_BIN")
    if override:
        return override
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(name)
        if found:
            return found
    raise MissingDependency(
        "Chrome or Chromium not found; set FIGVAULT_CHROME to the browser executable"
    )


def find_pdftocairo() -> str:
    """Return the poppler ``pdftocairo`` executable path."""
    override = _first_env("FIGVAULT_PDFTOCAIRO", "PDFTOCAIRO_BIN")
    if override:
        return override
    for candidate in PDFTOCAIRO_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    found = shutil.which("pdftocairo")
    if found:
        return found
    raise MissingDependency(
        "pdftocairo (poppler) not found; install poppler or set FIGVAULT_PDFTOCAIRO"
    )


def temp_root() -> Path:
    """Root for scratch directories.

    Honours ``TMPDIR`` (the platform convention) and falls back to the system
    temporary directory.
    """
    base = os.environ.get("TMPDIR") or os.environ.get("TEMP") or "/tmp"
    root = Path(base) / "figvault"
    root.mkdir(parents=True, exist_ok=True)
    return root


def soffice_profile() -> Path:
    """A private LibreOffice profile, scoped to this process.

    LibreOffice takes a single-instance lock per profile, so two concurrent
    conversions sharing one would serialise or fail. Scoping by pid lets a caller
    shard a large vault across processes; the profile is still reused within one
    process, which is where the costly first-run initialisation lands.
    """
    return temp_root() / f"lo-profile-{sys.platform}-{os.getpid()}"