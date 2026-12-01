from __future__ import annotations

import copy
import hashlib
import io
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from PIL import Image

from openxr_operator.artifacts import tree_to_dict
from openxr_operator.godot_driver import (
    CaptureVerificationError,
    DriverError,
    ProtocolError,
)
from openxr_operator.schema import ActionRejected, CapabilitySet
from tests.test_godot_driver import FakeEngine, _capture_reply, _driver


@pytest.fixture
def engine() -> Any:
    value = FakeEngine()
    yield value
    value.stop()


def _png() -> bytes:
    image = Image.new("RGB", (8, 4), (1, 2, 3))
    image.putpixel((1, 1), (4, 5, 6))
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def test_v4_read_only_commands_need_no_capabilities(engine: FakeEngine) -> None:
    driver = _driver(engine)
    assert driver.xr_state()["interface_name"] == "none"
    assert driver.ui_elements()[0]["control_class"] == "Button"
    result = driver.spatial_query("look_at", {"from": [0, 0, 0], "target": [0, 0, -1]})
    assert result["op"] == "look_at"
    assert driver.read_hands("left")["left"]["pinch_distance"] == 0.02
    tools = driver.list_custom_tools()
    assert [tool["mutating"] for tool in tools] == [False, True]
    driver.call_custom_tool("get_stage_summary", {})
    commands = [message["cmd"] for message in engine.received]
    assert "call_custom_tool" in commands


def test_v4_mutations_dispatch_after_typed_capabilities(engine: FakeEngine) -> None:
    capabilities = frozenset(
        {
            "set_pose",
            "move_smooth",
            "input_vector2",
            "pulse_button",
            "hand_gesture",
            "set_hand_joints",
            "set_gaze",
            "release_control",
        }
    )
    driver = _driver(engine, capabilities=capabilities)
    driver.set_pose("head", (1, 2, 3), (0, 0, 0, 1))
    driver.move_smooth("left", (0, 1, -1), 250)
    driver.input_vector2("right", "thumbstick", 0.5, -0.5)
    driver.pulse_button("left", "primary", 50)
    driver.hand_gesture("left", "pinch", 0.75)
    driver.set_hand_joints("right", {"thumb_tip": {"position": [0, 0, -0.1]}})
    driver.set_gaze((0, 1, -2))
    driver.release_control("all")
    ops = [m.get("op") for m in engine.received if m.get("cmd") == "inject"]
    assert ops == [
        "set_pose",
        "move_smooth",
        "input_vector2",
        "pulse_button",
        "hand_gesture",
        "set_hand_joints",
        "set_gaze",
        "release_control",
    ]


def test_typed_capability_set_grants_only_selected_v4_actions(
    engine: FakeEngine,
) -> None:
    driver = _driver(engine, capabilities=CapabilitySet(set_pose=True))
    driver.set_pose("left", (0, 0, 0))
    with pytest.raises(ActionRejected):
        driver.move_smooth("left", (1, 0, 0), 100)
    ops = [m.get("op") for m in engine.received if m.get("cmd") == "inject"]
    assert ops == ["set_pose"]


def test_denied_v4_mutation_never_reaches_wire(engine: FakeEngine) -> None:
    driver = _driver(engine)
    with pytest.raises(ActionRejected, match="set_pose"):
        driver.set_pose("left", (0, 0, 0))
    assert not any(m.get("cmd") == "inject" for m in engine.received)


def test_mutating_custom_tool_requires_custom_capability_and_valid_args(
    engine: FakeEngine,
) -> None:
    driver = _driver(engine)
    with pytest.raises(ActionRejected, match="custom_tools"):
        driver.call_custom_tool("reset_demo_stage", {})
    assert not any(m.get("cmd") == "call_custom_tool" for m in engine.received)
    granted = _driver(engine, capabilities=frozenset({"custom_tools"}))
    with pytest.raises(ActionRejected, match="arguments"):
        granted.call_custom_tool("reset_demo_stage", {"unexpected": True})
    assert not any(m.get("cmd") == "call_custom_tool" for m in engine.received)
    result = granted.call_custom_tool("reset_demo_stage", {})
    assert result["tool"] == "reset_demo_stage"


