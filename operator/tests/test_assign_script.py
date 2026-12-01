"""Assignment execution, containment, approval, and wire-contract tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from openxr_operator.agent import AgentLoop
from openxr_operator.approval import ApprovalGate
from openxr_operator.artifacts import ArtifactWriter
from openxr_operator.auditlog import AuditLog
from openxr_operator.godot_driver import DriverError
from openxr_operator.schema import ActionRejected
from tests.test_agent import FINISH, FakeBackend, _audit_records
from tests.test_godot_driver import FakeEngine, _capture_reply, _driver

ASSIGN = {
    "action": "assign_script",
    "rationale": "Attach the requested behavior",
    "path": "/root/Main/StatusLabel",
    "script_path": "scripts/status.gd",
}


@pytest.fixture
def engine(tmp_path: Path):
    png = tmp_path / "frame.png"
    image = Image.new("RGB", (64, 36), (10, 20, 30))
    image.putpixel((0, 0), (11, 21, 31))
    image.save(png)
    fake = FakeEngine(capture=_capture_reply(png))
    yield fake
    fake.stop()


def test_driver_assignment_has_unique_operation_id(engine: FakeEngine) -> None:
    driver = _driver(engine, capabilities=frozenset({"assign_script"}))
    driver.assign_script(ASSIGN["path"], ASSIGN["script_path"])
    driver.assign_script(ASSIGN["path"], ASSIGN["script_path"])
    sent = [m for m in engine.received if m.get("cmd") == "assign_script"]
    assert len(sent) == 2
    assert sent[0]["request_id"] != sent[1]["request_id"]
    assert sent[0]["script_path"] == "scripts/status.gd"


def test_driver_assignment_denial_never_reaches_wire(engine: FakeEngine) -> None:
    driver = _driver(engine)
    with pytest.raises(ActionRejected):
        driver.assign_script(ASSIGN["path"], ASSIGN["script_path"])
    assert [m["cmd"] for m in engine.received] == ["auth"]


def test_driver_assignment_error_is_named(engine: FakeEngine) -> None:
    engine.assign_error = "no edited scene"
    driver = _driver(engine, capabilities=frozenset({"assign_script"}))
    with pytest.raises(DriverError, match="no edited scene"):
        driver.assign_script(ASSIGN["path"], ASSIGN["script_path"])


def test_agent_assignment_requires_containment_before_approval(
    engine: FakeEngine, tmp_path: Path
) -> None:
    evil = dict(ASSIGN, script_path="../outside.gd")
    loop = _assignment_loop(engine, tmp_path, [evil])
    approvals: list[object] = []
    report = loop.run_task("attach it", decide=lambda d: approvals.append(d) or True)
    assert report.outcome == "aborted"
    assert approvals == []
    assert not any(m.get("cmd") == "assign_script" for m in engine.received)


def test_agent_assignment_reaches_wire_after_approval(
    engine: FakeEngine, tmp_path: Path
) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/status.gd").write_text("extends Label\n")
    loop = _assignment_loop(engine, tmp_path, [ASSIGN, FINISH])
    report = loop.run_task("attach it", decide=lambda d: True)
    assert report.outcome == "finished"
    sent = next(m for m in engine.received if m.get("cmd") == "assign_script")
    assert sent["path"] == ASSIGN["path"]
    assert sent["script_path"] == "scripts/status.gd"
    events = [r.get("event") for r in _audit_records(tmp_path)]
    assert "approval" in events and "executed" in events


def test_agent_assignment_rejection_never_reaches_wire(
    engine: FakeEngine, tmp_path: Path
) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/status.gd").write_text("extends Label\n")
    loop = _assignment_loop(engine, tmp_path, [ASSIGN, FINISH])
    report = loop.run_task("attach it", decide=lambda d: False)
    assert report.outcome == "finished"
    assert not any(m.get("cmd") == "assign_script" for m in engine.received)


def test_agent_assignment_engine_error_is_audited_abort(
    engine: FakeEngine, tmp_path: Path
) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/status.gd").write_text("extends Label\n")
    engine.assign_error = "no edited scene"
    loop = _assignment_loop(engine, tmp_path, [ASSIGN])
    report = loop.run_task("attach it", decide=lambda d: True)
    assert report.outcome == "aborted"
    assert "no edited scene" in report.summary
    events = [r.get("event") for r in _audit_records(tmp_path)]
    assert "execution_failed" in events and "executed" not in events


def _assignment_loop(
    engine: FakeEngine, tmp_path: Path, actions: list[dict[str, object]]
) -> AgentLoop:
    capabilities = frozenset({"assign_script"})
    return AgentLoop(
        _driver(engine, capabilities=capabilities, capture_tier="t3"),
        FakeBackend(actions),  # type: ignore[arg-type]
        ApprovalGate(),
        AuditLog(tmp_path / "runs/audit.jsonl"),
        ArtifactWriter(tmp_path / "runs", flow_name="agent"),
        project_root=tmp_path,
        capabilities=capabilities,
    )
