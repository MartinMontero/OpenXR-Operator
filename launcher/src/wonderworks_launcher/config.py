"""Shared configuration for the Wonderworks double-click launcher."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

APP_NAME = "Wonderworks"
VERSION = "1.0.0"
MODEL = "qwen2.5vl:7b"
UI_PORT = 5000
GODOT_PORT = 9099
OLLAMA_PORT = 11435  # Private to Wonderworks; do not alter an existing Ollama.
REQUIRED_KIT_FILES = (
    "operator/pyproject.toml",
    "operator/uv.lock",
    "operator/src/openxr_operator/cli.py",
    "demo_project/project.godot",
    "addon/openxr_operator/plugin.cfg",
)


class LauncherError(RuntimeError):
    """An expected error that can be shown without a technical traceback."""


class SetupCancelled(LauncherError):
    pass


@dataclass
class LauncherConfig:
    install_dir: Path
    version: str = VERSION
    kit_installed: bool = False
    ai_ready: bool = False
    uv_path: str = "tools/uv/uv.exe"
    godot_path: str = "tools/godot/Godot_v4.7.1-stable_win64.exe"
    ollama_path: str = "tools/ollama/ollama.exe"
    model: str = MODEL

    @property
    def path(self) -> Path:
        return self.install_dir / "wonderworks.json"

    def save(self) -> None:
        data = asdict(self)
        data["install_dir"] = str(self.install_dir)
        atomic_json(self.path, data)


@dataclass(frozen=True)
class InstallLayout:
    root: Path

    @property
    def app(self) -> Path:
        return self.root / "app"

    @property
    def tools(self) -> Path:
        return self.root / "tools"

    @property
    def downloads(self) -> Path:
        return self.root / "downloads"

    @property
    def state(self) -> Path:
        return self.root / "state"

    @property
    def logs(self) -> Path:
        return self.root / "logs"

    def tool(self, config: LauncherConfig, kind: str) -> Path:
        relative = Path(getattr(config, f"{kind}_path"))
        if relative.is_absolute() or ".." in relative.parts:
            raise LauncherError(
                "The launcher configuration contains an unsafe tool path."
            )
        return self.root / relative


def local_app_data() -> Path:
    if os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"])
    return Path.home() / ("AppData/Local" if os.name == "nt" else ".local/share")


def default_install_dir() -> Path:
    return local_app_data() / APP_NAME


def pointer_path() -> Path:
    return local_app_data() / "Wonderworks Launcher" / "installation.json"


def atomic_json(path: Path, data: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def load_config(path: Path) -> LauncherConfig:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        root = Path(data["install_dir"]).resolve()
        if root != path.resolve().parent:
            raise ValueError("configuration belongs to another folder")
        fields = {
            key: data[key]
            for key in (
                "version",
                "kit_installed",
                "ai_ready",
                "uv_path",
                "godot_path",
                "ollama_path",
                "model",
            )
            if key in data
        }
        return LauncherConfig(install_dir=root, **fields)
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        raise LauncherError(
            "Wonderworks found a damaged settings file. Choose Repair setup to fix it."
        ) from exc


def find_installation() -> LauncherConfig | None:
    candidates = [default_install_dir() / "wonderworks.json"]
    try:
        pointer = json.loads(pointer_path().read_text(encoding="utf-8"))
        candidates.insert(0, Path(pointer["install_dir"]) / "wonderworks.json")
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        pass
    for path in candidates:
        if path.is_file():
            try:
                config = load_config(path)
                if all(
                    (config.install_dir / name).is_file()
                    for name in (
                        "app/" + REQUIRED_KIT_FILES[0],
                        "app/" + REQUIRED_KIT_FILES[3],
                    )
                ):
                    return config
            except LauncherError:
                continue
    return None


def save_pointer(config: LauncherConfig) -> None:
    atomic_json(pointer_path(), {"install_dir": str(config.install_dir)})