def test_custom_descriptor_schema_is_checked_and_mutability_defaults_true(
    engine: FakeEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    driver = _driver(engine)
    missing_flag = {
        "name": "app_tool",
        "description": "App action",
        "parameters": {"type": "object"},
        "node_path": "/root/App",
    }
    monkeypatch.setattr(
        driver, "_request", lambda *a, **k: {"ok": True, "tools": [missing_flag]}
    )
    assert driver.list_custom_tools()[0]["mutating"] is True
    invalid = {**missing_flag, "parameters": {"type": "object", "properties": []}}
    monkeypatch.setattr(
        driver, "_request", lambda *a, **k: {"ok": True, "tools": [invalid]}
    )
    with pytest.raises(ProtocolError, match="JSON Schema"):
        driver.list_custom_tools()


def test_enriched_scene_metadata_survives_artifact_conversion(
    engine: FakeEngine,
) -> None:
    from tests.test_godot_driver import TREE

    original = copy.deepcopy(TREE)
    TREE["position"] = [1.0, 2.0, 3.0]
    TREE["aabb"] = {"position": [-1, -1, -1], "size": [2, 2, 2]}
    try:
        tree = _driver(engine).scene_tree()
        assert tree.metadata["position"] == [1.0, 2.0, 3.0]
        assert tree_to_dict(tree)["aabb"]["size"] == [2, 2, 2]
    finally:
        TREE.clear()
        TREE.update(original)


def test_python_capture_rejects_single_color_and_invalid_png(
    engine: FakeEngine, tmp_path: Path
) -> None:
    solid = tmp_path / "solid.png"
    Image.new("RGB", (8, 4), (1, 2, 3)).save(solid)
    engine.capture = _capture_reply(solid)
    driver = _driver(engine, capture_tier="t3")
    with pytest.raises(CaptureVerificationError, match="single-color"):
        driver.capture()
    invalid = tmp_path / "invalid.png"
    invalid.write_bytes(b"not a png")
    engine.capture = _capture_reply(invalid)
    with pytest.raises(CaptureVerificationError, match="valid PNG"):
        driver.capture()


def test_adb_mr_capture_is_opt_in_bounded_and_verified(
    engine: FakeEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    driver = _driver(engine)
    monkeypatch.setattr(
        driver, "xr_state", lambda: {"environment_blend_mode": "ALPHA_BLEND"}
    )
    calls: list[dict[str, Any]] = []

    def run(*args: Any, **kwargs: Any) -> Any:
        calls.append({"args": args, "kwargs": kwargs})
        return SimpleNamespace(returncode=0, stdout=_png(), stderr=b"")

    monkeypatch.setattr("openxr_operator.godot_driver.subprocess.run", run)
    frame = driver.capture_composited(allow_adb=True)
    assert frame.tier == "t2"
    assert frame.sha256 == hashlib.sha256(frame.image).hexdigest()
    assert calls[0]["args"][0] == ["adb", "exec-out", "screencap", "-p"]
    assert calls[0]["kwargs"]["timeout"] == 5.0
    assert "shell" not in calls[0]["kwargs"]


def test_adb_failure_is_named(
    engine: FakeEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    driver = _driver(engine)
    monkeypatch.setattr(
        driver, "xr_state", lambda: {"environment_blend_mode": "ALPHA_BLEND"}
    )
    monkeypatch.setattr(
        "openxr_operator.godot_driver.subprocess.run",
        lambda *a, **k: SimpleNamespace(returncode=1, stdout=b"", stderr=b"no device"),
    )
    with pytest.raises(DriverError, match="no device"):
        driver.capture_composited(allow_adb=True)
