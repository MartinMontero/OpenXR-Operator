from __future__ import annotations

import time
from pathlib import Path
from typing import cast

from openxr_operator.agent import AgentLoop, AgentReport
from openxr_operator.ui.runtime import UIRuntime


class _Loop:
    def __init__(self, events: list[str]) -> None:
        self.events = events

    def run_task(self, task: str, **kwargs: object) -> AgentReport:
        self.events.append("agent")
        return AgentReport("finished", "done", [], Path("unused"))


def _wait(runtime: UIRuntime) -> None:
    deadline = time.monotonic() + 2
    while runtime.status()["state"] == "running" and time.monotonic() < deadline:
        time.sleep(0.01)


def test_before_task_reconnects_before_agent_observes() -> None:
    events: list[str] = []
    loop = _Loop(events)
    runtime = UIRuntime(
        cast(AgentLoop, loop), before_task=lambda: events.append("reconnected")
    )
    runtime.start_task("change after an idle timeout")
    _wait(runtime)
    assert runtime.status()["state"] == "done"
    assert events == ["reconnected", "agent"]


def test_reconnect_failure_is_visible_and_never_reaches_agent() -> None:
    events: list[str] = []

    def fail_reconnect() -> None:
        raise RuntimeError("engine unavailable")

    runtime = UIRuntime(cast(AgentLoop, _Loop(events)), before_task=fail_reconnect)
    runtime.start_task("must not run")
    _wait(runtime)
    assert runtime.status()["state"] == "error"
    assert runtime.status()["error"] == "engine unavailable"
    assert events == []
