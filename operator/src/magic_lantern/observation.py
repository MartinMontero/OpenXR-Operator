"""Observation preprocessing that never mutates captured source artifacts."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from PIL import Image

DEFAULT_INFERENCE_LONGEST_SIDE = 768
_INFERENCE_SUFFIX = ".inference.png"
_PNG_MODES = frozenset({"1", "L", "LA", "P", "RGB", "RGBA", "I", "I;16"})


def downscale_for_inference(
    source: Path,
    longest_side: int = DEFAULT_INFERENCE_LONGEST_SIDE,
) -> Path:
    """Return a PNG inference copy with its longest side at most ``longest_side``.

    The source is decoded and fully loaded before any output is created, so a
    file merely named like an image is rejected. Images already within the
    limit are copied without enlargement. The output is written atomically as
    ``<source-stem>.inference.png`` beside the source; replacing a prior
    inference copy never follows a symlink or otherwise writes to the source.
    """
    if isinstance(longest_side, bool) or not isinstance(longest_side, int):
        raise TypeError("longest_side must be a positive integer")
    if longest_side <= 0:
        raise ValueError("longest_side must be a positive integer")

    try:
        source_path = source.resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"image source is not readable: {source}") from exc
    if not source_path.is_file():
        raise ValueError(f"image source is not a file: {source}")

    try:
        with Image.open(source_path) as opened:
            opened.load()  # Validate the pixels, not only the container header.
            image = opened.copy()
    except (OSError, SyntaxError, ValueError) as exc:
        raise ValueError(f"source is not a valid readable image: {source}") from exc

    destination = source_path.with_name(source_path.stem + _INFERENCE_SUFFIX)
    temporary: Path | None = None
    try:
        image.thumbnail((longest_side, longest_side), Image.Resampling.LANCZOS)
        if image.mode not in _PNG_MODES:
            image = image.convert("RGB")
        # Exclusive temporary creation plus atomic replacement avoids partial
        # PNGs and, unlike opening the destination directly, cannot follow a
        # pre-existing destination symlink back to the source artifact.
        with tempfile.NamedTemporaryFile(
            dir=source_path.parent,
            prefix=f".{source_path.stem}.inference-",
            suffix=".png",
            delete=False,
        ) as output:
            temporary = Path(output.name)
        image.save(temporary, format="PNG")
        os.replace(temporary, destination)
        temporary = None
    finally:
        image.close()
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return destination
