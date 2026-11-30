"""Static and Flask-rendered accessibility invariants for the operator UI.

These checks complement, rather than replace, keyboard and assistive-technology
passes in a real browser.
"""

from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import TypeVar, cast

import pytest

from openxr_operator.approval import PlainLanguageDiff
from openxr_operator.ui.app import create_app
from openxr_operator.ui.runtime import ApprovalRequest, UIRuntime

T = TypeVar("T")
Attributes = dict[str, str | None]
Element = tuple[str, Attributes]
UI_ROOT = Path(__file__).parents[1] / "src" / "openxr_operator" / "ui"
STYLE_PATH = UI_ROOT / "static" / "style.css"


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.elements: list[Element] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.elements.append((tag, dict(attrs)))


class _Runtime:
    """Read-only runtime sufficient for rendering; no worker or engine needed."""

    def __init__(self, state: str, pending: tuple[ApprovalRequest, ...]) -> None:
        self._pending = pending
        self._status: dict[str, object] = {
            "state": state,
            "task": "Make the status label red",
            "summary": "",
            "error": "Example failure" if state == "error" else "",
            "pending": [request.id for request in pending],
        }

    def status(self) -> dict[str, object]:
        return self._status

    def pending(self) -> list[ApprovalRequest]:
        return list(self._pending)


def _approval(request_id: str, title: str) -> ApprovalRequest:
    return ApprovalRequest(
        id=request_id,
        task="Make the status label red",
        diff=PlainLanguageDiff(
            title=title,
            lines=("Set StatusLabel.modulate to red",),
            rationale="This makes the status easier to identify.",
            action={"action": "set_property"},
        ),
    )


def _render(state: str = "idle", pending: tuple[ApprovalRequest, ...] = ()) -> str:
    runtime = cast(UIRuntime, _Runtime(state, pending))
    app = create_app(runtime, ui_token="secret")
    app.config["TESTING"] = True
    response = app.test_client().get("/?token=secret")
    assert response.status_code == 200
    return response.get_data(as_text=True)


def _parse(page: str) -> list[Element]:
    parser = _PageParser()
    parser.feed(page)
    return parser.elements


def _only(items: list[T]) -> T:
    assert len(items) == 1
    return items[0]


def _elements(page: list[Element], tag: str) -> list[Attributes]:
    return [attrs for element_tag, attrs in page if element_tag == tag]


def _declarations(selector: str) -> dict[str, str]:
    """Return cascaded declarations from simple, non-nested CSS rules."""
    css = STYLE_PATH.read_text(encoding="utf-8")
    declarations: dict[str, str] = {}
    found = False
    for match in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        selectors = {part.strip() for part in match.group(1).split(",")}
        if selector in selectors:
            found = True
            declarations.update(
                {
                    name.strip(): value.strip()
                    for name, value in (
                        declaration.split(":", 1)
                        for declaration in match.group(2).split(";")
                        if declaration.strip()
                    )
                }
            )
    if found:
        return declarations
    raise AssertionError(f"missing CSS rule for {selector}")


def _property(selector: str, name: str) -> str:
    value = _declarations(selector)[name]
    variable = re.fullmatch(r"var\((--[a-z-]+)\)", value)
    if variable:
        value = _declarations(":root")[variable.group(1)]
    assert re.fullmatch(r"#[0-9a-fA-F]{6}", value), (selector, name, value)
    return value


def _relative_luminance(color: str) -> float:
    channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(first: str, second: str) -> float:
    light, dark = sorted(
        (_relative_luminance(first), _relative_luminance(second)), reverse=True
    )
    return (light + 0.05) / (dark + 0.05)


def test_idle_task_form_has_native_semantics_and_logical_tab_order() -> None:
    page = _parse(_render())

    assert _only(_elements(page, "html")).get("lang") == "en"
    assert len(_elements(page, "main")) == 1
    form = _only(
        [attrs for attrs in _elements(page, "form") if attrs.get("action") == "/task"]
    )
    assert form.get("method") == "post"

    textarea = _only(_elements(page, "textarea"))
    assert textarea.get("id") == "task"
    assert textarea.get("name") == "task"
    assert "tabindex" not in textarea
    assert _only(_elements(page, "label")).get("for") == textarea["id"]

    button = _only(_elements(page, "button"))
    assert button.get("type") == "submit"
    assert "disabled" not in button
    assert "tabindex" not in button
    hidden = _only(_elements(page, "input"))
    assert hidden.get("type") == "hidden"
    assert (hidden.get("name"), hidden.get("value")) == ("token", "secret")

    focusable = [
        (tag, attrs.get("id"), attrs.get("class"))
        for tag, attrs in page
        if tag in {"textarea", "button"}
    ]
    assert focusable == [("textarea", "task", None), ("button", None, None)]


def test_running_status_is_named_atomically_and_spinner_is_decorative() -> None:
    page = _parse(_render(state="running"))

    status = _only(
        [attrs for attrs in _elements(page, "p") if attrs.get("role") == "status"]
    )
    assert status.get("aria-live") == "polite"
    assert status.get("aria-atomic") == "true"
    spinner = _only(_elements(page, "span"))
    assert spinner.get("class") == "spinner"
    assert spinner.get("aria-hidden") == "true"

    start = _only(_elements(page, "button"))
    assert start.get("type") == "submit"
    assert "disabled" in start  # Native disabled state is exposed by the browser.


