from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC_PAGE = ROOT / "cloud" / "public" / "index.html"
DOWNLOAD_URL = (
    "https://github.com/MartinMontero/OpenXR-Operator/releases/latest/"
    "download/WonderworksSetup.exe"
)


def test_starter_kit_offers_a_direct_double_click_windows_download() -> None:
    page = PUBLIC_PAGE.read_text(encoding="utf-8")
    kit = page.split('<section class="view kit-view"', 1)[1]

    assert DOWNLOAD_URL in kit
    assert "Download for Windows" in kit
    assert "Coding experience, developer tools, a GitHub account" in kit
    assert "One download. No commands to type. No account to create." in kit
    assert "WonderworksSetup.exe" in kit


def test_primary_godot_setup_does_not_require_manual_commands() -> None:
    page = PUBLIC_PAGE.read_text(encoding="utf-8")
    panel = page.split('id="panel-engine-godot"', 1)[1].split(
        'id="panel-engine-blender"', 1
    )[0]

    assert "One download. No commands to type. No account to create." in panel
    assert "Download for Windows" in panel
    assert "powershell -ExecutionPolicy" not in panel.lower()
    assert "git clone" not in panel.lower()
    assert "uv sync" not in panel.lower()


def test_manual_commands_are_available_but_not_the_primary_guide_path() -> None:
    page = PUBLIC_PAGE.read_text(encoding="utf-8")
    guide = page.split('<section class="guide-section" id="setup"', 1)[1].split(
        '<section class="guide-section" id="simulator"', 1
    )[0]

    assert "Download Wonderworks for Windows" in guide
    assert "Advanced: manual setup and macOS / Linux" in guide
    assert '<details class="product-limits manual-setup">' in guide
    assert "powershell -ExecutionPolicy Bypass" in guide
