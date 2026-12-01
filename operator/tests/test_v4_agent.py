from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from openxr_operator.agent import AgentLoop
from openxr_operator.approval import ApprovalGate
from openxr_operator.artifacts import ArtifactWriter
from openxr_operator.auditlog import AuditLog, verify
from tests.test_agent import FINISH, FakeBackend
from tests.test_godot_driver import FakeEngine, _capture_reply, _driver


@pytest.fixture
def engine(tmp_path: Path) -> Any:
    png = tmp_path / "frame.png"
    image = Image.new("RGB", (8, 4), (1, 2, 3))
    image.putpixel((0, 0), (4, 5, 6))
    image.save(png)
    value = FakeEngine(capture=_capture_reply(png, width=8, height=4))
    yield value
    value.stop()


def _loop(
    engine: FakeEngine,
    tmp_path: Path,
    actions: list[dict[str, Any]],
    capabilities: frozenset[str] = frozenset(),
) -> AgentLoop:
    return AgentLoop(
        _driver(engine, capabilities=capabilities, capture_tier="t3"),
        FakeBackend(actions),
        ApprovalGate(),
        AuditLog(tmp_path / "runs" / "audit.jsonl"),
        ArtifactWriter(tmp_path / "runs", flow_name="v4-agent"),
        project_root=tmp_path,
        capabilities=capabilities,
    )


def test_read_only_actions_execute_without_approval_and_are_audited(
    engine: FakeEngine, tmp_path: Path
) -> None:
    actions = [
        {"action": "get_xr_state", "rationale": "inspect session"},
        {
            "action": "assert_property",
            "rationale": "verify label",
            "path": "/root/Main/StatusLabel",
            "property": "text",
            "value": "STATUS: IDLE",
        },
        FINISH,
    ]
    report = _loop(engine, tmp_path, actions).run_task(
        "inspect",
        decide=lambda diff: pytest.fail("read-only action requested approval"),
    )
    assert report.outcome == "finished"
    assert any(m.get("cmd") == "xr_state" for m in engine.received)
    assert any(m.get("cmd") == "get_property" for m in engine.received)
    records = [
        json.loads(line)
        for line in (tmp_path / "runs" / "audit.jsonl").read_text().splitlines()
    ]
    assert not any(record["event"] == "approval" for record in records)
    assert sum(record["event"] == "executed" for record in records) == 2
    assert verify(tmp_path / "runs" / "audit.jsonl")


def test_failed_assertion_aborts_without_mutation(
    engine: FakeEngine, tmp_path: Path
) -> None:
    action = {
        "action": "assert_property",
        "rationale": "check",
        "path": "/root/Main/StatusLabel",
        "property": "text",
        "value": "WRONG",
    }
    report = _loop(engine, tmp_path, [action]).run_task(
        "verify", decide=lambda diff: True
    )
    assert report.outcome == "aborted"
    assert "observed 'STATUS: IDLE'" in report.summary


def test_move_smooth_has_plain_language_approval_and_dispatches(
    engine: FakeEngine, tmp_path: Path
) -> None:
    action = {
        "action": "move_smooth",
        "rationale": "reach control",
        "target": "left",
        "target_position": [0, 1, -1],
        "duration_ms": 250,
    }
    cards = []
    report = _loop(
        engine, tmp_path, [action, FINISH], frozenset({"move_smooth"})
    ).run_task("move", decide=lambda diff: cards.append(diff) or True)
    assert report.outcome == "finished"
    assert any("250 milliseconds" in line for line in cards[0].lines)
    assert any(m.get("op") == "move_smooth" for m in engine.received)


def test_read_only_custom_tool_needs_no_capability_or_approval(
    engine: FakeEngine, tmp_path: Path
) -> None:
    action = {
        "action": "call_custom_tool",
        "rationale": "read stage",
        "tool_name": "get_stage_summary",
        "arguments": {},
    }
    report = _loop(engine, tmp_path, [action, FINISH]).run_task(
        "read",
        decide=lambda diff: pytest.fail("read-only custom tool requested approval"),
    )
    assert report.outcome == "finished"
    assert any(m.get("cmd") == "call_custom_tool" for m in engine.received)


def test_mutating_custom_tool_requires_capability_then_approval(
    engine: FakeEngine, tmp_path: Path
) -> None:
    action = {
        "action": "call_custom_tool",
        "rationale": "reset",
        "tool_name": "reset_demo_stage",
        "arguments": {},
    }
    denied = _loop(engine, tmp_path, [action, action]).run_task(
        "reset", decide=lambda diff: True
    )
    assert denied.outcome == "aborted"
    assert not any(m.get("cmd") == "call_custom_tool" for m in engine.received)
    cards = []
    approved = _loop(
        engine, tmp_path, [action, FINISH], frozenset({"custom_tools"})
    ).run_task("reset", decide=lambda diff: cards.append(diff) or True)
    assert approved.outcome == "finished"
    assert "Reset stage state" in cards[0].lines[0]
    assert any(m.get("cmd") == "call_custom_tool" for m in engine.received)


def test_system_prompt_directs_deterministic_spatial_and_ui_tools() -> None:
    from openxr_operator.agent import DEFAULT_SYSTEM

    assert "spatial_query" in DEFAULT_SYSTEM
    assert "list_ui_elements" in DEFAULT_SYSTEM
    assert "never invent raw four-float rotations" in DEFAULT_SYSTEM
