from __future__ import annotations

import base64
import io
import json
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from openxr_operator.approval import ApprovalGate
from openxr_operator.auditlog import AuditLog, verify
from openxr_operator.mcp_server import McpServer, serve_stdio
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


def _server(
    engine: FakeEngine,
    tmp_path: Path,
    capabilities: frozenset[str] = frozenset(),
    decide: Any = None,
) -> McpServer:
    driver = _driver(engine, capabilities=capabilities, capture_tier="t3")
    return McpServer(
        driver,
        capabilities=capabilities,
        gate=ApprovalGate(),
        audit=AuditLog(tmp_path / "mcp-audit.jsonl"),
        decide=decide,
    )


def _call(
    server: McpServer, rid: int, name: str, arguments: dict[str, Any]
) -> dict[str, Any]:
    reply = server.handle(
        {
            "jsonrpc": "2.0",
            "id": rid,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
    )
    assert reply is not None
    return reply


def test_initialize_and_tools_list_include_builtins_and_dynamic_tools(
    engine: FakeEngine, tmp_path: Path
) -> None:
    server = _server(engine, tmp_path)
    initialized = server.handle(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2025-03-26", "capabilities": {}},
        }
    )
    assert initialized["result"]["serverInfo"]["name"] == "magic-lantern"
    listing = server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tools = {tool["name"]: tool for tool in listing["result"]["tools"]}
    assert {
        "xr_get_session_state",
        "xr_inspect_scene",
        "xr_list_ui_elements",
        "xr_set_pose",
        "xr_move_smooth",
        "xr_controller_input",
        "xr_hand_gesture",
        "xr_set_gaze",
        "xr_capture_view",
        "xr_spatial_query",
        "xr_custom_get_stage_summary",
        "xr_custom_reset_demo_stage",
    } <= tools.keys()
    assert tools["xr_custom_reset_demo_stage"]["inputSchema"]["type"] == "object"
    assert all(tool["inputSchema"]["type"] == "object" for tool in tools.values())


def test_read_only_mcp_calls_execute_and_audit_without_approval(
    engine: FakeEngine, tmp_path: Path
) -> None:
    server = _server(engine, tmp_path)
    state = _call(server, 1, "xr_get_session_state", {})
    assert state["result"]["isError"] is False
    assert json.loads(state["result"]["content"][0]["text"])["interface_name"] == "none"
    spatial = _call(
        server,
        2,
        "xr_spatial_query",
        {
            "op": "look_at",
            "parameters": {"from": [0, 0, 0], "target": [0, 0, -1]},
        },
    )
    assert spatial["result"]["isError"] is False
    assert verify(tmp_path / "mcp-audit.jsonl")
    events = [
        json.loads(line)["event"]
        for line in (tmp_path / "mcp-audit.jsonl").read_text().splitlines()
    ]
    assert events == [
        "mcp_tool_call",
        "mcp_tool_result",
        "mcp_tool_call",
        "mcp_tool_result",
    ]


def test_mcp_capability_and_rejection_block_mutation_before_wire(
    engine: FakeEngine, tmp_path: Path
) -> None:
    decisions: list[bool] = []
    server = _server(
        engine, tmp_path, decide=lambda diff: decisions.append(True) or True
    )
    denied = _call(server, 1, "xr_set_pose", {"target": "left", "position": [1, 2, 3]})
    assert denied["result"]["isError"] is True
    assert decisions == []
    assert not any(m.get("cmd") == "inject" for m in engine.received)
    rejected = _server(
        engine, tmp_path, frozenset({"set_pose"}), decide=lambda diff: False
    )
    reply = _call(rejected, 2, "xr_set_pose", {"target": "left", "position": [1, 2, 3]})
    assert "rejected" in reply["result"]["content"][0]["text"].lower()
    assert not any(m.get("cmd") == "inject" for m in engine.received)
    records = [
        json.loads(line)
        for line in (tmp_path / "mcp-audit.jsonl").read_text().splitlines()
    ]
    assert any(r["event"] == "mcp_approval" and r["approved"] is False for r in records)


