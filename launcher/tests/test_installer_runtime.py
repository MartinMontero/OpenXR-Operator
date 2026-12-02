from __future__ import annotations

import threading
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest
from wonderworks_launcher.config import (
    REQUIRED_KIT_FILES,
    LauncherConfig,
    LauncherError,
)
from wonderworks_launcher.installer import Installer
from wonderworks_launcher.runtime import WonderworksRuntime


def kit_archive(path: Path) -> Path:
    with zipfile.ZipFile(path, "w") as bundle:
        for name in REQUIRED_KIT_FILES:
            bundle.writestr(name, b"test")
    return path


def test_app_only_install_is_restartable_and_preserves_kit(tmp_path: Path) -> None:
    root = tmp_path / "install"
    config = LauncherConfig(root)
    with patch.object(Installer, "_sync_app"), patch("shutil.disk_usage") as disk:
        disk.return_value.free = 20 * 1024**3
        result = Installer(
            config,
            include_ai=False,
            desktop_shortcut=False,
            bundle=kit_archive(tmp_path / "kit.zip"),
        ).run()
        assert result.kit_installed and not result.ai_ready
        marker = root / "app/demo_project/keep-me.txt"
        marker.write_text("user work")
        Installer(
            config,
            include_ai=False,
            desktop_shortcut=False,
            bundle=tmp_path / "kit.zip",
        ).run()
        assert marker.read_text() == "user work"


def test_installer_refuses_to_overwrite_unrelated_folder(tmp_path: Path) -> None:
    (tmp_path / "personal.txt").write_text("keep")
    with pytest.raises(LauncherError, match="already contains"):
        Installer(
            LauncherConfig(tmp_path),
            desktop_shortcut=False,
            bundle=kit_archive(tmp_path / "kit.zip"),
        ).run()
    assert (tmp_path / "personal.txt").read_text() == "keep"


def test_runtime_requires_finished_ai(tmp_path: Path) -> None:
    runtime = WonderworksRuntime(
        LauncherConfig(tmp_path), lambda *args: None, threading.Event()
    )
    with pytest.raises(LauncherError, match="Finish AI setup"):
        runtime.open()


def test_runtime_reuses_authenticated_ui_without_starting_processes(
    tmp_path: Path,
) -> None:
    config = LauncherConfig(tmp_path, ai_ready=True)
    (tmp_path / "state").mkdir()
    (tmp_path / "state/ui-token").write_text("a-very-private-ui-token")
    opened = []
    runtime = WonderworksRuntime(
        config, lambda *args: None, threading.Event(), opened.append
    )
    with (
        patch.object(runtime, "_ui_ready", return_value=True),
        patch("wonderworks_launcher.runtime.OllamaService") as service,
    ):
        url = runtime.open()
    assert url.startswith("http://127.0.0.1:5000/?token=")
    assert opened == [url]
    service.assert_not_called()


def test_runtime_rejects_an_unrelated_ui_service(tmp_path: Path) -> None:
    config = LauncherConfig(tmp_path, ai_ready=True)
    runtime = WonderworksRuntime(
        config, lambda *args: None, threading.Event(), lambda url: None
    )
    with (
        patch.object(runtime, "_ui_ready", return_value=False),
        patch("wonderworks_launcher.runtime.port_open", return_value=True),
        pytest.raises(LauncherError, match="Another app"),
    ):
        runtime.open()
