"""Normalise renderer-specific SVG into portable SVG.

LibreOffice emits a valid but noisy SVG: a DOCTYPE pointing at an external DTD,
empty font-face declarations and no physical size. Browsers tolerate that;
Illustrator, Inkscape, LaTeX and Office importers are less forgiving.

Deliberately *not* stripped: properties in private namespaces (``ooo:``,
``presentation:``). They are legal SVG that every consumer ignores, and removing
them was measured to make headless Chrome hang on some LibreOffice exports --
reproducibly, on a single attribute. Do not "clean this up".
"""

from __future__ import annotations

import re

from lxml import etree

SVG_NS = "http://www.w3.org/2000/svg"
DOCTYPE_RE = re.compile(r"<!DOCTYPE[^>]*?>\s*", re.IGNORECASE)
FONT_FACE_TAGS = {"font-face", "font-face-src"}

EMBEDDED_SUFFIX = " embedded"

# LibreOffice writes geometry in 1/100 mm; SVG user units are px.
MM_PER_UNIT = 0.01
PX_PER_MM = 96.0 / 25.4


def _strip_doctype(text: str) -> str:
    return DOCTYPE_RE.sub("", text, count=1)


def _parse(raw: str) -> etree._Element:
    parser = etree.XMLParser(remove_blank_text=False, resolve_entities=False, huge_tree=True)
    return etree.fromstring(_strip_doctype(raw).encode("utf-8"), parser=parser)


def _drop_empty_font_faces(root: etree._Element) -> int:
    """Remove font-face declarations LibreOffice writes without any font data."""
    dropped = 0
    for element in list(root.iter()):
        if etree.QName(element).localname in FONT_FACE_TAGS:
            parent = element.getparent()
            if parent is not None:
                parent.remove(element)
                dropped += 1
    return dropped


def _clean_font_families(root: etree._Element) -> None:
    """Replace ``"Calibri embedded"`` with ``"Calibri"``.

    LibreOffice appends ``embedded`` to families it substituted, which is not a
    real font name and breaks substitution on the machine that opens the file.
    """
    for element in root.iter():
        family = element.get("font-family")
        if family and EMBEDDED_SUFFIX in family:
            cleaned = family.replace(EMBEDDED_SUFFIX, "").strip().strip(",")
            if cleaned:
                element.set("font-family", cleaned)
            else:
                del element.attrib["font-family"]
        style = element.get("style")
        if style and EMBEDDED_SUFFIX in style:
            element.set("style", style.replace(EMBEDDED_SUFFIX, ""))


def _viewbox_size(root: etree._Element) -> tuple[float, float] | None:
    viewbox = root.get("viewBox")
    if not viewbox:
        return None
    parts = re.split(r"[\s,]+", viewbox.strip())
    if len(parts) != 4:
        return None
    try:
        width, height = float(parts[2]), float(parts[3])
    except ValueError:
        return None
    if width <= 0 or height <= 0:
        return None
    return width, height


# CSS absolute units, expressed in px.
UNITS_TO_PX = {"px": 1.0, "pt": 96 / 72, "pc": 16.0, "mm": PX_PER_MM, "cm": PX_PER_MM * 10,
               "in": 96.0}


def _length_to_px(value: str | None) -> float | None:
    """Convert a CSS length such as ``395.65pt`` to pixels."""
    if not value:
        return None
    for unit, factor in UNITS_TO_PX.items():
        if value.endswith(unit):
            try:
                return float(value[: -len(unit)]) * factor
            except ValueError:
                return None
    return None


def _apply_physical_size(root: etree._Element) -> None:
    """Give the document a physical size in px.

    Renderers disagree about ``viewBox`` units: LibreOffice writes 1/100 mm,
    poppler writes points. Trusting a declared length first and only falling
    back to the 1/100 mm convention keeps both correct.
    """
    width_px = _length_to_px(root.get("width"))
    height_px = _length_to_px(root.get("height"))
    if width_px is None or height_px is None:
        size = _viewbox_size(root)
        if size is None:
            return
        width_px = size[0] * MM_PER_UNIT * PX_PER_MM
        height_px = size[1] * MM_PER_UNIT * PX_PER_MM
    root.set("width", f"{width_px:.2f}px")
    root.set("height", f"{height_px:.2f}px")


def tidy_svg(raw: str) -> str:
    """Return ``raw`` cleaned into portable, self-contained SVG."""
    if not raw.strip():
        raise ValueError("empty SVG input")
    root = _parse(raw)
    if etree.QName(root).localname != "svg":
        raise ValueError(f"expected an <svg> root, got <{etree.QName(root).localname}>")

    _drop_empty_font_faces(root)
    _clean_font_families(root)
    _apply_physical_size(root)

    body = etree.tostring(root, encoding="unicode")
    declaration = '<?xml version="1.0" encoding="UTF-8"?>\n'
    cleaned = declaration + body
    return cleaned if cleaned.endswith("\n") else cleaned + "\n"


def intrinsic_size(svg_text: str) -> tuple[float, float] | None:
    """Return the declared width/height in px, or None when they are relative."""
    root = _parse(svg_text)
    width, height = root.get("width"), root.get("height")
    if not width or not height or not width.endswith("px") or not height.endswith("px"):
        return None
    try:
        value = (float(width[:-2]), float(height[:-2]))
    except ValueError:
        return None
    return value if value[0] > 0 and value[1] > 0 else None


def viewbox_aspect(svg_text: str) -> float:
    """Return width/height from the SVG viewBox, defaulting to 1.0."""
    size = _viewbox_size(_parse(svg_text))
    if size is None:
        return 1.0
    return size[0] / size[1]