def test_approval_controls_have_contextual_names_and_preserve_decision_fields() -> None:
    first = _approval("request-one", "Move the status label")
    second = _approval("request-two", "Resize the status label")
    page = _parse(_render(pending=(first, second)))

    buttons = _elements(page, "button")
    assert [
        (attrs.get("type"), attrs.get("class"), attrs.get("aria-label"))
        for attrs in buttons
    ] == [
        ("submit", None, None),
        ("submit", "approve", "Approve: Move the status label"),
        ("submit", "reject", "Reject: Move the status label"),
        ("submit", "approve", "Approve: Resize the status label"),
        ("submit", "reject", "Reject: Resize the status label"),
    ]
    assert all("tabindex" not in attrs for attrs in buttons)

    forms = _elements(page, "form")
    assert [attrs.get("action") for attrs in forms] == [
        "/task",
        "/approve",
        "/approve",
        "/approve",
        "/approve",
    ]
    assert all(attrs.get("method") == "post" for attrs in forms)
    hidden_fields = [
        (attrs.get("name"), attrs.get("value"))
        for attrs in _elements(page, "input")
        if attrs.get("type") == "hidden"
    ]
    assert hidden_fields == [
        ("token", "secret"),
        ("token", "secret"),
        ("id", "request-one"),
        ("approved", "1"),
        ("token", "secret"),
        ("id", "request-one"),
        ("approved", "0"),
        ("token", "secret"),
        ("id", "request-two"),
        ("approved", "1"),
        ("token", "secret"),
        ("id", "request-two"),
        ("approved", "0"),
    ]

    ids = [attrs["id"] for _, attrs in page if attrs.get("id") is not None]
    assert len(ids) == len(set(ids))
    for attrs in _elements(page, "section") + _elements(page, "article"):
        assert attrs.get("aria-labelledby") in ids
    assert [attrs.get("aria-labelledby") for attrs in _elements(page, "article")] == [
        "approval-1-heading",
        "approval-2-heading",
    ]
    assert [tag for tag, _ in page if tag in {"h1", "h2", "h3"}] == [
        "h1",
        "h2",
        "h2",
        "h3",
        "h3",
        "h2",
    ]


def test_markup_has_no_inline_handlers_positive_tab_order_or_external_assets() -> None:
    source = _render(pending=(_approval("request-one", "Move the status label"),))
    page = _parse(source)

    for _, attrs in page:
        assert not any(name.lower().startswith("on") for name in attrs)
        assert attrs.get("tabindex") in {None, "0"}

    for tag in ("link", "script", "img", "iframe"):
        for attrs in _elements(page, tag):
            address = attrs.get("href") if tag == "link" else attrs.get("src")
            if address is not None and tag == "link" and attrs.get("rel") == "icon":
                assert (
                    address == "data:,"
                )  # Avoid an unauthenticated /favicon.ico request.
            elif address is not None:
                assert address.startswith("/") and not address.startswith("//")
    for script in _elements(page, "script"):
        assert script.get("src", "").startswith("/static/status.js")
        assert "src" in script  # CSP script-src 'self' forbids inline JavaScript.
    stylesheet = _only(
        [attrs for attrs in _elements(page, "link") if attrs.get("rel") == "stylesheet"]
    )
    assert stylesheet.get("href") == "/static/style.css?token=secret"
    status_script = (UI_ROOT / "static" / "status.js").read_text(encoding="utf-8")
    assert "fetch(`/status?token=${encodeURIComponent(token)}`)" in status_script
    assert "statusRoot.dataset.state" in status_script
    main = _only(_elements(page, "main"))
    assert main.get("data-state") == "idle"
    assert json.loads(main["data-pending"]) == ["request-one"]


@pytest.mark.parametrize(
    ("text_selector", "background_selector"),
    [
        ("body", "body"),
        (".muted", "body"),
        (".rationale", "body"),
        (".error", "body"),
        ("textarea", "textarea"),
        ("textarea::placeholder", "textarea"),
        ("textarea:disabled", "textarea:disabled"),
        ("button", "button"),
        ("button", "button:hover:not(:disabled)"),
        ("button.approve", "button.approve"),
        ("button.approve", "button.approve:hover:not(:disabled)"),
        ("button.reject", "button.reject"),
        ("button.reject", "button.reject:hover:not(:disabled)"),
        ("button:disabled", "button:disabled"),
    ],
)
def test_normal_hover_and_disabled_text_meets_wcag_aa(
    text_selector: str, background_selector: str
) -> None:
    foreground = _property(text_selector, "color")
    background = _property(background_selector, "background")
    assert _contrast(foreground, background) >= 4.5


def test_focused_button_text_retains_wcag_aa_contrast() -> None:
    for selector in ("button", "button.approve", "button.reject"):
        assert (
            _contrast(_property(selector, "color"), _property(selector, "background"))
            >= 4.5
        )


def test_focus_indicator_is_visible_and_has_sufficient_area_and_contrast() -> None:
    for selector in ("button:focus-visible", "textarea:focus-visible"):
        declarations = _declarations(selector)
        assert declarations.get("outline-style") == "solid"
        width = declarations.get("outline-width", "")
        offset = declarations.get("outline-offset", "")
        assert width.endswith("px") and float(width[:-2]) >= 2
        assert offset.endswith("px") and float(offset[:-2]) >= 1
        assert _contrast(_property(selector, "outline-color"), "#ffffff") >= 3


def test_control_boundaries_and_hover_rules_remain_distinguishable() -> None:
    for selector in (
        "button",
        "button:hover:not(:disabled)",
        "button.approve",
        "button.approve:hover:not(:disabled)",
        "button.reject",
        "button.reject:hover:not(:disabled)",
        "button:disabled",
        "textarea",
        "textarea:hover:not(:disabled)",
        "textarea:focus-visible",
    ):
        border = _property(selector, "border-color")
        assert _contrast(border, "#ffffff") >= 3

    assert "opacity" not in _declarations("button:disabled")
    assert "pointer-events" not in _declarations("button:disabled")
