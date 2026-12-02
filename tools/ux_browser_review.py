from __future__ import annotations

import json
import threading
from pathlib import Path

from openxr_operator.approval import PlainLanguageDiff
from openxr_operator.ui.app import create_app
from openxr_operator.ui.runtime import ApprovalRequest
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

OUT = Path(__file__).resolve().parents[1] / "runs" / "ux-review"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:5058"
TOKEN = "ux-review"


class Runtime:
    def __init__(self):
        self.state = "idle"
        self.task = ""
        self.summary = ""
        self.requests = []

    def status(self):
        return {
            "state": self.state,
            "task": self.task,
            "summary": self.summary,
            "error": "",
            "pending": [r.id for r in self.requests],
        }

    def pending(self):
        return self.requests

    def start_task(self, task):
        self.task = task
        self.state = "running"
        self.requests = [
            ApprovalRequest(
                id="review-one",
                task=task,
                diff=PlainLanguageDiff(
                    title="Change the status label",
                    lines=("Set StatusLabel.text to STATUS: RED",),
                    rationale="Requested by the operator",
                    action={"action": "set_property"},
                ),
            )
        ]

    def decide(self, request_id, approved):
        if not self.requests or self.requests[0].id != request_id:
            return False
        self.requests = []
        self.state = "done"
        self.summary = (
            "Approved in browser review" if approved else "Rejected in browser review"
        )
        return True


runtime = Runtime()
app = create_app(runtime, ui_token=TOKEN, allowed_origins=(BASE,))
server = make_server("127.0.0.1", 5058, app)
threading.Thread(target=server.serve_forever, daemon=True).start()
checks = []


def check(name, condition):
    checks.append({"check": name, "pass": bool(condition)})
    print(("PASS " if condition else "FAIL ") + name, flush=True)


