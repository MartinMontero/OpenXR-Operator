from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
POWERSHELL = ROOT / "tools" / "start-magic-lantern.ps1"
POSIX = ROOT / "tools" / "start-magic-lantern.sh"


def test_launchers_keep_frozen_sync_tokens_and_dependency_help() -> None:
    for script in (POWERSHELL, POSIX):
        text = script.read_text(encoding="utf-8")
        assert "sync --frozen --project operator" in text
        assert "MAGIC_LANTERN_UI_TOKEN" in text
        assert "--magic-lantern-harness" in text
        assert "https://docs.astral.sh/uv/getting-started/installation/" in text
        assert "https://ollama.com/download" in text
        assert "https://godotengine.org/download/archive/4.7.1-stable/" in text
        assert ".magic-lantern" in text
        assert "Reusing the running operator UI" in text


def test_launchers_do_not_install_or_change_system_configuration() -> None:
    for script in (POWERSHELL, POSIX):
        text = script.read_text(encoding="utf-8").lower()
        for forbidden in (
            "winget",
            "apt-get",
            "set-itemproperty",
            "setx ",
            "npm install",
            "pip install",
        ):
            assert forbidden not in text


def test_posix_launcher_parses() -> None:
    shell = shutil.which("sh")
    if shell is None:
        pytest.skip("POSIX shell unavailable on this host")
    subprocess.run([shell, "-n", str(POSIX)], check=True)
