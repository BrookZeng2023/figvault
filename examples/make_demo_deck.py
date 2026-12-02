"""Build the demo single-page deck used by the README screenshots.

Everything here is drawn from plain geometry so the resulting artwork is original
and can ship with the repository.
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Emu, Pt

EMU_PER_CM = 360000
WIDTH_CM, HEIGHT_CM = 9.0, 9.0

INK = RGBColor(0x24, 0x29, 0x2E)
BLUE = RGBColor(0x2D, 0x5F, 0xA3)
STEEL = RGBColor(0xC9, 0xD3, 0xDC)
AMBER = RGBColor(0xE8, 0x9C, 0x1C)


def cm(value: float) -> Emu:
    return Emu(int(value * EMU_PER_CM))


def add(shape_type, left, top, width, height, fill, line=None, text=None, size=18):
    shape = slide.shapes.add_shape(shape_type, cm(left), cm(top), cm(width), cm(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(2)
    if text:
        frame = shape.text_frame
        frame.text = text
        frame.paragraphs[0].font.size = Pt(size)
        frame.paragraphs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        frame.paragraphs[0].font.bold = True
    return shape


prs = Presentation()
prs.slide_width = cm(WIDTH_CM)
prs.slide_height = cm(HEIGHT_CM)
slide = prs.slides.add_slide(prs.slide_layouts[6])

# Furnace body
add(MSO_SHAPE.ROUNDED_RECTANGLE, 0.8, 1.2, 7.4, 4.2, STEEL)
add(MSO_SHAPE.ROUNDED_RECTANGLE, 1.6, 2.0, 5.8, 2.6, RGBColor(0x8E, 0x9B, 0xA8))

# Heating tube
add(MSO_SHAPE.ROUNDED_RECTANGLE, 1.1, 4.4, 6.8, 0.9, RGBColor(0xF2, 0xF4, 0xF6))
add(MSO_SHAPE.OVAL, 1.0, 4.35, 0.9, 1.0, RGBColor(0xE4, 0xE8, 0xEC))

# Control panel
add(MSO_SHAPE.ROUNDED_RECTANGLE, 1.2, 6.0, 4.0, 2.2, BLUE)
add(MSO_SHAPE.RECTANGLE, 1.7, 6.4, 1.7, 0.75, RGBColor(0x11, 0x11, 0x11))
add(MSO_SHAPE.OVAL, 3.9, 6.5, 0.5, 0.5, AMBER)
add(MSO_SHAPE.OVAL, 4.5, 6.5, 0.5, 0.5, AMBER)

# Gauge
add(MSO_SHAPE.OVAL, 6.0, 6.1, 1.9, 1.9, RGBColor(0xFF, 0xFF, 0xFF), line=INK)
add(MSO_SHAPE.PIE, 6.35, 6.45, 1.2, 1.2, BLUE)
add(MSO_SHAPE.OVAL, 6.8, 6.9, 0.28, 0.28, INK)

# Label plate
add(MSO_SHAPE.ROUNDED_RECTANGLE, 6.1, 1.5, 2.3, 0.75, INK, text="FURNACE", size=9)

out = Path(__file__).parent / "demo-src" / "furnace.pptx"
out.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(out))
print(f"wrote {out} ({out.stat().st_size} bytes, {len(slide.shapes)} shapes)")