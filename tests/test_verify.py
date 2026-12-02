"""Fidelity comparison: identical renders pass, real changes fail."""

from __future__ import annotations

import pytest
from PIL import Image

from figvault.adapters.pixels import PillowComparator
from figvault.application.verify import summarise, verify_rendering


def solid(path, colour, size=(64, 64)):
    Image.new("RGB", size, colour).save(path)
    return path


def test_identical_images_differ_by_nothing(tmp_path):
    left = solid(tmp_path / "a.png", (10, 120, 200))
    right = solid(tmp_path / "b.png", (10, 120, 200))
    assert PillowComparator().difference_ratio(left, right) == 0.0


def test_completely_different_images_differ_everywhere(tmp_path):
    left = solid(tmp_path / "a.png", (0, 0, 0))
    right = solid(tmp_path / "b.png", (255, 255, 255))
    assert PillowComparator().difference_ratio(left, right) == pytest.approx(1.0)


def test_small_colour_noise_stays_under_the_tolerance(tmp_path):
    left = solid(tmp_path / "a.png", (100, 100, 100))
    right = solid(tmp_path / "b.png", (110, 110, 110))
    assert PillowComparator().difference_ratio(left, right, tolerance=24) == 0.0


def test_different_sizes_are_aligned_before_comparing(tmp_path):
    left = solid(tmp_path / "a.png", (30, 30, 30), size=(80, 40))
    right = solid(tmp_path / "b.png", (30, 30, 30), size=(64, 32))
    assert PillowComparator().difference_ratio(left, right) == 0.0


def test_verdict_passes_within_threshold(tmp_path):
    left = solid(tmp_path / "a.png", (0, 0, 0))
    right = solid(tmp_path / "b.png", (0, 0, 0))
    verdict = verify_rendering("main-001", reference=left, candidate=right,
                               comparator=PillowComparator(), threshold=0.02)
    assert verdict.passed and verdict.percent == 0.0


def test_verdict_fails_when_the_rendering_changed(tmp_path):
    left = solid(tmp_path / "a.png", (0, 0, 0))
    right = solid(tmp_path / "b.png", (255, 255, 255))
    verdict = verify_rendering("main-002", reference=left, candidate=right,
                               comparator=PillowComparator(), threshold=0.02)
    assert not verdict.passed and verdict.percent == 100.0


def test_missing_reference_is_an_error(tmp_path):
    candidate = solid(tmp_path / "b.png", (0, 0, 0))
    with pytest.raises(FileNotFoundError):
        verify_rendering("x", reference=tmp_path / "missing.png", candidate=candidate,
                         comparator=PillowComparator())


def test_summary_reports_failures_and_the_worst_case(tmp_path):
    good_ref = solid(tmp_path / "a.png", (0, 0, 0))
    same = solid(tmp_path / "b.png", (0, 0, 0))
    worse = solid(tmp_path / "c.png", (255, 255, 255))
    comparator = PillowComparator()
    verdicts = [
        verify_rendering("ok", reference=good_ref, candidate=same, comparator=comparator),
        verify_rendering("bad", reference=good_ref, candidate=worse, comparator=comparator),
    ]
    report = summarise(verdicts)
    assert report["checked"] == 2 and report["failed"] == 1
    assert report["worst"] == {"identifier": "bad", "percent": 100.0}