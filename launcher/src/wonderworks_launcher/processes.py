"""Hidden child-process helpers. No command shell or visible terminal is used."""

from __future__ import annotations

import os
import subprocess
import threading
import time
from collections.abc import Mapping, Sequence
from pathlib import Path

from .config import LauncherError
from .downloads import check_cancel

CREATE_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(
    subprocess, "CREATE_NEW_PROCESS_GROUP", 0
)


def spawn(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Mapping[str, str],
    log: Path,
    wait: threading.Event | None = None,
    timeout: float | None = None,
) -> subprocess.Popen[str]:
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as output:
        output.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} ---\n")
        output.flush()
        process = subprocess.Popen(
            list(command),
            cwd=str(cwd),
            env=dict(env),
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            text=True,
            creationflags=CREATE_FLAGS,
            shell=False,
        )
    if wait is not None:
        started = time.monotonic()
        try:
            while process.poll() is None:
                check_cancel(wait)
                if timeout is not None and time.monotonic() - started > timeout:
                    process.kill()
                    raise LauncherError(
                        f"Setup step timed out. See {log.name} and choose Retry."
                    )
                time.sleep(0.2)
        except BaseException:
            if process.poll() is None:
                process.terminate()
            raise
    return process


def run_checked(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Mapping[str, str],
    log: Path,
    cancel: threading.Event,
    timeout: float = 1800,
) -> None:
    process = spawn(command, cwd=cwd, env=env, log=log, wait=cancel, timeout=timeout)
    if process.returncode:
        raise LauncherError(
            f"Wonderworks could not prepare an app component (error {process.returncode}). "
            f"Check your connection and choose Retry. Technical details are in {log.name}."
        )


def child_env() -> dict[str, str]:
    return dict(os.environ)
