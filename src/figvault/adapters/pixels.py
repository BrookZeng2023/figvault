"""Pixel comparison used by the fidelity check."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageChops, ImageStat

WHITE = (255, 255, 255)


def _flatten(path: Path) -> Image.Image:
    image = Image.open(path).convert("RGBA")
    canvas = Image.new("RGBA", image.size, (*WHITE, 255))
    canvas.alpha_composite(image)
    return canvas.convert("RGB")


def _aligned(left: Image.Image, right: Image.Image) -> tuple[Image.Image, Image.Image]:
    """Scale the larger image down to the smaller one, one side at a time."""
    width = min(left.width, right.width)
    height = min(left.height, right.height)
    if (left.width, left.height) != (width, height):
        left = left.resize((width, height), Image.LANCZOS)
    if (right.width, right.height) != (width, height):
        right = right.resize((width, height), Image.LANCZOS)
    return left, right


def _shifted_ratio(left: Image.Image, right: Image.Image, tolerance: int, max_shift: int) -> float:
    """Smallest differing share over small integer offsets of ``right``."""
    best = 1.0
    width, height = right.size
    for dx in range(-max_shift, max_shift + 1):
        for dy in range(-max_shift, max_shift + 1):
            shifted = Image.new("RGB", right.size, WHITE)
            box = (max(0, dx), max(0, dy), width + min(0, dx), height + min(0, dy))
            if box[2] <= box[0] or box[3] <= box[1]:
                continue
            shifted.paste(right.crop((max(0, -dx), max(0, -dy),
                                      width - max(0, dx), height - max(0, dy))),
                          (max(0, dx), max(0, dy)))
            ratio = _ratio(left, shifted, tolerance)
            if ratio < best:
                best = ratio
    return best


def _ratio(left: Image.Image, right: Image.Image, tolerance: int) -> float:
    diff = ImageChops.difference(left, right)
    bands = diff.split()
    largest = bands[0]
    for band in bands[1:]:
        largest = ImageChops.lighter(largest, band)
    mask = largest.point(lambda value: 255 if value > tolerance else 0)
    histogram = mask.histogram()
    differing = histogram[255] if len(histogram) > 255 else 0
    total = mask.width * mask.height
    return differing / total if total else 0.0


class PillowComparator:
    """Compare rasters with Pillow.

    The metric is the share of pixels whose largest channel difference exceeds
    ``tolerance``. It ignores antialiasing noise but keeps real geometry changes.
    """

    def difference_ratio(
        self, left: Path, right: Path, tolerance: int = 24, max_shift: int = 0
    ) -> float:
        """Return the fraction of differing pixels between two images.

        ``max_shift`` allows a small integer offset search, which separates real
        content changes from a one-pixel framing difference between renderers.
        """
        if not 0 <= tolerance <= 255:
            raise ValueError("tolerance must be within 0..255")
        if max_shift < 0:
            raise ValueError("max_shift cannot be negative")
        left_image = _flatten(left)
        right_image = _flatten(right)
        left_image, right_image = _aligned(left_image, right_image)
        if max_shift:
            return _shifted_ratio(left_image, right_image, tolerance, max_shift)
        return _ratio(left_image, right_image, tolerance)

    def mean_difference(self, left: Path, right: Path) -> float:
        """Average absolute difference across channels (0..255)."""
        left_image = _flatten(left)
        right_image = _flatten(right)
        left_image, right_image = _aligned(left_image, right_image)
        stats = ImageStat.Stat(ImageChops.difference(left_image, right_image))
        return sum(stats.mean) / len(stats.mean)