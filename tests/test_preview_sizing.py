"""Preview sizing: an SVG that declares its size must not be stretched."""

from __future__ import annotations

import pytest

from figvault.adapters.chrome import ChromeRasterizer

DECLARED = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 11110 11110" '
    'width="419.91px" height="419.91px"><rect width="1" height="1"/></svg>'
)
RELATIVE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10000 5000">'
    '<rect width="1" height="1"/></svg>'
)


@pytest.fixture()
def rasterizer() -> ChromeRasterizer:
    return ChromeRasterizer(executable="/bin/true")


def test_declared_size_sets_the_window(rasterizer):
    window_w, window_h, _ = rasterizer.plan(DECLARED, width=900)
    assert (window_w, window_h) == (420, 420)


def test_declared_size_supersamples_instead_of_stretching(rasterizer):
    _, _, scale = rasterizer.plan(DECLARED, width=900)
    assert scale == pytest.approx(2.14, abs=0.01)


def test_scale_is_capped(rasterizer):
    _, _, scale = rasterizer.plan(DECLARED, width=9000)
    assert scale == pytest.approx(4.0)


def test_small_targets_never_shrink(rasterizer):
    _, _, scale = rasterizer.plan(DECLARED, width=100)
    assert scale == 1.0


def test_relative_size_falls_back_to_the_window(rasterizer):
    window_w, window_h, scale = rasterizer.plan(RELATIVE, width=900)
    assert (window_w, window_h) == (900, 450)
    assert scale == 1.0


def test_command_carries_window_and_scale(rasterizer, tmp_path):
    svg = tmp_path / "a.svg"
    svg.write_text(DECLARED, encoding="utf-8")
    argv = rasterizer.command(svg, tmp_path / "out.png", (420, 420), 2.14, "/tmp/profile")
    assert "--force-device-scale-factor=2.14" in argv
    assert "--window-size=420,420" in argv
    assert "--headless=new" not in argv