try:
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True,
            args=["--disable-background-networking"],
        )
        page = browser.new_page(
            viewport={"width": 1440, "height": 1050}, device_scale_factor=1
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"{BASE}/?token={TOKEN}#operate")
        page.wait_for_timeout(500)
        check(
            "operate is the initial visible view",
            page.locator("#operate").is_visible()
            and not page.locator("#learn").is_visible(),
        )
        page.screenshot(path=str(OUT / "desktop-operate.png"), full_page=False)
        page.locator('.primary-nav a[data-view-link="overview"]').click()
        page.locator("#overview").wait_for(state="visible")
        check(
            "local Overview retains the brand tour and example controls",
            page.locator("#overview").is_visible()
            and page.locator(".invitation-grid article").count() == 3
            and page.locator(".product-feature-grid article").count() == 6,
        )
        page.locator("[data-hero-next]").click()
        page.locator("[data-hero-approve]").click()
        page.screenshot(path=str(OUT / "desktop-overview.png"), full_page=False)
        page.locator("#story-intro").get_by_role(
            "link", name="Read our full story"
        ).click()
        page.locator("#about").wait_for(state="visible")
        check(
            "local About Us destination keeps the full project story",
            page.url.endswith("#about")
            and page.locator("#about-page-title").is_visible()
            and len(page.locator("#about").inner_text().split()) >= 700
            and page.locator("#about-now").count() == 1,
        )
        page.goto(f"{BASE}/?token={TOKEN}#story")
        check(
            "story alias opens About Us",
            page.locator("#about").is_visible(),
        )
        page.locator("[data-open-seal]").click()
        check(
            "privacy details open on demand", page.locator("#seal-dialog").is_visible()
        )
        page.locator("[data-close-seal]").last.click()
        page.locator('.primary-nav a[data-view-link="kit"]').click()
        page.locator("#kit").wait_for(state="visible")
        check(
            "local Starter Kit preserves the installed workspace path",
            page.locator("#kit").is_visible()
            and "running on this computer" in page.locator("#kit").inner_text()
            and page.locator("[data-engine]").count() == 0,
        )
        page.goto(f"{BASE}/?token={TOKEN}#stage")
        check(
            "Stage Studio alias retains the live workspace",
            page.locator("#operate").is_visible(),
        )
        page.get_by_role("button", name="Take the tour").click()
        check("tour opens", page.locator("#tour-dialog").is_visible())
        page.get_by_role("button", name="Next").click()
        page.get_by_role("button", name="Next").click()
        page.get_by_role("button", name="Open field guide").click()
        page.locator("#learn").wait_for(state="visible")
        check("tour deep-links to guide", page.locator("#learn").is_visible())
        page.locator("[data-model-step='layer']").click()
        check(
            "architecture detail changes",
            page.locator('[data-model-panel="layer"]').is_visible(),
        )
        page.get_by_role("button", name="Place & press").click()
        check(
            "scenario prompt changes",
            "spatial button" in page.locator("#scenario-prompt").inner_text(),
        )
        page.locator('[data-capability-filter="control"]').click()
        check(
            "capability filter works",
            page.locator('[data-capability="observe"]').first.is_hidden()
            and page.locator('[data-capability="control"]').first.is_visible(),
        )
        check(
            "local setup guide remains available",
            page.locator("#setup").is_visible()
            and "Download, install, and make your first change."
            in page.locator("#setup").inner_text(),
        )
        page.locator("#build-target").select_option("a spatial button")
        check(
            "prompt builder updates",
            "a spatial button" in page.locator("#generated-prompt").inner_text(),
        )
        page.locator("#mental-model").scroll_into_view_if_needed()
        page.screenshot(path=str(OUT / "desktop-guide.png"), full_page=False)
        page.locator('a[data-view-link="festival"]').first.click()
        page.get_by_role("button", name="03 Pair").click()
        check(
            "journey detail changes",
            page.locator('[data-journey-panel="pair"]').is_visible(),
        )
        page.get_by_role("tab", name="Half-day studio").click()
        check(
            "format syncs planner",
            page.locator("#planner-format").input_value() == "half",
        )
        page.locator("#participant-count").fill("25")
        page.locator("#participant-count").dispatch_event("input")
        check(
            "planner computes pairs facilitators spares",
            page.locator("#teams-output").inner_text() == "13"
            and page.locator("#facilitators-output").inner_text() == "4"
            and page.locator("#devices-output").inner_text() == "15",
        )
        page.locator(".wisdom-card").first.evaluate("e=>e.open=true")
        page.locator(".wisdom-card").first.locator('[data-wisdom="best"]').click()
        check(
            "wisdom scenario gives feedback",
            "Stop immediately" in page.locator(".wisdom-feedback").first.inner_text(),
        )
        page.screenshot(path=str(OUT / "desktop-festival.png"), full_page=True)
        page.locator("[data-theme-toggle]").click()
        check(
            "dark theme applies",
            page.evaluate("document.documentElement.dataset.theme") == "dark",
        )
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(f"{BASE}/?token={TOKEN}#operate")
        page.wait_for_timeout(300)
        check(
            "mobile bottom navigation visible",
            page.locator(".sidebar").is_visible()
            and page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),
        )
        page.evaluate("scrollTo(0,0)")
        page.screenshot(path=str(OUT / "mobile-operate.png"), full_page=False)
        page.locator('a[data-view-link="learn"]').last.click()
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT / "mobile-guide.png"), full_page=False)
        check(
            "mobile guide has no page overflow",
            page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),
        )
        page.emulate_media(reduced_motion="reduce")
        check(
            "reduced motion is honored",
            page.locator(".flow-line").first.evaluate(
                "e=>getComputedStyle(e).animationDuration"
            )
            in ("1e-05s", "0.00001s"),
        )
        page.goto(f"{BASE}/?token={TOKEN}#operate")
        page.locator("#task").fill("Set the status label text to STATUS: RED")
        page.locator(".start-task").click()
        page.wait_for_url(
            "**/#operate", timeout=5000
        ) if False else page.wait_for_timeout(700)
        check(
            "task creates approval card",
            page.get_by_role("heading", name="Needs your approval").is_visible(),
        )
        page.get_by_role("button", name="Approve: Change the status label").click()
        page.wait_for_timeout(700)
        check(
            "approval reaches result",
            "Approved in browser review" in page.locator("#operate").inner_text(),
        )
        check("no browser JavaScript errors", not errors)
        (OUT / "browser-errors.json").write_text(
            json.dumps(errors, indent=2), encoding="utf-8"
        )
        browser.close()
finally:
    server.shutdown()
failures = [c for c in checks if not c["pass"]]
(OUT / "results.json").write_text(
    json.dumps({"checks": checks, "failures": len(failures)}, indent=2),
    encoding="utf-8",
)
print(
    f"UX_BROWSER_RESULT {'PASS' if not failures else 'FAIL'} checks={len(checks)} failures={len(failures)}"
)
raise SystemExit(1 if failures else 0)