def test_mcp_approved_mutation_dispatches_and_chains_audit(
    engine: FakeEngine, tmp_path: Path
) -> None:
    server = _server(
        engine, tmp_path, frozenset({"set_pose"}), decide=lambda diff: True
    )
    reply = _call(
        server,
        1,
        "xr_set_pose",
        {"target": "head", "position": [1, 2, 3], "quaternion": [0, 0, 0, 1]},
    )
    assert reply["result"]["isError"] is False
    message = next(m for m in engine.received if m.get("cmd") == "inject")
    assert message["op"] == "set_pose" and message["target"] == "head"
    assert verify(tmp_path / "mcp-audit.jsonl")


def test_custom_tool_mutability_controls_capability_and_approval(
    engine: FakeEngine, tmp_path: Path
) -> None:
    read_only = _server(engine, tmp_path)
    server_tools = read_only.tools_list()
    assert server_tools[-2]["name"] == "xr_custom_get_stage_summary"
    assert (
        _call(read_only, 1, "xr_custom_get_stage_summary", {})["result"]["isError"]
        is False
    )
    denied = _call(read_only, 2, "xr_custom_reset_demo_stage", {})
    assert denied["result"]["isError"] is True
    assert sum(m.get("cmd") == "call_custom_tool" for m in engine.received) == 1
    approved = _server(
        engine, tmp_path, frozenset({"custom_tools"}), decide=lambda diff: True
    )
    approved.tools_list()
    assert (
        _call(approved, 3, "xr_custom_reset_demo_stage", {})["result"]["isError"]
        is False
    )
    assert sum(m.get("cmd") == "call_custom_tool" for m in engine.received) == 2


def test_mcp_capture_returns_verified_image_content(
    engine: FakeEngine, tmp_path: Path
) -> None:
    server = _server(engine, tmp_path)
    reply = _call(server, 1, "xr_capture_view", {})
    content = reply["result"]["content"]
    assert content[0]["type"] == "image"
    assert content[0]["mimeType"] == "image/png"
    assert base64.b64decode(content[0]["data"]).startswith(b"\x89PNG")
    records = [
        json.loads(line)
        for line in (tmp_path / "mcp-audit.jsonl").read_text().splitlines()
    ]
    assert "data" not in records[-1]["result"][0]


def test_stdio_elicitation_requires_real_human_acceptance(
    engine: FakeEngine, tmp_path: Path
) -> None:
    server = _server(engine, tmp_path, frozenset({"set_pose"}))
    messages = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"capabilities": {"elicitation": {}}},
        },
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "xr_set_pose",
                "arguments": {"target": "left", "position": [0, 1, -1]},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": "magic-lantern-approval-1",
            "result": {"action": "accept", "content": {"approve": True}},
        },
    ]
    input_stream = io.StringIO(
        "".join(json.dumps(message) + "\n" for message in messages)
    )
    output = io.StringIO()
    serve_stdio(server, input_stream=input_stream, output_stream=output)
    replies = [json.loads(line) for line in output.getvalue().splitlines()]
    assert replies[1]["method"] == "elicitation/create"
    assert replies[1]["params"]["requestedSchema"]["required"] == ["approve"]
    assert replies[2]["result"]["isError"] is False
    assert any(m.get("op") == "set_pose" for m in engine.received)


def test_stdio_without_elicitation_fails_closed(
    engine: FakeEngine, tmp_path: Path
) -> None:
    server = _server(engine, tmp_path, frozenset({"set_pose"}))
    messages = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"capabilities": {}},
        },
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "xr_set_pose",
                "arguments": {"target": "left", "position": [0, 1, -1]},
            },
        },
    ]
    input_stream = io.StringIO(
        "".join(json.dumps(message) + "\n" for message in messages)
    )
    output = io.StringIO()
    serve_stdio(server, input_stream=input_stream, output_stream=output)
    last = json.loads(output.getvalue().splitlines()[-1])
    assert last["result"]["isError"] is True
    assert not any(m.get("cmd") == "inject" for m in engine.received)


def test_unknown_tool_is_audited_without_dispatch(
    engine: FakeEngine, tmp_path: Path
) -> None:
    server = _server(engine, tmp_path)
    reply = _call(server, 9, "xr_not_real", {})
    assert reply["result"]["isError"] is True
    assert verify(tmp_path / "mcp-audit.jsonl")
    records = [
        json.loads(line)
        for line in (tmp_path / "mcp-audit.jsonl").read_text().splitlines()
    ]
    assert records[-1]["event"] == "mcp_tool_error"
    assert records[-1]["tool"] == "xr_not_real"
