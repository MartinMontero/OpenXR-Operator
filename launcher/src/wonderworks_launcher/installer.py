"""Transactional, restartable Wonderworks installation."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

from .config import (
    REQUIRED_KIT_FILES,
    InstallLayout,
    LauncherConfig,
    LauncherError,
    save_pointer,
)
from .downloads import (
    GODOT,
    OLLAMA,
    UV,
    DownloadSpec,
    Progress,
    check_cancel,
    download,
    find_executable,
    safe_extract_zip,
)
from .processes import CREATE_FLAGS, child_env, run_checked
from .services import OllamaService


def bundled_kit() -> Path:
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "wonderworks-kit.zip"
    return Path(__file__).resolve().parents[2] / "build" / "wonderworks-kit.zip"


class Installer:
    def __init__(
        self,
        config: LauncherConfig,
        *,
        include_ai: bool = True,
        desktop_shortcut: bool = True,
        report: Progress | None = None,
        cancel: threading.Event | None = None,
        bundle: Path | None = None,
    ):
        self.config = config
        self.layout = InstallLayout(config.install_dir)
        self.include_ai = include_ai
        self.desktop_shortcut = desktop_shortcut
        self.report = report or (lambda kind, message, fraction: None)
        self.cancel = cancel or threading.Event()
        self.bundle = bundle or bundled_kit()

    def run(self) -> LauncherConfig:
        root = self.layout.root
        if root.parent == root:
            raise LauncherError("Choose a folder, not the root of a drive.")
        root.mkdir(parents=True, exist_ok=True)
        if any(root.iterdir()) and not self.config.path.exists():
            raise LauncherError(
                "That folder already contains other files. Choose an empty folder or your existing Wonderworks folder."
            )
        self.config.save()
        for folder in (
            self.layout.tools,
            self.layout.downloads,
            self.layout.state,
            self.layout.logs,
        ):
            folder.mkdir(parents=True, exist_ok=True)
        if not self.config.kit_installed:
            required = 12 if self.include_ai else 4
            if shutil.disk_usage(root).free < required * 1024**3:
                raise LauncherError(
                    f"Wonderworks needs about {required} GB of free space for first-time setup. "
                    "Free some space or choose another folder."
                )
        self._install_kit()
        self._sync_app()
        if self.include_ai:
            self._ensure_tool(OLLAMA, "ollama", "ollama.exe")
            OllamaService(
                self.layout, self.config, self.report, self.cancel
            ).pull_model()
            self.config.ai_ready = True
        self.config.save()
        save_pointer(self.config)
        self._install_launcher_shortcut()
        self.report(
            "done",
            "Wonderworks is ready."
            if self.config.ai_ready
            else "Wonderworks is installed. Finish private AI setup when you are ready.",
            1.0,
        )
        return self.config

    def _install_kit(self) -> None:
        check_cancel(self.cancel)
        if self.config.kit_installed and all(
            (self.layout.app / name).is_file() for name in REQUIRED_KIT_FILES
        ):
            self.report("stage", "Starter kit is already installed.", 1.0)
            return
        if not self.bundle.is_file():
            raise LauncherError(
                "The setup file is missing its starter kit. Download a fresh WonderworksSetup.exe."
            )
        self.report("stage", "Unpacking the included Wonderworks starter kit…", None)
        temporary = self.layout.root / ".kit-installing"
        shutil.rmtree(temporary, ignore_errors=True)
        safe_extract_zip(self.bundle, temporary)
        missing = [
            name for name in REQUIRED_KIT_FILES if not (temporary / name).is_file()
        ]
        if missing:
            raise LauncherError(
                "The included starter kit is incomplete. Download a fresh setup file."
            )
        if self.layout.app.exists():
            shutil.rmtree(self.layout.root / ".kit-incomplete", ignore_errors=True)
            os.replace(self.layout.app, self.layout.root / ".kit-incomplete")
        os.replace(temporary, self.layout.app)
        shutil.rmtree(self.layout.root / ".kit-incomplete", ignore_errors=True)
        self.config.kit_installed = True
        self.config.save()

    def _ensure_tool(self, spec: DownloadSpec, folder: str, executable: str) -> Path:
        check_cancel(self.cancel)
        target = self.layout.tools / folder
        if target.exists():
            try:
                found = find_executable(target, executable)
                setattr(
                    self.config,
                    f"{folder if folder != 'godot' else 'godot'}_path",
                    str(found.relative_to(self.layout.root)),
                )
                self.config.save()
                self.report("stage", f"{spec.name} is already installed.", 1.0)
                return found
            except LauncherError:
                pass
        archive = download(
            spec, self.layout.downloads / spec.filename, self.report, self.cancel
        )
        temporary = self.layout.tools / f".{folder}-extracting"
        shutil.rmtree(temporary, ignore_errors=True)
        self.report("stage", f"Preparing {spec.name}…", None)
        safe_extract_zip(archive, temporary)
        found = find_executable(temporary, executable)
        relative_found = found.relative_to(temporary)
        shutil.rmtree(target, ignore_errors=True)
        os.replace(temporary, target)
        installed = target / relative_found
        attribute = "uv_path" if folder == "uv" else f"{folder}_path"
        setattr(self.config, attribute, str(installed.relative_to(self.layout.root)))
        self.config.save()
        return installed

    def _sync_app(self) -> None:
        uv = self._ensure_tool(UV, "uv", "uv.exe")
        self._ensure_tool(GODOT, "godot", "Godot_v4.7.1-stable_win64.exe")
        self.report("stage", "Installing Wonderworks app components…", None)
        env = child_env()
        env["UV_CACHE_DIR"] = str(self.layout.state / "uv-cache")
        env["UV_PYTHON_INSTALL_DIR"] = str(self.layout.state / "uv-python")
        env["UV_NO_PROGRESS"] = "1"
        run_checked(
            [str(uv), "sync", "--frozen", "--project", "operator"],
            cwd=self.layout.app,
            env=env,
            log=self.layout.logs / "app-setup.log",
            cancel=self.cancel,
        )

    def _install_launcher_shortcut(self) -> None:
        check_cancel(self.cancel)
        target = self.layout.root / "Wonderworks.exe"
        try:
            if (
                getattr(sys, "frozen", False)
                and Path(sys.executable).resolve() != target.resolve()
            ):
                shutil.copy2(sys.executable, target.with_suffix(".tmp"))
                os.replace(target.with_suffix(".tmp"), target)
            if not self.desktop_shortcut or not target.is_file() or os.name != "nt":
                return
            script = (
                "$s=(New-Object -ComObject WScript.Shell).CreateShortcut("
                "(Join-Path ([Environment]::GetFolderPath('Desktop')) 'Wonderworks.lnk'));"
                "$s.TargetPath=$env:WONDERWORKS_TARGET;$s.WorkingDirectory=$env:WONDERWORKS_HOME;"
                "$s.Description='Open Wonderworks';$s.Save()"
            )
            env = child_env()
            env["WONDERWORKS_TARGET"] = str(target)
            env["WONDERWORKS_HOME"] = str(self.layout.root)
            subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-NonInteractive",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-Command",
                    script,
                ],
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=20,
                check=True,
                creationflags=CREATE_FLAGS,
                shell=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            # A shortcut is a convenience; never roll back an otherwise good install.
            with (self.layout.logs / "shortcut.log").open("a", encoding="utf-8") as log:
                log.write(str(exc) + "\n")
            self.report(
                "stage",
                "Setup finished. Open Wonderworks.exe from the install folder.",
                None,
            )
