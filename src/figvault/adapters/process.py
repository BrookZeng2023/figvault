"""Run an external renderer without deadlocking on its output.

Chrome writes a steady stream of diagnostics to stderr. With pipes and no reader,
the child blocks once the pipe buffer fills and never exits -- the classic
``subprocess.run(capture_output=True)`` hang. Output therefore goes to files.
"""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from ..domain.errors import RenderError
from .locate import temp_root

TAIL_CHARS = 400


@dataclass(frozen=True, slots=True)
class Completed:
    """Result of a finished child process."""

    returncode: int
    output: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0


def run(command: list[str], *, timeout: int, label: str) -> Completed:
    """Run ``command``, capturing output in files, and return the result.

    Raises:
        RenderError: when the process times out or cannot be started.
    """
    with tempfile.TemporaryDirectory(dir=temp_root(), prefix="run-") as scratch:
        out_path = Path(scratch) / "stdout.log"
        err_path = Path(scratch) / "stderr.log"
        try:
            with out_path.open("wb") as out, err_path.open("wb") as err:
                completed = subprocess.run(
                    command, stdout=out, stderr=err, timeout=timeout, check=False
                )
        except subprocess.TimeoutExpired as exc:
            raise RenderError(f"{label} timed out after {timeout}s") from exc
        except OSError as exc:
            raise RenderError(f"{label} could not be started: {exc}") from exc
        output = _tail(out_path) + _tail(err_path)
    return Completed(returncode=completed.returncode, output=output.strip())


def _tail(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""
    return text[-TAIL_CHARS:] + "\n" if text else ""