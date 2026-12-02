from __future__ import annotations

import hashlib
import json
import stat
import threading
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest
from wonderworks_launcher.config import (
    LauncherConfig,
    LauncherError,
    find_installation,
    load_config,
    save_pointer,
)
from wonderworks_launcher.downloads import DownloadSpec, download, safe_extract_zip


def archive(path: Path, entries: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w") as bundle:
        for name, content in entries.items():
            bundle.writestr(name, content)
    return path


def test_config_round_trip_and_custom_location_pointer(tmp_path: Path) -> None:
    with patch.dict("os.environ", {"LOCALAPPDATA": str(tmp_path / "local")}):
        root = tmp_path / "chosen" / "Wonder works"
        config = LauncherConfig(root, kit_installed=True, ai_ready=True)
        config.save()
        assert load_config(config.path).install_dir == root.resolve()
        save_pointer(config)
        (root / "app/operator").mkdir(parents=True)
        (root / "app/operator/pyproject.toml").write_text("")
        (root / "app/demo_project").mkdir()
        (root / "app/demo_project/project.godot").write_text("")
        assert find_installation().install_dir == root.resolve()


def test_config_rejects_moved_or_mismatched_file(tmp_path: Path) -> None:
    path = tmp_path / "wonderworks.json"
    path.write_text(json.dumps({"install_dir": str(tmp_path / "elsewhere")}))
    with pytest.raises(LauncherError, match="damaged settings"):
        load_config(path)


def test_safe_zip_extraction(tmp_path: Path) -> None:
    bundle = archive(tmp_path / "kit.zip", {"folder/file.txt": b"safe"})
    safe_extract_zip(bundle, tmp_path / "out")
    assert (tmp_path / "out/folder/file.txt").read_bytes() == b"safe"


@pytest.mark.parametrize("name", ["../escape.txt", "/absolute.txt", "C:/drive.txt"])
def test_zip_traversal_is_rejected(tmp_path: Path, name: str) -> None:
    bundle = archive(tmp_path / "bad.zip", {name: b"bad"})
    with pytest.raises(LauncherError, match="unsafe path"):
        safe_extract_zip(bundle, tmp_path / "out")
    assert not (tmp_path / "escape.txt").exists()


def test_zip_symlink_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "link.zip"
    with zipfile.ZipFile(path, "w") as bundle:
        info = zipfile.ZipInfo("link")
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        bundle.writestr(info, "target")
    with pytest.raises(LauncherError, match="unsafe path"):
        safe_extract_zip(path, tmp_path / "out")


class FakeResponse:
    def __init__(self, payload: bytes, status: int, start: int = 0):
        self.payload = payload
        self.status = status
        self.start = start
        self.headers = {"Content-Length": str(len(payload))}

    def read(self, size: int) -> bytes:
        data, self.payload = self.payload[:size], self.payload[size:]
        return data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None


def test_download_resumes_partial_file_and_verifies_hash(tmp_path: Path) -> None:
    payload = b"wonderworks" * 10000
    spec = DownloadSpec(
        "Test",
        "tool.zip",
        "https://example.test/tool",
        hashlib.sha256(payload).hexdigest(),
    )
    destination = tmp_path / "tool.zip"
    partial = destination.with_suffix(".zip.part")
    partial.write_bytes(payload[:50])
    seen = {}

    def open_url(request, timeout):
        seen["range"] = request.headers.get("Range")
        assert seen["range"] == "bytes=50-"
        return FakeResponse(payload[50:], 206)

    events = []
    with patch("urllib.request.urlopen", open_url):
        assert (
            download(
                spec,
                destination,
                lambda *event: events.append(event),
                threading.Event(),
            )
            == destination
        )
    assert destination.read_bytes() == payload
    assert not partial.exists()
    assert events[-1][0] == "check"


def test_download_hash_failure_removes_untrusted_file(tmp_path: Path) -> None:
    spec = DownloadSpec("Test", "bad.zip", "https://example.test/bad", "0" * 64)
    with (
        patch(
            "urllib.request.urlopen", lambda *args, **kwargs: FakeResponse(b"bad", 200)
        ),
        pytest.raises(LauncherError, match="security check"),
    ):
        download(spec, tmp_path / "bad.zip", lambda *args: None, threading.Event())
    assert not (tmp_path / "bad.zip.part").exists()
