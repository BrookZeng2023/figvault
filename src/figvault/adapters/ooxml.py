"""Read structural facts out of a pptx package."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from ..application.ports import DeckInfo
from ..domain.errors import UnsupportedSource

TEXT_SAMPLE_CHARS = 80


def _walk(shapes, depth: int = 0):
    """Yield every shape, descending into groups."""
    for shape in shapes:
        yield shape
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP and depth < 8:
            yield from _walk(shape.shapes, depth + 1)


def _sample_text(shapes) -> str:
    parts: list[str] = []
    for shape in _walk(list(shapes)):
        if not getattr(shape, "has_text_frame", False):
            continue
        try:
            text = shape.text_frame.text.strip()
        except (AttributeError, ValueError):
            continue
        if text:
            parts.append(text)
        if sum(len(p) for p in parts) > TEXT_SAMPLE_CHARS:
            break
    return " ".join(parts)[:TEXT_SAMPLE_CHARS]


class PptxDeckReader:
    """Collect size and shape statistics for a deck."""

    def describe(self, source: Path) -> DeckInfo:
        """Return geometry and shape counts for ``source``."""
        if not source.exists():
            raise UnsupportedSource(f"deck missing: {source}")
        try:
            presentation = Presentation(str(source))
        except Exception as exc:  # python-pptx raises a variety of errors
            raise UnsupportedSource(f"cannot read {source.name}: {exc}") from exc

        shapes = [s for slide in presentation.slides for s in _walk(slide.shapes)]
        pictures = [s for s in shapes if s.shape_type == MSO_SHAPE_TYPE.PICTURE]
        first_slide = presentation.slides[0] if presentation.slides else None
        return DeckInfo(
            slide_count=len(presentation.slides),
            width_emu=int(presentation.slide_width or 0),
            height_emu=int(presentation.slide_height or 0),
            shape_count=len(shapes),
            picture_count=len(pictures),
            text=_sample_text(first_slide.shapes) if first_slide is not None else "",
        )