"""Use case: check that the canonical SVG still matches the source artwork."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .ports import ImageComparator


@dataclass(frozen=True, slots=True)
class Verdict:
    """Outcome of comparing a rendered SVG against a reference raster.

    Attributes:
        identifier: Asset being checked.
        difference: Share of pixels that differ beyond the tolerance (0..1).
        threshold: Largest difference still considered a pass.
    """

    identifier: str
    difference: float
    threshold: float

    @property
    def passed(self) -> bool:
        return self.difference <= self.threshold

    @property
    def percent(self) -> float:
        return round(self.difference * 100, 3)


def verify_rendering(
    identifier: str,
    *,
    reference: Path,
    candidate: Path,
    comparator: ImageComparator,
    threshold: float = 0.02,
    tolerance: int = 24,
) -> Verdict:
    """Compare ``candidate`` with ``reference`` and return a verdict.

    A two percent budget absorbs antialiasing and font-hinting differences
    between two different renderers; anything above that is a real change.
    """
    if not reference.exists():
        raise FileNotFoundError(f"reference raster missing: {reference}")
    if not candidate.exists():
        raise FileNotFoundError(f"candidate raster missing: {candidate}")
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be within 0..1")

    difference = comparator.difference_ratio(reference, candidate, tolerance=tolerance)
    return Verdict(identifier=identifier, difference=difference, threshold=threshold)


def summarise(verdicts: list[Verdict]) -> dict[str, object]:
    """Aggregate verdicts for reporting."""
    if not verdicts:
        return {"checked": 0, "passed": 0, "failed": 0, "worst": None}
    failed = [v for v in verdicts if not v.passed]
    worst = max(verdicts, key=lambda v: v.difference)
    return {
        "checked": len(verdicts),
        "passed": len(verdicts) - len(failed),
        "failed": len(failed),
        "worst": {"identifier": worst.identifier, "percent": worst.percent},
        "failures": [{"identifier": v.identifier, "percent": v.percent} for v in failed],
    }