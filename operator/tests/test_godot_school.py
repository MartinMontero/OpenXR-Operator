"""Content and integration invariants for the Godot School workspace."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / "operator" / "src" / "magic_lantern" / "ui"
STATIC = UI / "static"


def _sources() -> list[dict[str, object]]:
    text = (STATIC / "school-resources.js").read_text(encoding="utf-8")
    start = text.index("window.GODOT_SCHOOL_RESOURCES = ") + len(
        "window.GODOT_SCHOOL_RESOURCES = "
    )
    end = text.index("];\n\nconst schoolContent") + 1
    return json.loads(text[start:end])


def test_source_shelf_preserves_every_framework_reference() -> None:
    sources = _sources()
    assert len(sources) == 117
    assert [source["id"] for source in sources] == list(range(1, 118))
    assert all(source["title"] for source in sources)
    assert all(
        str(source["url"]).startswith(("https://", "http://")) for source in sources
    )
    assert {source["category"] for source in sources} == {
        "engine",
        "tutorials",
        "documentation",
        "starter-kits",
        "field-guides",
        "training",
        "plugins",
        "events",
    }


def test_school_is_a_first_class_view_with_shared_navigation() -> None:
    index = (UI / "templates" / "index.html").read_text(encoding="utf-8")
    workspace = (STATIC / "workspace.js").read_text(encoding="utf-8")
    school = (UI / "templates" / "_school.html").read_text(encoding="utf-8")
    assert 'data-view-link="school"' in index
    assert 'href="#school"' in index
    assert '<use href="#i-book">' in index
    assert '{% include "_school.html" %}' in index
    assert 'school: "Godot School"' in workspace
    assert '"godot-school": "school"' in workspace
    assert 'data-view="school"' in school


def test_school_retains_progressive_disclosure_and_practical_flows() -> None:
    school = (UI / "templates" / "_school.html").read_text(encoding="utf-8")
    script = (STATIC / "school.js").read_text(encoding="utf-8")
    assert school.count("<svg") >= 3
    assert "school-persona-picker" in school
    assert "school-fit-list" in school
    assert "school-learning-loop" in school
    assert "school-native-guide" in school
    assert "school-library-search" in school
    assert 'store.set("schoolReps"' in script
    assert 'store.set("schoolPersona"' in script
    assert "data-school-copy-practice" in school


def test_public_export_includes_all_school_assets() -> None:
    builder = (ROOT / "tools" / "build_public_site.py").read_text(encoding="utf-8")
    for name in ("school.css", "school-resources.js", "school.js"):
        assert f'"{name}"' in builder
        assert (STATIC / name).is_file()
