"""Prepare the user-supplied Magic Lantern crest artwork for web and Windows.

Example (from the repository root):
    uv run --project operator python tools/prepare_crest_assets.py \
      --emblem-source path/to/framed-emblem.jpg \
      --crest-source path/to/wordmark-free-crest.jpg \
      --mark-source path/to/simplified-lantern.jpg

The source images are not contacted or downloaded by this script. Derivatives are
written to the local UI brand directory; the public-site build copies them.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "operator" / "src" / "magic_lantern" / "ui" / "static" / "brand"
RESAMPLING = Image.Resampling.LANCZOS


def background_color(image: Image.Image) -> tuple[int, int, int]:
    """Sample a dark, neutral background from the source image's outer edges."""
    rgb = image.convert("RGB")
    width, height = rgb.size
    points = (
        (width // 100, height // 100),
        (width - width // 100 - 1, height // 100),
        (width // 100, height - height // 100 - 1),
        (width - width // 100 - 1, height - height // 100 - 1),
    )
    colors = [rgb.getpixel(point) for point in points]
    return tuple(
        sum(color[channel] for color in colors) // len(colors) for channel in range(3)
    )


def save_web_and_jpeg(image: Image.Image, stem: str) -> None:
    image.convert("RGB").save(
        DESTINATION / f"{stem}.webp", "WEBP", quality=91, method=6
    )
    image.convert("RGB").save(
        DESTINATION / f"{stem}.jpg", "JPEG", quality=92, optimize=True, progressive=True
    )


def prepare_emblem(source: Path) -> None:
    with Image.open(source) as image:
        framed = (
            ImageOps.exif_transpose(image)
            .convert("RGB")
            .resize((1400, 1400), RESAMPLING)
        )
    save_web_and_jpeg(framed, "magic-lantern-emblem")


def prepare_crest(source: Path) -> None:
    """Preserve the complete square crest inside a 3:2, full-bleed card render."""
    with Image.open(source) as image:
        crest = (
            ImageOps.exif_transpose(image)
            .convert("RGB")
            .resize((1024, 1024), RESAMPLING)
        )
        color = background_color(image)
    landscape = Image.new("RGB", (1536, 1024), color)
    landscape.paste(crest, (256, 0))
    save_web_and_jpeg(landscape, "magic-lantern-crest-3-2")


def prepare_mark(source: Path) -> None:
    """Remove excess source margin so the lantern survives small-icon reduction."""
    with Image.open(source) as image:
        transposed = ImageOps.exif_transpose(image).convert("RGB")
        color = background_color(transposed)
        width, height = transposed.size
        crop = transposed.crop(
            (
                round(width * 0.21),
                round(height * 0.11),
                round(width * 0.79),
                round(height * 0.93),
            )
        )
    fitted = ImageOps.contain(crop, (896, 896), RESAMPLING)
    mark = Image.new("RGB", (1024, 1024), color)
    mark.paste(fitted, ((1024 - fitted.width) // 2, (1024 - fitted.height) // 2))
    mark.save(DESTINATION / "magic-lantern-mark.webp", "WEBP", quality=92, method=6)
    mark.save(DESTINATION / "magic-lantern-mark.png", "PNG", optimize=True)
    for size in (16, 32):
        mark.resize((size, size), RESAMPLING).save(
            DESTINATION / f"favicon-{size}.png", "PNG", optimize=True
        )
    mark.save(
        DESTINATION / "magic-lantern.ico",
        "ICO",
        sizes=[
            (16, 16),
            (24, 24),
            (32, 32),
            (48, 48),
            (64, 64),
            (128, 128),
            (256, 256),
        ],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emblem-source", type=Path, required=True)
    parser.add_argument("--crest-source", type=Path, required=True)
    parser.add_argument("--mark-source", type=Path, required=True)
    args = parser.parse_args()
    DESTINATION.mkdir(parents=True, exist_ok=True)
    prepare_emblem(args.emblem_source)
    prepare_crest(args.crest_source)
    prepare_mark(args.mark_source)
    print(f"Prepared Magic Lantern artwork in {DESTINATION}")


if __name__ == "__main__":
    main()
