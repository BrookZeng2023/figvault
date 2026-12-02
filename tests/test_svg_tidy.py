"""SVG normalisation turns renderer output into portable SVG."""

from __future__ import annotations

import pytest

from figvault.adapters.svg_tidy import tidy_svg, viewbox_aspect

NOISY = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">
<svg version="1.2" viewBox="0 0 10000 5000" xmlns="http://www.w3.org/2000/svg"
     xmlns:ooo="http://xml.openoffice.org/svg/export"
     xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0">
 <defs>
  <g id="meta" ooo:number-of-slides="1"><rect ooo:name="a" width="1" height="1"/></g>
  <font-face font-family="Calibri embedded" units-per-em="2048"/>
 </defs>
 <text font-family="Calibri embedded, sans-serif" font-size="100px">Hi</text>
</svg>
"""


def test_doctype_is_removed():
    assert "<!DOCTYPE" not in tidy_svg(NOISY)


def test_output_keeps_an_xml_declaration():
    assert tidy_svg(NOISY).startswith("<?xml")


def test_empty_font_faces_are_dropped():
    assert "font-face" not in tidy_svg(NOISY)


def test_embedded_suffix_is_stripped_from_font_family():
    assert "embedded" not in tidy_svg(NOISY)
    assert 'font-family="Calibri, sans-serif"' in tidy_svg(NOISY)


def test_private_namespace_attributes_are_preserved():
    """Stripping them made headless Chrome hang; see the module docstring."""
    assert "ooo:number-of-slides" in tidy_svg(NOISY)


def test_physical_size_is_derived_from_viewbox():
    cleaned = tidy_svg(NOISY)
    # 10000 units = 100 mm = 377.95 px at 96 dpi
    assert 'width="377.95px"' in cleaned
    assert 'height="188.98px"' in cleaned


def test_aspect_ratio_comes_from_the_viewbox():
    assert viewbox_aspect(NOISY) == pytest.approx(2.0)


def test_empty_input_is_rejected():
    with pytest.raises(ValueError):
        tidy_svg("   ")


def test_non_svg_root_is_rejected():
    with pytest.raises(ValueError, match="expected an <svg> root"):
        tidy_svg("<html><body/></html>")

PT_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="395.66pt" height="376.70pt" '
    'viewBox="0 0 395.66 376.70"><rect width="1" height="1"/></svg>'
)


def test_point_sizes_are_converted_not_recomputed():
    """poppler writes points; treating them as 1/100 mm shrinks a page 25x."""
    cleaned = tidy_svg(PT_SVG)
    assert 'width="527.55px"' in cleaned
    assert 'height="502.27px"' in cleaned


def test_pixel_sizes_survive_untouched():
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="420px" height="300px" '
        'viewBox="0 0 420 300"><rect width="1" height="1"/></svg>'
    )
    assert 'width="420.00px"' in tidy_svg(svg)
