"""Static and Flask-rendered accessibility invariants for the redesigned UI."""

from __future__ import annotations

import json
import re
import struct
from html.parser import HTMLParser
from pathlib import Path
from typing import TypeVar, cast

from flask import render_template
from PIL import Image

from magic_lantern.approval import PlainLanguageDiff
from magic_lantern.ui.app import create_app
from magic_lantern.ui.runtime import ApprovalRequest, UIRuntime

T = TypeVar("T")
Attributes = dict[str, str | None]
Element = tuple[str, Attributes]
UI_ROOT = Path(__file__).parents[1] / "src" / "magic_lantern" / "ui"
CSS = (UI_ROOT / "static" / "style.css").read_text(encoding="utf-8")
BRAND_CSS = (UI_ROOT / "static" / "brand.css").read_text(encoding="utf-8")


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.elements: list[Element] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.elements.append((tag, dict(attrs)))


class _Runtime:
    def __init__(self, state: str, pending: tuple[ApprovalRequest, ...]) -> None:
        self._pending = pending
        self._status: dict[str, object] = {
            "state": state,
            "task": "Make the status label red",
            "summary": "",
            "error": "Example failure" if state == "error" else "",
            "pending": [r.id for r in pending],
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


def _render_public() -> str:
    runtime = cast(UIRuntime, _Runtime("idle", ()))
    app = create_app(runtime, ui_token="secret")
    with app.test_request_context("/"):
        return render_template(
            "index.html",
            status=runtime.status(),
            pending=[],
            token="",
            public=True,
        )


def _parse(page: str) -> list[Element]:
    parser = _PageParser()
    parser.feed(page)
    return parser.elements


def _only(items: list[T]) -> T:
    assert len(items) == 1, items
    return items[0]


def _elements(page: list[Element], tag: str) -> list[Attributes]:
    return [attrs for element_tag, attrs in page if element_tag == tag]


def _declarations(selector: str, stylesheet: str = CSS) -> dict[str, str]:
    match = re.search(
        r"(?:^|\})\s*" + re.escape(selector) + r"\s*\{([^{}]*)\}", stylesheet
    )
    assert match, selector
    return {
        name.strip(): value.strip()
        for name, value in (
            item.split(":", 1) for item in match.group(1).split(";") if item.strip()
        )
    }


def _theme_color(selector: str, token: str) -> str:
    value = _declarations(selector)[token]
    assert re.fullmatch(r"#[0-9a-fA-F]{6}", value), (selector, token, value)
    return value


def _luminance(color: str) -> float:
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(first: str, second: str) -> float:
    light, dark = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def test_task_form_retains_native_semantics_and_security_fields() -> None:
    page = _parse(_render())
    assert _only(_elements(page, "html")).get("lang") == "en"
    assert len(_elements(page, "main")) == 1
    form = _only([a for a in _elements(page, "form") if a.get("action") == "/task"])
    assert form.get("method") == "post"
    textarea = _only(_elements(page, "textarea"))
    assert textarea["id"] == "task"
    assert textarea["name"] == "task"
    label = _only([a for a in _elements(page, "label") if a.get("for") == "task"])
    assert label
    start = _only(
        [
            a
            for a in _elements(page, "button")
            if a.get("type") == "submit" and "start-task" in (a.get("class") or "")
        ]
    )
    assert "disabled" not in start and "tabindex" not in start
    token = [
        a
        for a in _elements(page, "input")
        if a.get("type") == "hidden" and a.get("name") == "token"
    ]
    assert token and all(a.get("value") == "secret" for a in token)
    for tag, attrs in page:
        if tag in {"input", "textarea", "button", "a", "summary", "select"}:
            assert attrs.get("tabindex") not in {"1", "2", "3", "4", "5"}


def test_running_status_is_atomic_and_spinner_is_decorative() -> None:
    page = _parse(_render(state="running"))
    status = _only(
        [a for a in _elements(page, "p") if "status-badge" in (a.get("class") or "")]
    )
    assert (
        status.get("role") == "status"
        and status.get("aria-live") == "polite"
        and status.get("aria-atomic") == "true"
    )
    spinner = _only([a for a in _elements(page, "span") if a.get("class") == "spinner"])
    assert spinner.get("aria-hidden") == "true"
    start = _only(
        [a for a in _elements(page, "button") if "start-task" in (a.get("class") or "")]
    )
    assert "disabled" in start


def test_approval_controls_keep_context_and_exact_decision_fields() -> None:
    first = _approval("request-one", "Move the status label")
    second = _approval("request-two", "Resize the status label")
    page = _parse(_render(pending=(first, second)))
    buttons = [
        a
        for a in _elements(page, "button")
        if (a.get("aria-label") or "").startswith(("Approve:", "Reject:"))
    ]
    assert [(a.get("type"), a.get("aria-label")) for a in buttons] == [
        ("submit", "Reject: Move the status label"),
        ("submit", "Approve: Move the status label"),
        ("submit", "Reject: Resize the status label"),
        ("submit", "Approve: Resize the status label"),
    ]
    forms = [a for a in _elements(page, "form") if a.get("action") == "/approve"]
    assert len(forms) == 4 and all(a.get("method") == "post" for a in forms)
    hidden = [
        (a.get("name"), a.get("value"))
        for a in _elements(page, "input")
        if a.get("type") == "hidden" and a.get("name") != "token"
    ]
    assert hidden == [
        ("id", "request-one"),
        ("approved", "0"),
        ("id", "request-one"),
        ("approved", "1"),
        ("id", "request-two"),
        ("approved", "0"),
        ("id", "request-two"),
        ("approved", "1"),
    ]
    ids = [a["id"] for _, a in page if a.get("id") is not None]
    assert len(ids) == len(set(ids))
    for attrs in _elements(page, "section") + _elements(page, "article"):
        if attrs.get("aria-labelledby"):
            assert attrs["aria-labelledby"] in ids


def test_markup_has_no_inline_handlers_positive_tab_order_or_remote_assets() -> None:
    page = _parse(_render(pending=(_approval("request-one", "Move the status label"),)))
    for tag, attrs in page:
        assert not any(name.lower().startswith("on") for name in attrs)
        assert attrs.get("tabindex") not in {"1", "2", "3", "4", "5"}
        if attrs.get("tabindex") == "-1":
            assert tag in {"main", "h2", "button"}
    for tag in ("link", "script", "img", "iframe"):
        for attrs in _elements(page, tag):
            address = attrs.get("href") if tag == "link" else attrs.get("src")
            if address is not None:
                assert address.startswith("/") and not address.startswith("//")
    scripts = [a.get("src", "") for a in _elements(page, "script")]
    assert (
        len(scripts) == 4
        and scripts[0].startswith("/static/school-resources.js")
        and scripts[1].startswith("/static/workspace.js")
        and scripts[2].startswith("/static/school.js")
        and scripts[3].startswith("/static/status.js")
    )
    main = _only(_elements(page, "main"))
    assert main.get("data-state") == "idle"
    assert json.loads(main["data-pending"]) == ["request-one"]
    status_js = (UI_ROOT / "static" / "status.js").read_text(encoding="utf-8")
    assert (
        "fetch(`/status?token=${encodeURIComponent(token)}`)" in status_js
        and "statusRoot.dataset.state" in status_js
    )


def test_public_stage_preview_keeps_csp_and_demo_boundaries() -> None:
    source = _render_public()
    page = _parse(source)
    ids = [attrs["id"] for _, attrs in page if attrs.get("id") is not None]
    assert len(ids) == len(set(ids))
    assert {
        attrs["data-view"]
        for attrs in _elements(page, "section")
        if attrs.get("data-view")
    } == {"overview", "about", "operate", "learn", "school", "festival", "kit"}
    for tag, attrs in page:
        assert not any(name.lower().startswith("on") for name in attrs)
        if tag in {"link", "script", "img", "iframe"}:
            address = attrs.get("href") if tag == "link" else attrs.get("src")
            if address is not None and not (
                tag == "link" and attrs.get("rel") == "icon"
            ):
                assert address.startswith("/") and not address.startswith("//")
    scripts = [attrs.get("src", "") for attrs in _elements(page, "script")]
    assert scripts == [
        "/static/school-resources.js",
        "/static/workspace.js",
        "/static/school.js",
        "/static/vendor/model-viewer.min.js",
        "/static/stage.js",
        "/static/stage3d.js",
    ]
    for marker in (
        "ws://",
        "wss://",
        "WebSocket(",
        "fetch(",
        'action="/task"',
        'action="/approve"',
    ):
        assert marker not in source
    for marker in (
        'id="stage-viewer"',
        'src="/assets/models/alebrije-guardian.glb"',
        'id="lantern-cue-input"',
        'data-stage-preset="alebrije"',
        'data-stage-preset="smokeship"',
        'data-stage-preset="hearth"',
        'data-stage-preset="orb"',
        'data-stage-tab="props"',
        'data-stage-tab="bts"',
        'data-stage-tab="prov"',
        "data-stage-capture",
        "data-stage-stamp",
        "data-stage-light",
        "Whole-asset tint",
        "Kimi 3D Make",
    ):
        assert marker in source
    assert 'id="stage-scene"' not in source
    stage_script = (UI_ROOT / "static" / "stage.js").read_text(encoding="utf-8")
    stage_3d_script = (UI_ROOT / "static" / "stage3d.js").read_text(encoding="utf-8")
    assert "addEventListener" in stage_script
    assert "#stage-viewer" not in stage_script
    assert "camera-orbit" in stage_3d_script
    for script in (stage_script, stage_3d_script):
        assert "new WebSocket" not in script and "fetch(" not in script


def test_guardian_asset_is_embedded_web_ready_and_double_sided() -> None:
    data = (UI_ROOT / "static" / "models" / "alebrije-guardian.glb").read_bytes()
    magic, version, declared_length = struct.unpack_from("<4sII", data)
    assert (magic, version, declared_length) == (b"glTF", 2, len(data))
    assert len(data) < 8 * 1024 * 1024
    json_length, chunk_type = struct.unpack_from("<I4s", data, 12)
    assert chunk_type == b"JSON"
    document = json.loads(data[20 : 20 + json_length])
    primitives = [
        primitive for mesh in document["meshes"] for primitive in mesh["primitives"]
    ]
    triangles = sum(
        document["accessors"][primitive["indices"]]["count"] // 3
        for primitive in primitives
    )
    assert triangles == 117_707
    assert document["images"]
    assert all(
        "bufferView" in image and "uri" not in image for image in document["images"]
    )
    assert all("uri" not in buffer for buffer in document["buffers"])
    assert all(
        material.get("doubleSided") is True for material in document["materials"]
    )


def test_workspace_contains_visual_learning_and_honest_source_boundaries() -> None:
    source = _render()
    for text in (
        "What would you like to change?",
        "A good run starts with a small, clear task.",
        "Your Godot project stays on your computer.",
        "A private password protects the connection between the two local parts.",
        "With the default local model, no remote server receives your project or its data.",
        "No device commands are sent",
        "Explore eight live XR tool groups.",
        "Magic Lantern’s native Godot 4 addon and Wire Protocol v4",
        "Physical AR passthrough and headset behavior, exact compositor output, and vendor-specific room extensions remain runtime acceptance checks",
        "Download, install, and make your first change.",
        "Try the workflow before using your own project.",
        "Godot works today. Three more engines are planned.",
        "Unity support comes after Godot and Blender.",
        "Godot 4.7.1",
        "Synthetic tracking APIs are implemented",
        "INDEPENDENT CONCEPT",
        "starting heuristic",
        "Community-designed · not a booked event",
        "Automated coverage is not physical-device acceptance.",
    ):
        assert text in source, text
    assert source.count("<svg") >= 10
    assert (
        'data-view="overview"' in source
        and 'data-view="about"' in source
        and 'data-view="operate"' in source
        and 'data-view="learn"' in source
        and 'data-view="festival"' in source
        and 'data-view="kit"' in source
    )
    assert 'role="tablist"' in source and 'aria-selected="true"' in source


def test_public_learning_content_excludes_banned_vendor_onboarding() -> None:
    prohibited = (
        "Meta XR",
        "Meta’s",
        "META REFERENCE",
        "developers.meta.com",
        "metavr mcp install",
        "metavr tools install",
        "Quest Link",
        "XR Simulator",
        "Not an official Meta event",
        "Set up Meta",
        "Unity setup",
        "Core SDK",
    )
    for source in (_render(), _render_public()):
        for marker in prohibited:
            assert marker not in source, marker
        assert 'id="setup"' in source
        assert "MAGIC LANTERN · DOWNLOAD &amp; SETUP" in source
        assert "magic-lantern-mcp" in source
        assert source.count("metavr") == 1
        assert "no <code>metavr</code> installation or configuration" in source
        assert 'id="simulator"' in source and 'id="engines"' in source
        assert "Documentation, downloads &amp; evidence" in source
        assert source.count('class="capability-card"') == 8


def test_public_engine_tabs_show_real_availability_without_task_controls() -> None:
    source = _render_public()
    page = _parse(source)
    tabs = [a for a in _elements(page, "button") if a.get("data-engine")]
    assert [(a["data-engine"], a.get("aria-selected")) for a in tabs] == [
        ("godot", "true"),
        ("blender", "false"),
        ("unity", "false"),
        ("unreal", "false"),
    ]
    assert [a.get("tabindex") for a in tabs] == [None, "-1", "-1", "-1"]
    panels = [a for a in _elements(page, "div") if a.get("data-engine-panel")]
    assert [a["data-engine-panel"] for a in panels] == [
        "godot",
        "blender",
        "unity",
        "unreal",
    ]
    assert "hidden" not in panels[0]
    assert "hidden" in panels[1] and "hidden" in panels[2] and "hidden" in panels[3]
    for tab in tabs:
        panel = _only([a for a in panels if a["id"] == tab["aria-controls"]])
        assert panel["aria-labelledby"] == tab["id"]
    for text in (
        "Godot",
        "Ready to try",
        "Blender support is being planned. It is not ready to use yet.",
        "Unity support is planned, but it is not ready to use yet.",
        "Unreal Engine support is planned, but it is not ready to use yet.",
        "Choosing this tab only shows the plan.",
        "What still needs to happen",
        "D-16",
        "D-19",
    ):
        assert text in source
    assert 'action="/task"' not in source
    assert 'action="/approve"' not in source
    assert "data-operator-status" not in source

    local = _render()
    assert "Godot is the only implemented local runtime." in local
    assert "data-engine=" not in local


def test_wonderworks_copy_is_inviting_and_keeps_the_magic_lantern_story() -> None:
    source = _render_public()
    beginner_copy = (UI_ROOT / "templates" / "_kit.html").read_text(encoding="utf-8")
    beginner_copy += (UI_ROOT / "templates" / "_product_setup.html").read_text(
        encoding="utf-8"
    )
    for jargon in (
        "checksum",
        "loopback",
        "deterministic",
        "yaml",
        "agpl",
        "mit-licensed",
        "system python",
        "path changes",
        "terminal",
        "editor bridge",
        "capability-gated",
        "local inference",
    ):
        assert jargon not in beginner_copy.lower(), jargon
    assert "ABOUT MAGIC LANTERN" in beginner_copy
    assert "candlelit glass projectors" in beginner_copy
    assert "filmmakers, artists, musicians, and dreamers" in beginner_copy
    assert source.index('id="story-intro"') < source.index('class="wonder-pillars"')


def test_overview_copy_is_plain_practical_and_keeps_important_limits() -> None:
    overview = (UI_ROOT / "templates" / "_product.html").read_text(encoding="utf-8")
    for jargon in (
        "scene tree",
        "node properties",
        "yaml",
        "junit",
        "tamper-evident",
        "local inference",
        "auto-approve",
        "capability-gated",
        "agpl",
        "mit-licensed",
        "t2/t3",
        "t1 headset",
    ):
        assert jargon not in overview.lower(), jargon
    for text in (
        "describing what you want in everyday words",
        "review each proposed change",
        "Six ways to bring your ideas to life.",
        "There is no setting that approves everything for you.",
        "Physical-headset testing is still unfinished",
        "remote debugging still fails to reconnect",
        "not an automatic video reel",
    ):
        assert text in overview, text


def test_ar_creator_workflow_is_first_class_and_honest() -> None:
    source = _render_public()
    for text in (
        "3D, AR, and VR storytelling studio",
        "Godot 3D, AR, or VR world",
        "Create for AR and VR",
        'id="ar-studio"',
        "Place new ideas in the real world.",
        "ar_starter.gd",
        "get_ar_status",
        "set_ar_blend_mode",
        "switch_to_ar()",
        "switch_to_vr()",
        "ALPHA_BLEND",
        "ADDITIVE",
        "custom_tools",
        "human approval",
        "Passthrough is hardware-dependent.",
        "they do not prove physical passthrough, plane detection, meshing, occlusion, persistent anchors",
    ):
        assert text in source, text
    assert (
        'href="https://docs.godotengine.org/en/stable/tutorials/xr/ar_passthrough.html"'
        in source
    )
    assert 'href="#ar-studio"' in source


def test_public_overview_is_brand_first_and_drops_hosting_claims() -> None:
    source = _render_public()
    page = _parse(source)
    for text in (
        "Give wings to",
        "new worlds.",
        "Gather round. Light the spark.",
        "Craft",
        "courageous realities.",
        "Six ways to bring your ideas to life.",
        "Example run · not a live session",
        "Use the private helper, or choose another supported setup.",
        "Your first new world starts with",
        "This website is a preview; it cannot open your 3D world or change your files.",
        "ABOUT MAGIC LANTERN",
        "free, open-source creative project",
        "Read our full story",
        "The Field Guide walks you through setup",
        "Interactive example · not a live Godot session",
        "not a legal ownership certificate",
    ):
        assert text in source
    assert (
        len([a for a in _elements(page, "span") if a.get("class") == "feature-tag"])
        == 6
    )
    assert 'id="product-preview"' in source and 'id="get-started"' in source
    assert 'class="hosting-grid"' not in source
    assert 'class="hosting-notice"' not in source


def test_about_us_is_a_complete_navigable_story_not_an_intro_paragraph() -> None:
    source = _render_public()
    about = (UI_ROOT / "templates" / "_about.html").read_text(encoding="utf-8")
    visible_text = re.sub(r"<[^>]+>", " ", about)
    assert len(re.findall(r"\b[\w’'-]+\b", visible_text)) >= 800
    assert 'aria-label="About Us"' in source
    assert 'href="#about" data-view-link="about"' in source
    assert 'aria-label="Our story chapters"' in about
    for chapter in (
        "about-first-light",
        "about-wish",
        "about-principles",
        "about-parts",
        "about-records",
        "about-now",
    ):
        assert f'id="{chapter}"' in about
    for text in (
        "A light in the dark.",
        "a flame inside a light-tight body",
        "2018 Oaxaca Film Festival",
        "Alebrije Worlds",
        "Tavern Studios",
        "Oaxaca’s place in the story is the film festival, not a particular tavern.",
        "Powerful creative tools, not a developer-tool maze.",
        "AI assists. You author.",
        "Consent before change.",
        "Private by default.",
        "Open enough to learn from.",
        "Stage Studio",
        "Wonderworks",
        "Field Guide",
        "Festival Lab",
        "Godot works today.",
        "No physical-headset acceptance test has been executed yet.",
        "Public examples stay examples.",
        "There is a chair here for you.",
        "Start with Wonderworks",
    ):
        assert text in about, text
    assert "names remain in folders" not in source
    assert "original name" not in source
    assert "roots in a tavern in Oaxaca" not in about
    assert "two inheritances behind the name" not in about
    assert 'class="kit-path-note"' not in source
    script = (UI_ROOT / "static" / "workspace.js").read_text(encoding="utf-8")
    assert 'about: "About Us"' in script
    assert 'story: "about"' in script
    assert '"about-us": "about"' in script
    assert 'about: "Our Story"' in script


def test_handcrafted_identity_and_guardian_artwork_have_separate_roles() -> None:
    source = _render_public()
    page = _parse(source)
    images = _elements(page, "img")
    hero = _only([a for a in images if a.get("class") == "hero-brand-mark"])
    kit = _only([a for a in images if a.get("class") == "card-artwork kit-crest-image"])
    first_light = _only([a for a in images if a.get("class") == "card-artwork"])
    about = _only([a for a in images if a.get("class") == "about-lantern-image"])

    assert hero["src"] == "/static/brand/magic-lantern-mark.png"
    assert hero["width"] == "1024" and hero["height"] == "1024"
    for crest in (kit, first_light):
        assert crest["src"] == "/static/brand/magic-lantern-crest-3-2.jpg"
        assert crest["width"] == "1536" and crest["height"] == "1024"
        assert crest["loading"] == "lazy"
    assert kit["alt"] and first_light["alt"] == ""
    assert about["src"] == "/static/brand/magic-lantern-emblem.jpg"
    assert about["width"] == "1400" and about["height"] == "1400"
    assert about["alt"] == "" and about["loading"] == "lazy"

    sources = [a.get("srcset") for a in _elements(page, "source")]
    assert sources.count("/static/brand/magic-lantern-mark.webp") == 1
    assert sources.count("/static/brand/magic-lantern-crest-3-2.webp") == 2
    assert sources.count("/static/brand/magic-lantern-emblem.webp") == 1
    assert "magic-lantern-3d" not in source

    guardian = _only([a for a in images if a.get("class") == "brand-approval-art"])
    assert guardian["src"] == "/static/brand/stage-guardian.webp"
    assert guardian["width"] == "1600" and guardian["height"] == "500"

    expected_sizes = {
        "magic-lantern-mark.png": (1024, 1024),
        "magic-lantern-mark.webp": (1024, 1024),
        "magic-lantern-crest-3-2.jpg": (1536, 1024),
        "magic-lantern-crest-3-2.webp": (1536, 1024),
        "magic-lantern-emblem.jpg": (1400, 1400),
        "magic-lantern-emblem.webp": (1400, 1400),
        "favicon-16.png": (16, 16),
        "favicon-32.png": (32, 32),
    }
    for name, size in expected_sizes.items():
        with Image.open(UI_ROOT / "static" / "brand" / name) as image:
            assert image.size == size
    assert (UI_ROOT / "static" / "brand" / "magic-lantern.ico").read_bytes()[
        :4
    ] == b"\0\0\1\0"
    assert 'rel="icon"' in source and 'href="data:,"' not in source


def test_local_architecture_is_explicit_and_has_no_fake_godot_xr_node() -> None:
    source = _render_public()
    for text in (
        "Godot editor",
        "Running Godot project",
        "Magic Lantern add-on",
        "Magic Lantern app",
        "Token-checked WebSocket",
        "127.0.0.1",
        "OpenXR",
        "Stage Studio",
        "MCP client",
        "No auto-approve",
    ):
        assert text in source
    assert "GODOT XR" not in source
    assert 'class="arch-node runtime"' not in source
    assert 'id="arch-arrow"' not in source


def test_each_learning_scenario_has_distinct_high_definition_practical_artwork() -> (
    None
):
    source = _render_public()
    page = _parse(source)
    art = _only([a for a in _elements(page, "img") if a.get("id") == "scenario-art"])
    assert art["src"] == "/static/brand/scenario-menu.webp"
    assert art["width"] == "2400" and art["height"] == "1350"
    assert art["data-scenario-art"] == "menu"
    assert "Comfort mode toggle" in str(art["alt"])
    assert "No device commands are sent" in str(art["alt"])
    assert 'class="controller-body"' not in source

    script = (UI_ROOT / "static" / "workspace.js").read_text(encoding="utf-8")
    assert "art.dataset.scenarioArt !== scenarioName" in script
    assert "art.alt = scenario.alt" in script
    brand = UI_ROOT / "static" / "brand"
    expected_details = {
        "menu": "Comfort OFF before with ON after",
        "place": "12-sample 0.60-second move",
        "room": "object bottom and tabletop height at 1.12 meters",
    }
    for scenario, detail in expected_details.items():
        filename = f"scenario-{scenario}.webp"
        assert f'{scenario}: {{ art: "{filename}"' in script
        assert detail in script
        with Image.open(brand / filename) as image:
            assert image.format == "WEBP"
            assert image.size == (2400, 1350)
    assert not (brand / "xr-interaction.webp").exists()


def test_engine_tabs_use_accessible_keyboard_wiring_and_local_persistence() -> None:
    script = (UI_ROOT / "static" / "workspace.js").read_text(encoding="utf-8")
    assert 'wireTabs("[data-engine]", "[data-engine-panel]", "engine"' in script
    assert 'store.set("engine", engine)' in script
    assert 'store.get("engine", "godot")' in script
    assert 'event.key === "ArrowRight"' in script
    assert 'event.key === "Home"' in script and 'event.key === "End"' in script


def test_light_and_dark_semantic_color_pairs_meet_wcag_aa() -> None:
    themes = (":root", '[data-theme="dark"]')
    pairs = (
        ("ink", "bg"),
        ("ink", "surface"),
        ("muted", "bg"),
        ("muted", "surface"),
        ("faint", "surface"),
        ("brand", "surface"),
        ("brand", "brand-soft"),
        ("on-brand", "brand"),
        ("accent", "surface"),
        ("accent", "accent-soft"),
        ("warning", "warning-soft"),
        ("danger", "danger-soft"),
        ("nav-muted", "nav"),
    )
    for theme in themes:
        for foreground, background in pairs:
            ratio = _contrast(
                _theme_color(theme, "--" + foreground),
                _theme_color(theme, "--" + background),
            )
            assert ratio >= 4.5, (theme, foreground, background, ratio)
        assert (
            _contrast(
                _theme_color(theme, "--line-strong"), _theme_color(theme, "--surface")
            )
            >= 3
        )
        assert (
            _contrast(_theme_color(theme, "--focus"), _theme_color(theme, "--surface"))
            >= 3
        )


def test_launcher_cards_keep_copy_and_actions_in_separate_grid_areas() -> None:
    card = _declarations(".kit-command-list>div", BRAND_CSS)
    copy = _declarations(".kit-command-list>div>p", BRAND_CSS)
    action = _declarations(".kit-command-list .button", BRAND_CSS)
    assert card["display"] == "grid"
    assert card["grid-template-columns"] == "minmax(0,1fr) auto"
    assert copy["min-width"] == "0" and copy["overflow-wrap"] == "anywhere"
    assert action["position"] == "static" and action["white-space"] == "nowrap"
    mobile = BRAND_CSS.split("@media(max-width:600px)", 1)[1]
    assert ".kit-command-list>div{grid-template-columns:1fr}" in mobile


def test_focus_motion_targets_and_responsive_navigation_are_explicit() -> None:
    focus = _declarations(":focus-visible")
    assert (
        focus["outline-style"] == "solid"
        and float(focus["outline-width"].removesuffix("px")) >= 2
        and float(focus["outline-offset"].removesuffix("px")) >= 1
    )
    controls = _declarations(".button,.icon-button")
    assert controls["min-height"] == "2.75rem"
    assert (
        "@media(prefers-reduced-motion:reduce)" in CSS
        and "animation-duration:.01ms!important" in CSS
    )
    assert (
        "@media(max-width:600px)" in CSS
        and ".primary-nav{grid-template-columns:repeat(7,minmax(0,1fr))!important}"
        in (UI_ROOT / "static" / "brand.css").read_text(encoding="utf-8")
    )
    assert "@media(prefers-color-scheme:dark)" in CSS
    assert "outline:none" not in CSS.replace("main:focus{outline:none}", "")
