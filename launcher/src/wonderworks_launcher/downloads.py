"""Verified, resumable downloads and safe archive extraction."""

from __future__ import annotations

import hashlib
import os
import shutil
import stat
import threading
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from .config import LauncherError, SetupCancelled

Progress = Callable[[str, str, float | None], None]


@dataclass(frozen=True)
class DownloadSpec:
    name: str
    filename: str
    url: str
    sha256: str


UV = DownloadSpec(
    "App package manager",
    "uv.zip",
    "https://github.com/astral-sh/uv/releases/download/0.13.12/uv-x86_64-pc-windows-msvc.zip",
    "12c4aa5774d2924cbc8b9b7a6b351951f9dfc5d7f11995742ed558434114bd1d",
)
GODOT = DownloadSpec(
    "Godot 4.7.1",
    "godot.zip",
    "https://github.com/godotengine/godot/releases/download/4.7.1-stable/Godot_v4.7.1-stable_win64.exe.zip",
    "c7a289051eaefb460b0106b60e9cd5bee0ef55fd102dcb2bed1eb356cf3d90a1",
)
OLLAMA = DownloadSpec(
    "Private AI engine (large download)",
    "ollama.zip",
    "https://github.com/ollama/ollama/releases/download/v0.40.19/ollama-windows-amd64.zip",
    "0114b9f103d783b96f14390cf7f11d0fa360040b3ee9941f370fdee503cca308",
)


def check_cancel(cancel: threading.Event) -> None:
    if cancel.is_set():
        raise SetupCancelled(
            "Setup was cancelled. Your completed downloads are kept for next time."
        )


def file_sha256(path: Path, cancel: threading.Event) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            check_cancel(cancel)
            digest.update(chunk)
    return digest.hexdigest()


def human_size(value: int) -> str:
    units = ("MB", "GB")
    amount = value / (1024 * 1024)
    for unit in units:
        if amount < 1024 or unit == units[-1]:
            return f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{value} bytes"


def download(
    spec: DownloadSpec, destination: Path, report: Progress, cancel: threading.Event
) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_file():
        report("check", f"Checking {spec.name}…", None)
        if file_sha256(destination, cancel) == spec.sha256:
            return destination
        destination.unlink()
    partial = destination.with_suffix(destination.suffix + ".part")
    offset = partial.stat().st_size if partial.exists() else 0
    headers = {"User-Agent": "Wonderworks-Setup/1.0"}
    if offset:
        headers["Range"] = f"bytes={offset}-"
    request = urllib.request.Request(spec.url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            status = response.status
            if offset and status != 206:
                offset = 0  # Server cannot resume; safely start this download over.
            remaining = int(response.headers.get("Content-Length", "0"))
            total = remaining + offset if remaining else 0
            mode = "ab" if offset and status == 206 else "wb"
            if mode == "wb":
                offset = 0
            done = offset
            with partial.open(mode) as stream:
                while True:
                    check_cancel(cancel)
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    stream.write(chunk)
                    done += len(chunk)
                    fraction = done / total if total else None
                    detail = f"{human_size(done)}" + (
                        f" of {human_size(total)}" if total else ""
                    )
                    report("download", f"Downloading {spec.name} · {detail}", fraction)
    except SetupCancelled:
        raise
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise LauncherError(
            f"Could not download {spec.name}. Check your internet connection, then choose Retry. "
            "The partial download is saved so setup can resume."
        ) from exc
    report("check", f"Verifying {spec.name}…", None)
    if file_sha256(partial, cancel) != spec.sha256:
        partial.unlink(missing_ok=True)
        raise LauncherError(
            f"The {spec.name} download did not pass its security check. It was removed; choose Retry."
        )
    os.replace(partial, destination)
    return destination


def safe_extract_zip(archive: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    root = destination.resolve()
    try:
        with zipfile.ZipFile(archive) as bundle:
            for member in bundle.infolist():
                path = PurePosixPath(member.filename)
                mode = member.external_attr >> 16
                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or stat.S_ISLNK(mode)
                    or (path.parts and ":" in path.parts[0])
                ):
                    raise LauncherError(
                        "An archive contained an unsafe path. Setup stopped."
                    )
                target = (root / Path(*path.parts)).resolve()
                if root != target and root not in target.parents:
                    raise LauncherError(
                        "An archive tried to write outside the setup folder."
                    )
                if member.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(member) as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
    except zipfile.BadZipFile as exc:
        raise LauncherError(
            "A downloaded archive is damaged. Choose Retry to download it again."
        ) from exc


def find_executable(root: Path, filename: str) -> Path:
    matches = [
        p for p in root.rglob("*") if p.is_file() and p.name.lower() == filename.lower()
    ]
    if not matches:
        raise LauncherError(
            f"The package did not contain {filename}. Choose Repair setup."
        )
    return min(matches, key=lambda p: len(p.parts))
