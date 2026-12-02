"""Render the Overview's guardian study from the existing Stage Studio GLB.

Build the public site first, then run:
    uv run --project operator --with playwright --with pillow python tools/render_stage_card.py
    uv run --project operator python tools/build_public_site.py

Playwright and Pillow are transient asset-production tools, not app dependencies.
The render is entirely local: no model, texture, AI, or analytics network request leaves
this machine. The HTTP server below only serves the already exported local site.
"""

from __future__ import annotations

import argparse
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from threading import Thread

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = (
    ROOT
    / "operator"
    / "src"
    / "openxr_operator"
    / "ui"
    / "static"
    / "brand"
    / "stage-guardian.webp"
)


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


def _chrome_path() -> str | None:
    candidates = [
        os.environ.get("CHROME_PATH"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
    ]
    return next((path for path in candidates if path and Path(path).is_file()), None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    arguments = parser.parse_args()

    handler = partial(_QuietHandler, directory=str(ROOT / "cloud" / "public"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/#operate"

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=True,
                executable_path=_chrome_path(),
                args=["--enable-webgl", "--ignore-gpu-blocklist"],
            )
            try:
                page = browser.new_page(
                    viewport={"width": 1600, "height": 500},
                    device_scale_factor=1,
                )
                page.goto(url, wait_until="networkidle")
                page.locator('#stage-viewer[data-ready="true"]').wait_for(timeout=45000)
                page.evaluate(
                    """async () => {
                      await customElements.whenDefined('model-viewer');
                      document.body.innerHTML = `
                        <main class="art-frame">
                          <model-viewer id="art-viewer"
                            src="/assets/models/alebrije-guardian.glb"
                            camera-controls interaction-prompt="none"
                            shadow-intensity="0.8" shadow-softness="1"
                            exposure="1.08" environment-image="neutral"
                            camera-orbit="205deg 72deg 125%"
                            camera-target="0 1 0" field-of-view="32deg"
                            interpolation-decay="80">
                          </model-viewer>
                        </main>`;
                      const style = document.createElement('style');
                      style.textContent = `
                        html, body { margin: 0; width: 100%; height: 100%; overflow: hidden; background: #0d0d12; }
                        .art-frame {
                          position: relative; width: 100%; height: 100%; overflow: hidden;
                          background:
                            radial-gradient(ellipse at 73% 45%, rgba(119, 72, 47, .42) 0%, rgba(45, 31, 33, .34) 34%, transparent 66%),
                            linear-gradient(112deg, #111117 0%, #17141a 48%, #0c0c11 100%);
                        }
                        .art-frame::after {
                          content: ''; position: absolute; inset: 0; pointer-events: none;
                          background: linear-gradient(90deg, rgba(9, 9, 13, .32), transparent 35%, transparent 82%, rgba(7, 7, 10, .32));
                        }
                        #art-viewer { position: absolute; width: 66%; height: 100%; right: 0; top: 0; --poster-color: transparent; }
                      `;
                      document.head.appendChild(style);
                      const viewer = document.querySelector('#art-viewer');
                      await new Promise((resolve, reject) => {
                        viewer.addEventListener('load', resolve, { once: true });
                        viewer.addEventListener('error', reject, { once: true });
                      });
                    }"""
                )
                page.wait_for_timeout(1200)
                png = page.screenshot()
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()

    output = arguments.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(BytesIO(png)) as image:
        image.save(output, "WEBP", quality=92, method=6)
    print(f"Rendered {output} ({output.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
