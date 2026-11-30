"""Exercise a built public Worker in Chrome and over its real HTTP API.

Run locally with ``uv run --project operator --with playwright python
tools/public_browser_review.py`` or pass ``--base-url`` for a deployed URL.
Playwright is verification tooling only, not an application dependency.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def chrome_path() -> str | None:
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
    parser.add_argument("--base-url", default="http://127.0.0.1:8787")
    parser.add_argument("--out", default=str(ROOT / "runs" / "public-review"))
    arguments = parser.parse_args()
    base = arguments.base_url.rstrip("/")
    out = Path(arguments.out)
    out.mkdir(parents=True, exist_ok=True)
    checks: list[dict[str, object]] = []

    def check(name: str, condition: object, detail: str = "") -> None:
        checks.append({"check": name, "pass": bool(condition), "detail": detail})
        print(
            ("PASS " if condition else "FAIL ")
            + name
            + (f" — {detail}" if detail else ""),
            flush=True,
        )

    with sync_playwright() as playwright:
        request = playwright.request.new_context(base_url=base)
        health = request.get("/api/health")
        health_json = health.json() if health.ok else {}
        check(
            "health endpoint identifies the public Worker",
            health.ok
            and health_json.get("status") == "ok"
            and health_json.get("hosting") == "cloudflare-worker"
            and health_json.get("taskSubmission") is False,
            f"HTTP {health.status}",
        )
        home = request.get("/")
        check(
            "security headers protect the workspace",
            home.ok
            and "default-src 'self'" in home.headers.get("content-security-policy", "")
            and home.headers.get("x-frame-options") == "DENY"
            and home.headers.get("x-content-type-options") == "nosniff",
            f"HTTP {home.status}",
        )
        task = request.post("/task", data={"task": "must not execute"})
        check(
            "public task mutation is unavailable",
            task.status == 405 and task.headers.get("allow") == "GET, HEAD",
            f"HTTP {task.status}",
        )
        missing_api = request.get("/api/not-a-route")
        check(
            "unknown API returns JSON 404",
            missing_api.status == 404,
            f"HTTP {missing_api.status}",
        )
        missing_page = request.get("/not-a-workspace-page")
        check(
            "unknown page returns the real 404 page",
            missing_page.status == 404,
            f"HTTP {missing_page.status}",
        )

        launch_options = {"headless": True, "args": ["--disable-background-networking"]}
        executable = chrome_path()
        if executable:
            launch_options["executable_path"] = executable
        browser = playwright.chromium.launch(**launch_options)
        page = browser.new_page(
            viewport={"width": 1440, "height": 1050}, device_scale_factor=1
        )
        errors: list[str] = []
        same_origin_requests: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "console",
            lambda message: (
                errors.append(message.text) if message.type == "error" else None
            ),
        )
        page.on(
            "request",
            lambda incoming: (
                same_origin_requests.append(incoming.url)
                if incoming.url.startswith(base)
                else None
            ),
        )
        page.goto(f"{base}/#operate", wait_until="networkidle")
        check(
            "public home leads with the product and an honest example run",
            page.locator("#product-preview").is_visible()
            and "Example run · not a live session"
            in page.locator("#product-preview").inner_text()
            and page.locator(".product-feature-grid article").count() == 6
            and "This public site does not run Godot or accept project changes."
            in page.locator("#get-started").inner_text()
            and page.locator(".hosting-grid").count() == 0,
        )
        check(
            "public export has no live task controls or status poller",
            page.locator("#task").count() == 0
            and page.locator('form[action="/task"]').count() == 0
            and page.locator('script[src*="status.js"]').count() == 0,
        )
        check(
            "installation and source links are available",
            page.get_by_role("link", name="Open the quickstart")
            .get_attribute("href")
            .startswith("https://github.com/MartinMontero/OpenXR-Operator")
            and page.get_by_role("link", name="Source", exact=True).is_visible(),
        )
        check(
            "Godot, Blender, and Unreal Engine choices are visible",
            page.locator("[data-engine]").count() == 3
            and page.locator("#tab-engine-godot").get_attribute("aria-selected")
            == "true"
            and "Available now" in page.locator("#tab-engine-godot").inner_text()
            and "Planned next" in page.locator("#tab-engine-blender").inner_text()
            and "On the roadmap" in page.locator("#tab-engine-unreal").inner_text(),
        )
        page.locator("#tab-engine-blender").click()
        blender_visible = page.locator("#panel-engine-blender").is_visible()
        blender_honest = (
            "Blender is on the roadmap, but you can’t use it yet."
            in page.locator("#panel-engine-blender").inner_text()
        )
        page.locator("#tab-engine-blender").press("ArrowRight")
        check(
            "engine tabs switch honestly with keyboard navigation",
            blender_visible
            and blender_honest
            and page.locator("#panel-engine-godot").is_hidden()
            and page.locator("#panel-engine-unreal").is_visible()
            and page.locator("#tab-engine-unreal").get_attribute("aria-selected")
            == "true"
            and "Unreal Engine support is planned, not shipped."
            in page.locator("#panel-engine-unreal").inner_text(),
        )
        page.reload(wait_until="networkidle")
        check(
            "roadmap engine choice persists without enabling execution",
            page.locator("#tab-engine-unreal").get_attribute("aria-selected") == "true"
            and page.locator("#panel-engine-unreal").is_visible()
            and page.locator("#task").count() == 0
            and page.locator('form[action="/task"]').count() == 0,
        )
        page.screenshot(path=str(out / "desktop-unreal-roadmap.png"), full_page=True)
        page.locator("#tab-engine-godot").click()
        page.locator("[data-open-tour]").last.click()
        check("quick tour opens on demand", page.locator("#tour-dialog").is_visible())
        page.locator("[data-close-tour]").click()
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_function("window.scrollY === 0")
        page.screenshot(path=str(out / "desktop-operate.png"), full_page=True)

        page.locator('.primary-nav a[data-view-link="learn"]').click()
        page.wait_for_timeout(200)
        check(
            "field guide deep link works",
            page.locator("#learn").is_visible() and page.url.endswith("#learn"),
        )
        page.locator("[data-capability-filter='observe']").click()
        check(
            "capability explorer remains interactive",
            page.locator("[data-capability]:visible").count() > 0,
        )
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_function("window.scrollY === 0")
        page.screenshot(path=str(out / "desktop-guide.png"), full_page=True)

        page.locator('.primary-nav a[data-view-link="festival"]').click()
        page.locator("#participant-count").fill("25")
        page.locator("#participant-count").dispatch_event("input")
        check(
            "Festival planner computes and persists locally",
            page.locator("#teams-output").inner_text() == "13"
            and page.locator("#facilitators-output").inner_text() == "4"
            and page.locator("#devices-output").inner_text() == "15",
        )
        page.reload(wait_until="networkidle")
        check(
            "planner survives reload",
            page.locator("#participant-count").input_value() == "25",
        )
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_function("window.scrollY === 0")
        page.screenshot(path=str(out / "desktop-festival.png"), full_page=True)
        page.locator("[data-theme-toggle]").click()
        check(
            "dark theme applies",
            page.evaluate("document.documentElement.dataset.theme") == "dark",
        )

        page.set_viewport_size({"width": 390, "height": 844})
        for view in ("operate", "learn", "festival"):
            page.goto(f"{base}/#{view}", wait_until="networkidle")
            check(
                f"mobile {view} has no page overflow",
                page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),
            )
            if view == "operate":
                for engine in ("blender", "unreal"):
                    page.locator(f"#tab-engine-{engine}").click()
                    check(
                        f"mobile {engine} roadmap has no page overflow",
                        page.locator(f"#panel-engine-{engine}").is_visible()
                        and page.evaluate(
                            "document.documentElement.scrollWidth <= innerWidth + 1"
                        ),
                    )
                page.evaluate("window.scrollTo(0, 0)")
                page.wait_for_function("window.scrollY === 0")
                page.screenshot(
                    path=str(out / "mobile-unreal-roadmap.png"), full_page=True
                )
                page.locator("#tab-engine-godot").click()
                page.evaluate("window.scrollTo(0, 0)")
                page.wait_for_function("window.scrollY === 0")
                page.screenshot(path=str(out / "mobile-operate.png"), full_page=False)
        page.emulate_media(reduced_motion="reduce")
        check(
            "reduced motion remains honored",
            page.locator(".flow-line").first.evaluate(
                "e=>getComputedStyle(e).animationDuration"
            )
            in ("1e-05s", "0.00001s"),
        )
        check(
            "no localhost task, approval, or status traffic",
            not any(
                marker in url
                for url in same_origin_requests
                for marker in ("/status", "/task", "/approve", "token=")
            ),
        )
        check("no browser JavaScript or CSP errors", not errors, "; ".join(errors[:3]))
        browser.close()
        request.dispose()

    failures = [item for item in checks if not item["pass"]]
    (out / "browser-errors.json").write_text(
        json.dumps(errors, indent=2), encoding="utf-8"
    )
    (out / "results.json").write_text(
        json.dumps(
            {"baseUrl": base, "checks": checks, "failures": len(failures)}, indent=2
        ),
        encoding="utf-8",
    )
    print(
        f"PUBLIC_BROWSER_RESULT {'PASS' if not failures else 'FAIL'} checks={len(checks)} failures={len(failures)}"
    )
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
