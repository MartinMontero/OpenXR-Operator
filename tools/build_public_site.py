"""Render the token-free public workspace for the Cloudflare Worker.

The local Flask application remains the only live Godot control surface. This
export deliberately uses ``public=True`` so no task form, approval route,
status poller, token, or localhost endpoint is emitted into the public site.
"""

from __future__ import annotations

import argparse
import shutil
import tempfile
from pathlib import Path

from flask import Flask, render_template

ROOT = Path(__file__).resolve().parents[1]
UI_ROOT = ROOT / "operator" / "src" / "magic_lantern" / "ui"
DESTINATION = ROOT / "cloud" / "public"


def build(destination: Path) -> None:
    """Build deterministic static assets from the shared workspace templates."""
    app = Flask(
        "magic_lantern_public",
        template_folder=str(UI_ROOT / "templates"),
        static_folder=str(UI_ROOT / "static"),
        static_url_path="/assets",
    )
    status = {"state": "idle", "task": "", "summary": "", "error": "", "pending": []}
    with app.test_request_context("/"):
        page = render_template(
            "index.html",
            public=True,
            status=status,
            pending=[],
            token="",
        )

    page = "\n".join(line.rstrip() for line in page.splitlines()) + "\n"

    forbidden = (
        'action="/task"',
        'action="/approve"',
        "data-operator-status",
        "status.js",
        "?token=",
        'class="local-deployment"',
    )
    leaked = [marker for marker in forbidden if marker in page]
    if leaked:
        raise RuntimeError(f"Public export contains local-only controls: {leaked}")
    required = (
        'class="public-deployment"',
        'id="product-preview"',
        "This website is a preview; it cannot open your 3D world or change your files.",
    )
    missing = [marker for marker in required if marker not in page]
    if missing:
        raise RuntimeError(
            f"Public export is missing deployment honesty markers: {missing}"
        )

    if destination.exists():
        shutil.rmtree(destination)
    assets = destination / "assets"
    assets.mkdir(parents=True)
    (destination / "index.html").write_text(page, encoding="utf-8", newline="\n")
    for name in (
        "style.css",
        "product.css",
        "brand.css",
        "about.css",
        "guide.css",
        "school.css",
        "stage.css",
        "workspace.js",
        "school-resources.js",
        "school.js",
        "stage.js",
        "stage3d.js",
    ):
        shutil.copyfile(UI_ROOT / "static" / name, assets / name)
    for folder in ("brand", "vendor", "models"):
        source = UI_ROOT / "static" / folder
        if source.exists():
            shutil.copytree(source, assets / folder, dirs_exist_ok=True)
    (destination / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n", encoding="utf-8", newline="\n"
    )
    (destination / "404.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Page not found — Magic Lantern</title>"
        '<link rel="stylesheet" href="/assets/style.css">'
        '<main style="max-width:44rem;margin:12vh auto">'
        '<p class="eyebrow">404 / PAGE NOT FOUND</p><h1>We couldn’t find that page.</h1>'
        "<p>Head back to the product overview, field guide, or Festival Lab.</p>"
        '<p><a class="button primary" href="/">Return to Magic Lantern</a></p></main></html>',
        encoding="utf-8",
        newline="\n",
    )


def check() -> bool:
    """Return whether the committed public export matches its source templates."""
    with tempfile.TemporaryDirectory(prefix="magic-lantern-public-") as temporary:
        expected = Path(temporary) / "public"
        build(expected)
        actual_files = {
            str(path.relative_to(DESTINATION)): path.read_bytes()
            for path in DESTINATION.rglob("*")
            if path.is_file()
        }
        expected_files = {
            str(path.relative_to(expected)): path.read_bytes()
            for path in expected.rglob("*")
            if path.is_file()
        }
        mismatch = {
            name
            for name in actual_files.keys() | expected_files.keys()
            if actual_files.get(name) != expected_files.get(name)
        }
        if mismatch:
            print(
                "Public export is stale. Run: uv run --project operator python tools/build_public_site.py"
            )
            print(f"Differences: {sorted(mismatch)}")
        return not mismatch


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="check without changing files"
    )
    arguments = parser.parse_args()
    if arguments.check:
        raise SystemExit(0 if check() else 1)
    build(DESTINATION)
    print(f"Built public workspace: {DESTINATION}")


if __name__ == "__main__":
    main()
