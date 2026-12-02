"""One-click startup for the installed demo and authenticated Stage Studio."""

from __future__ import annotations

import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from collections.abc import Callable
from pathlib import Path

from .config import (
    GODOT_PORT,
    MODEL,
    OLLAMA_PORT,
    UI_PORT,
    InstallLayout,
    LauncherConfig,
    LauncherError,
)
from .downloads import Progress, check_cancel
from .processes import child_env, spawn
from .services import OllamaService, port_open


class WonderworksRuntime:
    def __init__(
        self,
        config: LauncherConfig,
        report: Progress,
        cancel: threading.Event,
        browser: Callable[[str], object] | None = None,
    ):
        self.config = config
        self.layout = InstallLayout(config.install_dir)
        self.report = report
        self.cancel = cancel
        self.browser = browser or webbrowser.open
        self.ui_base = f"http://127.0.0.1:{UI_PORT}"

    def open(self) -> str:
        if not self.config.ai_ready:
            raise LauncherError(
                "Private AI setup is not finished. Choose Finish AI setup first."
            )
        token = self._ui_token()
        url = self.ui_base + "/?token=" + urllib.parse.quote(token)
        if self._ui_ready(token):
            self.browser(url)
            return url
        if port_open(UI_PORT):
            raise LauncherError(
                "Another app is using Stage Studio's port. Close that app, then choose Open Wonderworks again."
            )
        ollama = OllamaService(self.layout, self.config, self.report, self.cancel)
        ollama.ensure_running()
        if not ollama.has_model():
            raise LauncherError(
                "The private AI model is missing. Choose Repair setup to resume it."
            )
        engine_token = self._start_godot()
        self._start_ui(engine_token, token)
        self.browser(url)
        return url

    def _ui_token(self) -> str:
        path = self.layout.state / "ui-token"
        if path.is_file():
            token = path.read_text(encoding="utf-8").strip()
            if len(token) >= 16:
                return token
        token = secrets.token_urlsafe(48)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(token + "\n", encoding="utf-8")
        return token

    def _status_url(self, token: str) -> str:
        return self.ui_base + "/status?token=" + urllib.parse.quote(token)

    def _ui_ready(self, token: str) -> bool:
        try:
            with urllib.request.urlopen(
                self._status_url(token), timeout=1.5
            ) as response:
                return response.status == 200
        except (OSError, urllib.error.URLError):
            return False

    def _uv_env(self) -> dict[str, str]:
        env = child_env()
        env["UV_CACHE_DIR"] = str(self.layout.state / "uv-cache")
        env["UV_PYTHON_INSTALL_DIR"] = str(self.layout.state / "uv-python")
        env["UV_NO_PROGRESS"] = "1"
        return env

    @property
    def managed_engine_token(self) -> Path:
        return (
            self.layout.state
            / "godot-appdata"
            / "Godot"
            / "app_userdata"
            / "Magic Lantern Demo Project"
            / "magic_lantern.token"
        )

    def _valid_engine_token(self, candidate: Path) -> bool:
        if (
            not candidate.is_file()
            or len(candidate.read_text(encoding="utf-8").strip()) != 64
        ):
            return False
        uv = self.layout.tool(self.config, "uv")
        code = (
            "from pathlib import Path;import sys;"
            "from magic_lantern.godot_driver import GodotDriver,read_token;"
            "d=GodotDriver();d.connect(token=read_token(Path(sys.argv[1])));d.close()"
        )
        process = spawn(
            [
                str(uv),
                "run",
                "--frozen",
                "--project",
                "operator",
                "python",
                "-c",
                code,
                str(candidate),
            ],
            cwd=self.layout.app,
            env=self._uv_env(),
            log=self.layout.logs / "engine-check.log",
            wait=self.cancel,
            timeout=30,
        )
        return process.returncode == 0

    def _start_godot(self) -> Path:
        self.report("stage", "Opening the included Godot demo…", None)
        if port_open(GODOT_PORT):
            candidates = [self.managed_engine_token]
            import os

            if os.environ.get("APPDATA"):
                candidates.append(
                    Path(os.environ["APPDATA"])
                    / "Godot"
                    / "app_userdata"
                    / "Magic Lantern Demo Project"
                    / "magic_lantern.token"
                )
            for candidate in candidates:
                if self._valid_engine_token(candidate):
                    return candidate
            raise LauncherError(
                "Another Godot project is using the demo connection. Close it, then choose Open Wonderworks again."
            )
        godot = self.layout.tool(self.config, "godot")
        if not godot.is_file():
            raise LauncherError("Godot is missing. Choose Repair setup.")
        env = self._uv_env()
        env["APPDATA"] = str(self.layout.state / "godot-appdata")
        env["LOCALAPPDATA"] = str(self.layout.state / "godot-local")
        process = spawn(
            [
                str(godot),
                "--path",
                str(self.layout.app / "demo_project"),
                "--audio-driver",
                "Dummy",
                "--log-file",
                str(self.layout.logs / "godot-engine.log"),
                "--magic-lantern-harness",
            ],
            cwd=self.layout.app,
            env=env,
            log=self.layout.logs / "godot.log",
        )
        for _ in range(300):
            check_cancel(self.cancel)
            if (
                self.managed_engine_token.is_file()
                and port_open(GODOT_PORT)
                and self._valid_engine_token(self.managed_engine_token)
            ):
                return self.managed_engine_token
            if process.poll() is not None:
                break
            time.sleep(0.4)
        raise LauncherError(
            "The Godot demo did not become ready. Choose Retry, or open godot.log from the setup logs."
        )

    def _start_ui(self, engine_token: Path, token: str) -> None:
        self.report("stage", "Opening your private Stage Studio…", None)
        uv = self.layout.tool(self.config, "uv")
        env = self._uv_env()
        env["MAGIC_LANTERN_UI_TOKEN"] = token
        process = spawn(
            [
                str(uv),
                "run",
                "--frozen",
                "--project",
                "operator",
                "magic-lantern",
                "ui",
                "--project",
                "demo_project",
                "--token-file",
                str(engine_token),
                "--model",
                MODEL,
                "--model-host",
                f"http://127.0.0.1:{OLLAMA_PORT}",
                "--runs-dir",
                str(self.layout.state / "runs"),
            ],
            cwd=self.layout.app,
            env=env,
            log=self.layout.logs / "stage-studio.log",
        )
        for _ in range(225):
            check_cancel(self.cancel)
            if self._ui_ready(token):
                return
            if process.poll() is not None:
                break
            time.sleep(0.4)
        raise LauncherError(
            "Stage Studio could not connect to the demo and private AI. Choose Retry; details are in stage-studio.log."
        )
