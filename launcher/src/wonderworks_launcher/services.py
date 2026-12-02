"""Private Ollama service and resumable model download."""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request

from .config import MODEL, OLLAMA_PORT, InstallLayout, LauncherConfig, LauncherError
from .downloads import Progress, check_cancel, human_size
from .processes import child_env, spawn


def port_open(port: int, host: str = "127.0.0.1") -> bool:
    import socket

    try:
        with socket.create_connection((host, port), timeout=0.4):
            return True
    except OSError:
        return False


class OllamaService:
    def __init__(
        self,
        layout: InstallLayout,
        config: LauncherConfig,
        report: Progress,
        cancel: threading.Event,
    ):
        self.layout = layout
        self.config = config
        self.report = report
        self.cancel = cancel
        self.base = f"http://127.0.0.1:{OLLAMA_PORT}"
        self.executable = layout.tool(config, "ollama")

    def tags(self) -> list[dict[str, object]] | None:
        try:
            with urllib.request.urlopen(self.base + "/api/tags", timeout=2) as response:
                data = json.load(response)
            return list(data.get("models", []))
        except (OSError, ValueError, urllib.error.URLError):
            return None

    def has_model(self) -> bool:
        for model in self.tags() or []:
            name = str(model.get("name", model.get("model", "")))
            if name in (MODEL, MODEL.split(":", 1)[0] + ":latest"):
                return True
        return False

    def environment(self) -> dict[str, str]:
        env = child_env()
        env["OLLAMA_MODELS"] = str(self.layout.state / "ollama-models")
        env["OLLAMA_HOST"] = f"127.0.0.1:{OLLAMA_PORT}"
        return env

    def ensure_running(self) -> None:
        if self.tags() is not None:
            return
        if not self.executable.is_file():
            raise LauncherError(
                "The private AI engine is missing. Choose Repair setup."
            )
        self.report("stage", "Starting your private AI engine…", None)
        process = spawn(
            [str(self.executable), "serve"],
            cwd=self.layout.root,
            env=self.environment(),
            log=self.layout.logs / "ollama.log",
        )
        for _ in range(150):
            check_cancel(self.cancel)
            if self.tags() is not None:
                return
            if process.poll() is not None:
                break
            time.sleep(0.4)
        raise LauncherError(
            "The private AI engine could not start. Close other AI software and choose Retry. "
            "If the problem continues, open the setup logs."
        )

    def pull_model(self) -> None:
        self.ensure_running()
        if self.has_model():
            return
        self.report(
            "stage", "Downloading the private AI model. This is the largest step…", None
        )
        request = urllib.request.Request(
            self.base + "/api/pull",
            method="POST",
            data=json.dumps({"model": MODEL, "stream": True}).encode(),
            headers={"Content-Type": "application/json"},
        )
        layers: dict[str, tuple[int, int]] = {}
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                for raw in response:
                    check_cancel(self.cancel)
                    event = json.loads(raw)
                    if event.get("error"):
                        raise LauncherError(
                            f"The AI model download failed: {event['error']}"
                        )
                    digest = str(event.get("digest", "model"))
                    layers[digest] = (
                        int(event.get("completed", 0)),
                        int(event.get("total", 0)),
                    )
                    done = sum(value[0] for value in layers.values())
                    total = sum(value[1] for value in layers.values())
                    status = str(event.get("status", "Downloading"))
                    fraction = done / total if total else None
                    detail = (
                        f" · {human_size(done)} of {human_size(total)}" if total else ""
                    )
                    self.report("model", f"Private AI: {status}{detail}", fraction)
            if not self.has_model():
                raise LauncherError(
                    "The AI model is not ready yet. Choose Retry to resume the download."
                )
        except LauncherError:
            raise
        except (OSError, ValueError, urllib.error.URLError) as exc:
            raise LauncherError(
                "The private AI download was interrupted. Choose Retry; Ollama will reuse completed parts."
            ) from exc
