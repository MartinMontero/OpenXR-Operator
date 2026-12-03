"""Build the self-contained WonderworksSetup.exe and its embedded starter kit.

Run from the repository root:
    uv run --project operator --with-requirements launcher/requirements-build.txt \
        python launcher/build.py
"""

from __future__ import annotations

import argparse
import os
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "launcher"
APP_ICON = (
    ROOT
    / "operator"
    / "src"
    / "magic_lantern"
    / "ui"
    / "static"
    / "brand"
    / "magic-lantern.ico"
)
EXCLUDED_PARTS = {
    ".git",
    ".godot",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "reports",
    "reports-render",
    "runs",
    ".magic-lantern",
}
EXCLUDED_SUFFIXES = {".pyc", ".log", ".tmp"}


def include(path: Path) -> bool:
    return (
        not (set(path.parts) & EXCLUDED_PARTS) and path.suffix not in EXCLUDED_SUFFIXES
    )


def kit_files():
    for folder in ("addon", "demo_project", "flows"):
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and include(path.relative_to(ROOT)):
                yield path, path.relative_to(ROOT)
    for name in ("pyproject.toml", "uv.lock"):
        path = ROOT / "operator" / name
        yield path, path.relative_to(ROOT)
    for path in sorted((ROOT / "operator" / "src").rglob("*")):
        if path.is_file() and include(path.relative_to(ROOT)):
            yield path, path.relative_to(ROOT)
    for name in ("README.md", "LICENSE", "NOTICE", "SECURITY.md"):
        path = ROOT / name
        if path.is_file():
            yield path, Path(name)


def build_kit(destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".tmp")
    with zipfile.ZipFile(
        temporary, "w", zipfile.ZIP_DEFLATED, compresslevel=9
    ) as bundle:
        for source, name in kit_files():
            info = zipfile.ZipInfo(name.as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, source.read_bytes())
    os.replace(temporary, destination)
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit-only", action="store_true")
    args = parser.parse_args()
    kit = build_kit(LAUNCHER / "build" / "wonderworks-kit.zip")
    print(f"Built starter kit: {kit} ({kit.stat().st_size / 1024**2:.1f} MB)")
    if args.kit_only:
        return
    if os.name != "nt":
        raise SystemExit("WonderworksSetup.exe must be built on 64-bit Windows.")
    from PyInstaller.__main__ import run as pyinstaller

    pyinstaller(
        [
            "--noconfirm",
            "--clean",
            "--onefile",
            "--windowed",
            "--icon",
            str(APP_ICON),
            "--name",
            "WonderworksSetup",
            "--paths",
            str(LAUNCHER / "src"),
            "--distpath",
            str(ROOT / "dist"),
            "--workpath",
            str(LAUNCHER / "build" / "pyinstaller"),
            "--specpath",
            str(LAUNCHER / "build"),
            "--add-data",
            f"{kit}{os.pathsep}.",
            str(LAUNCHER / "entrypoint.py"),
        ]
    )
    executable = ROOT / "dist" / "WonderworksSetup.exe"
    subprocess.run([str(executable), "--smoke-test"], check=True, timeout=90)
    subprocess.run([str(executable), "--gui-smoke-test"], check=True, timeout=90)
    print(f"Built and smoke-tested: {executable}")


if __name__ == "__main__":
    main()
