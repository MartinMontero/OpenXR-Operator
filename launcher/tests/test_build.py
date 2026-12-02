from __future__ import annotations

import zipfile
from pathlib import Path

from wonderworks_launcher.config import REQUIRED_KIT_FILES


def test_embedded_kit_contains_runtime_and_not_developer_environments(
    tmp_path: Path,
) -> None:
    from launcher.build import build_kit

    bundle = build_kit(tmp_path / "kit.zip")
    with zipfile.ZipFile(bundle) as archive:
        names = set(archive.namelist())
    for required in REQUIRED_KIT_FILES:
        assert required in names
    assert "demo_project/magic_lantern_harness.gd.uid" in names
    assert "LICENSE" in names
    assert not any("/.venv/" in name or "__pycache__" in name for name in names)
    assert len(names) == len(set(names))


def test_build_is_deterministic(tmp_path: Path) -> None:
    from launcher.build import build_kit

    first = build_kit(tmp_path / "one.zip").read_bytes()
    second = build_kit(tmp_path / "two.zip").read_bytes()
    assert first == second
