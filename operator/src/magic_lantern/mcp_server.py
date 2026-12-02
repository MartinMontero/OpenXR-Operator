"""Loopback Godot MCP bridge with the same safety gates as Stage Studio."""

from __future__ import annotations

import argparse
import base64
import json
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, TextIO

from .approval import ApprovalGate, PlainLanguageDiff, render_card
from .artifacts import tree_to_dict
from .auditlog import AuditLog
from .driver import Driver, Frame
from .godot_driver import DriverError, GodotDriver, read_token
from .schema import (
    MUTATING_ACTIONS,
    ActionRejected,
    CapabilitySet,
    validate_action,
    validate_custom_arguments,
)

_PROTOCOL = "2025-03-26"
_VEC3 = {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}
_VEC4 = {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4}
_HAND = {"type": "string", "enum": ["left", "right"]}


def _object(
    properties: dict[str, Any] | None = None, required: list[str] | None = None
) -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": properties or {},
        "required": required or [],
    }


class ApprovalUnavailable(RuntimeError):
    pass


class McpServer:
    def __init__(
        self,
        driver: Driver,
        *,
        capabilities: frozenset[str] | CapabilitySet,
        gate: ApprovalGate,
        audit: AuditLog,
        decide: Callable[[PlainLanguageDiff], bool] | None = None,
        allow_adb: bool = False,
    ) -> None:
        self._driver = driver
        self._capabilities = capabilities
        self._gate = gate
        self._audit = audit
        self._decide = decide
        self._allow_adb = allow_adb
        self._custom: dict[str, dict[str, Any]] = {}

    def set_decider(self, decide: Callable[[PlainLanguageDiff], bool]) -> None:
        self._decide = decide

    def handle(self, request: Mapping[str, Any]) -> dict[str, Any] | None:
        rid = request.get("id")
        if request.get("jsonrpc") != "2.0" or not isinstance(
            request.get("method"), str
        ):
            return self._error(rid, -32600, "Invalid JSON-RPC 2.0 request")
        method = request["method"]
        if method.startswith("notifications/"):
            return None
        params = request.get("params", {})
        if not isinstance(params, dict):
            return self._error(rid, -32602, "params must be an object")
        result: dict[str, Any]
        try:
            if method == "initialize":
                result = {
                    "protocolVersion": _PROTOCOL,
                    "capabilities": {"tools": {"listChanged": True}},
                    "serverInfo": {"name": "magic-lantern", "version": "4.0.0"},
                    "instructions": "Read-only tools run directly. Every mutation needs a granted capability and explicit human approval.",
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": self.tools_list()}
            elif method == "tools/call":
                return self._tools_call(rid, params)
            else:
                return self._error(rid, -32601, f"Method not found: {method}")
            return {"jsonrpc": "2.0", "id": rid, "result": result}
        except (ActionRejected, DriverError, ValueError) as exc:
            return self._error(rid, -32602, str(exc))

    @staticmethod
    def _error(rid: Any, code: int, message: str) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": rid,
            "error": {"code": code, "message": message},
        }

    def tools_list(self) -> list[dict[str, Any]]:
        tools = self._builtin_tools()
        self._custom = {}
        for descriptor in self._driver.list_custom_tools():
            name = f"xr_custom_{descriptor['name']}"
            if name in {tool["name"] for tool in tools} or name in self._custom:
                raise DriverError(f"duplicate MCP tool name {name}")
            self._custom[name] = descriptor
            tools.append(
                {
                    "name": name,
                    "description": f"{descriptor['description']} (owner: {descriptor.get('node_path', 'unknown')}; mutating: {descriptor.get('mutating', True)})",
                    "inputSchema": descriptor["parameters"],
                }
            )
        return tools

    def _builtin_tools(self) -> list[dict[str, Any]]:
        controller_properties = {
            "operation": {"enum": ["press", "vector2", "pulse"]},
            "hand": _HAND,
            "action": {"type": "string", "minLength": 1, "maxLength": 64},
            "value": {"type": "number", "minimum": -1.0, "maximum": 1.0},
            "x": {"type": "number", "minimum": -1.0, "maximum": 1.0},
            "y": {"type": "number", "minimum": -1.0, "maximum": 1.0},
            "hold_ms": {"type": "integer", "minimum": 16, "maximum": 5000},
        }
        definitions = [
            (
                "xr_get_session_state",
                "Read XR session, frame, head-pose, and tracker state.",
                _object(),
            ),
            (
                "xr_inspect_scene",
                "Inspect enriched Godot scene transforms, bounds, and control state.",
                _object(
                    {
                        "root": {"type": "string", "default": "/root"},
                        "depth": {
                            "type": "integer",
                            "minimum": 0,
                            "maximum": 32,
                            "default": 6,
                        },
                        "include": {"type": "array", "items": {"type": "string"}},
                    }
                ),
            ),
            (
                "xr_list_ui_elements",
                "List root and SubViewport-backed 3D interactive controls.",
                _object(),
            ),
            (
                "xr_set_pose",
                "Approve a synthetic head or controller pose.",
                _object(
                    {
                        "target": {"enum": ["head", "left", "right"]},
                        "position": _VEC3,
                        "quaternion": _VEC4,
                    },
                    ["target", "position"],
                ),
            ),
            (
                "xr_move_smooth",
                "Approve velocity-aware interpolated head or controller motion.",
                _object(
                    {
                        "target": {"enum": ["head", "left", "right"]},
                        "position": _VEC3,
                        "quaternion": _VEC4,
                        "duration_ms": {
                            "type": "integer",
                            "minimum": 16,
                            "maximum": 10000,
                        },
                    },
                    ["target", "position", "duration_ms"],
                ),
            ),
            (
                "xr_controller_input",
                "Approve a button/float press, Vector2 input, or timed pulse.",
                {
                    **_object(controller_properties, ["operation", "hand", "action"]),
                    "oneOf": [
                        {"required": ["value"]},
                        {"required": ["x", "y"]},
                        {"required": ["hold_ms"]},
                    ],
                },
            ),
            (
                "xr_hand_gesture",
                "Approve an articulated open, fist, pinch, poke, or grab preset.",
                _object(
                    {
                        "hand": _HAND,
                        "gesture": {"enum": ["open", "fist", "pinch", "poke", "grab"]},
                        "strength": {
                            "type": "number",
                            "minimum": 0.0,
                            "maximum": 1.0,
                            "default": 1.0,
                        },
                    },
                    ["hand", "gesture"],
                ),
            ),
            (
                "xr_set_hand_joints",
                "Approve explicit local transforms for named or indexed hand joints.",
                _object(
                    {
                        "hand": _HAND,
                        "joints": {
                            "type": "object",
                            "minProperties": 1,
                            "additionalProperties": _object(
                                {"position": _VEC3, "quaternion": _VEC4}
                            ),
                        },
                    },
                    ["hand", "joints"],
                ),
            ),
            (
                "xr_read_hands",
                "Read wrist poses, pinch distances, and all 26 joints.",
                _object(
                    {
                        "hand": {"enum": ["all", "left", "right"], "default": "all"},
                    }
                ),
            ),
            (
                "xr_set_gaze",
                "Approve synthetic eye gaze toward a world-space target.",
                _object(
                    {
                        "target_world_pos": _VEC3,
                        "origin": _VEC3,
                    },
                    ["target_world_pos"],
                ),
            ),
            (
                "xr_capture_view",
                "Capture a verified T2/T3 frame; ADB MR requires both client and server opt-in.",
                _object(
                    {
                        "allow_adb": {"type": "boolean", "default": False},
                    }
                ),
            ),
            (
                "xr_spatial_query",
                "Run deterministic look-at, raycast, transform, bounds, or room queries.",
                _object(
                    {
                        "op": {
                            "enum": [
                                "look_at",
                                "raycast",
                                "transform_point",
                                "distance_and_bounds",
                                "room_entities",
                            ]
                        },
                        "parameters": {"type": "object"},
                    },
                    ["op", "parameters"],
                ),
            ),
            (
                "xr_list_custom_tools",
                "Discover validated app-specific tool descriptors.",
                _object(),
            ),
            (
                "xr_release_control",
                "Approve restoration of original hardware tracking.",
                _object(
                    {
                        "target": {
                            "enum": ["all", "head", "left", "right", "hands", "gaze"],
                            "default": "all",
                        },
                    }
                ),
            ),
        ]
        return [
            {"name": name, "description": description, "inputSchema": schema}
            for name, description, schema in definitions
        ]

    def _tools_call(self, rid: Any, params: dict[str, Any]) -> dict[str, Any]:
        name = params.get("name")
        arguments = params.get("arguments", {})
        if rid is None or not isinstance(name, str) or not isinstance(arguments, dict):
            return self._error(
                rid, -32602, "tools/call needs an id, name, and object arguments"
            )
        self._audit.append(
            {
                "event": "mcp_tool_call",
                "tool": name,
                "arguments": arguments,
            }
        )
        try:
            content = self._invoke(name, arguments)
            self._audit.append(
                {
                    "event": "mcp_tool_result",
                    "tool": name,
                    "result": self._audit_content(content),
                }
            )
            return {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {"content": content, "isError": False},
            }
        except (ActionRejected, ApprovalUnavailable, DriverError, ValueError) as exc:
            self._audit.append(
                {
                    "event": "mcp_tool_error",
                    "tool": name,
                    "detail": str(exc),
                }
            )
            return {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {
                    "content": [{"type": "text", "text": str(exc)}],
                    "isError": True,
                },
            }

    @staticmethod
    def _audit_content(content: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {key: value for key, value in item.items() if key != "data"}
            if item.get("type") == "image"
            else item
            for item in content
        ]

    def _invoke(self, name: str, args: dict[str, Any]) -> list[dict[str, Any]]:
        builtin = {tool["name"]: tool for tool in self._builtin_tools()}
        if name in builtin:
            import jsonschema

            try:
                jsonschema.validate(args, builtin[name]["inputSchema"])
            except jsonschema.ValidationError as exc:
                raise ActionRejected(f"MCP arguments: {exc.message}") from exc
        if name not in builtin and name not in self._custom:
            self.tools_list()
        action, mutating = self._policy_action(name, args)
        if action is not None:
            custom_mutating = mutating if name.startswith("xr_custom_") else None
            validate_action(action, self._capabilities, custom_mutating=custom_mutating)
            if name.startswith("xr_custom_"):
                action = {
                    **action,
                    "tool_description": self._custom[name]["description"],
                }
        if mutating:
            assert action is not None
            if self._decide is None:
                raise ApprovalUnavailable(
                    "human approval is unavailable; mutation was not sent"
                )
            approval = self._gate.request(action, decide=self._decide)
            self._audit.append(
                {
                    "event": "mcp_approval",
                    "tool": name,
                    "action": action,
                    "approved": approval.approved,
                    "approver": approval.approver,
                    "decided_at": approval.decided_at,
                }
            )
            if not approval.approved:
                return [
                    {
                        "type": "text",
                        "text": "Human rejected the mutation; nothing was sent.",
                    }
                ]
        result = self._dispatch(name, args)
        if isinstance(result, Frame):
            return [
                {
                    "type": "image",
                    "data": base64.b64encode(result.image).decode("ascii"),
                    "mimeType": "image/png",
                },
                {
                    "type": "text",
                    "text": json.dumps(
                        {
                            "tier": result.tier,
                            "frame_id": result.frame_id,
                            "sha256": result.sha256,
                            "width": result.width,
                            "height": result.height,
                        },
                        sort_keys=True,
                    ),
                },
            ]
        return [{"type": "text", "text": json.dumps(result, sort_keys=True)}]

    def _policy_action(
        self, name: str, args: dict[str, Any]
    ) -> tuple[dict[str, Any] | None, bool]:
        base: dict[str, Any] = {"rationale": f"MCP request: {name}"}
        if name == "xr_set_pose":
            return {
                **base,
                "action": "set_pose",
                "target": args.get("target"),
                "target_position": args.get("position"),
                **(
                    {"target_quaternion": args["quaternion"]}
                    if "quaternion" in args
                    else {}
                ),
            }, True
        if name == "xr_move_smooth":
            return {
                **base,
                "action": "move_smooth",
                "target": args.get("target"),
                "target_position": args.get("position"),
                "duration_ms": args.get("duration_ms"),
                **(
                    {"target_quaternion": args["quaternion"]}
                    if "quaternion" in args
                    else {}
                ),
            }, True
        if name == "xr_controller_input":
            operation = args.get("operation")
            if operation == "press":
                return {
                    **base,
                    "action": "press",
                    "hand": args.get("hand"),
                    "action_name": args.get("action"),
                    "float_value": args.get("value"),
                }, True
            if operation == "vector2":
                return {
                    **base,
                    "action": "input_vector2",
                    "hand": args.get("hand"),
                    "action_name": args.get("action"),
                    "x": args.get("x"),
                    "y": args.get("y"),
                }, True
            if operation == "pulse":
                return {
                    **base,
                    "action": "pulse_button",
                    "hand": args.get("hand"),
                    "action_name": args.get("action"),
                    "hold_ms": args.get("hold_ms"),
                }, True
            raise ActionRejected("unknown controller operation")
        if name == "xr_hand_gesture":
            return {
                **base,
                "action": "hand_gesture",
                "hand": args.get("hand"),
                "gesture": args.get("gesture"),
                "strength": args.get("strength", 1.0),
            }, True
        if name == "xr_set_hand_joints":
            return {
                **base,
                "action": "set_hand_joints",
                "hand": args.get("hand"),
                "joints": args.get("joints"),
            }, True
        if name == "xr_set_gaze":
            return {
                **base,
                "action": "set_gaze",
                "target_world_pos": args.get("target_world_pos"),
                **({"origin": args["origin"]} if "origin" in args else {}),
            }, True
        if name == "xr_release_control":
            return {
                **base,
                "action": "release_control",
                "target": args.get("target", "all"),
            }, True
        if name.startswith("xr_custom_"):
            descriptor = self._custom.get(name)
            if descriptor is None:
                raise DriverError("unknown custom tool")
            tool_name = str(descriptor["name"])
            mutating = bool(descriptor.get("mutating", True))
            validate_custom_arguments(descriptor, args)
            return {
                **base,
                "action": "call_custom_tool",
                "tool_name": tool_name,
                "arguments": args,
            }, mutating
        return None, False

    def _dispatch(self, name: str, args: dict[str, Any]) -> Any:
        if name == "xr_get_session_state":
            return self._driver.xr_state()
        if name == "xr_inspect_scene":
            tree = self._driver.scene_tree(
                args.get("root", "/root"), args.get("depth", 6), args.get("include")
            )
            return tree_to_dict(tree)
        if name == "xr_list_ui_elements":
            return {"elements": self._driver.ui_elements()}
        if name == "xr_capture_view":
            return self._driver.capture_composited(
                allow_adb=self._allow_adb and args.get("allow_adb", False)
            )
        if name == "xr_spatial_query":
            return self._driver.spatial_query(args["op"], args["parameters"])
        if name == "xr_list_custom_tools":
            return {"tools": self._driver.list_custom_tools()}
        if name == "xr_read_hands":
            return {"hands": self._driver.read_hands(args.get("hand", "all"))}
        if name == "xr_set_pose":
            result = self._driver.set_pose(
                args["target"],
                tuple(args["position"]),
                tuple(args["quaternion"]) if "quaternion" in args else None,
            )
        elif name == "xr_move_smooth":
            result = self._driver.move_smooth(
                args["target"],
                tuple(args["position"]),
                args["duration_ms"],
                tuple(args["quaternion"]) if "quaternion" in args else None,
            )
        elif name == "xr_controller_input":
            operation = args["operation"]
            if operation == "press":
                self._driver.press(args["hand"], args["action"], args["value"])
                result = {"ok": True}
            elif operation == "vector2":
                result = self._driver.input_vector2(
                    args["hand"], args["action"], args["x"], args["y"]
                )
            else:
                result = self._driver.pulse_button(
                    args["hand"], args["action"], args["hold_ms"]
                )
        elif name == "xr_hand_gesture":
            result = self._driver.hand_gesture(
                args["hand"], args["gesture"], args.get("strength", 1.0)
            )
        elif name == "xr_set_hand_joints":
            result = self._driver.set_hand_joints(args["hand"], args["joints"])
        elif name == "xr_set_gaze":
            result = self._driver.set_gaze(
                tuple(args["target_world_pos"]),
                tuple(args["origin"]) if "origin" in args else None,
            )
        elif name == "xr_release_control":
            result = self._driver.release_control(args.get("target", "all"))
        elif name.startswith("xr_custom_"):
            descriptor = self._custom[name]
            result = self._driver.call_custom_tool(
                descriptor["name"],
                args,
                mutating=bool(descriptor.get("mutating", True)),
                description=descriptor["description"],
            )
        else:
            raise DriverError(f"unknown MCP tool {name!r}")
        return result


class StdioSession:
    """Sequential MCP stdio transport with fail-closed client elicitation."""

    def __init__(
        self, server: McpServer, input_stream: TextIO, output_stream: TextIO
    ) -> None:
        self.server = server
        self.input = input_stream
        self.output = output_stream
        self.elicitation = False
        self._approval_seq = 0
        self.server.set_decider(self.decide)

    def _write(self, message: Mapping[str, Any]) -> None:
        self.output.write(json.dumps(message, separators=(",", ":")) + "\n")
        self.output.flush()

    def _read(self) -> Mapping[str, Any]:
        line = self.input.readline()
        if not line:
            raise ApprovalUnavailable("MCP client closed during approval")
        value = json.loads(line)
        if not isinstance(value, dict):
            raise ApprovalUnavailable("invalid MCP message during approval")
        return value

    def serve(self) -> None:
        for line in self.input:
            if not line.strip():
                continue
            try:
                request = json.loads(line)
                if not isinstance(request, dict):
                    raise TypeError("request is not an object")
            except (json.JSONDecodeError, TypeError) as exc:
                self._write(McpServer._error(None, -32700, str(exc)))
                continue
            if request.get("method") == "initialize":
                params = request.get("params", {})
                capabilities = (
                    params.get("capabilities", {}) if isinstance(params, dict) else {}
                )
                self.elicitation = (
                    isinstance(capabilities, dict) and "elicitation" in capabilities
                )
            response = self.server.handle(request)
            if response is not None:
                self._write(response)

    def decide(self, diff: PlainLanguageDiff) -> bool:
        if not self.elicitation:
            raise ApprovalUnavailable(
                "MCP client does not support human elicitation; mutation was not sent"
            )
        self._approval_seq += 1
        rid = f"magic-lantern-approval-{self._approval_seq}"
        self._write(
            {
                "jsonrpc": "2.0",
                "id": rid,
                "method": "elicitation/create",
                "params": {
                    "message": render_card(diff),
                    "requestedSchema": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "approve": {
                                "type": "boolean",
                                "title": "Approve this exact action",
                            }
                        },
                        "required": ["approve"],
                    },
                },
            }
        )
        while True:
            response = self._read()
            if response.get("id") != rid:
                if str(response.get("method", "")).startswith("notifications/"):
                    continue
                raise ApprovalUnavailable(
                    "unexpected MCP message during human approval"
                )
            result = response.get("result")
            return bool(
                isinstance(result, dict)
                and result.get("action") == "accept"
                and isinstance(result.get("content"), dict)
                and result["content"].get("approve") is True
            )


def serve_stdio(
    server: McpServer,
    *,
    input_stream: TextIO | None = None,
    output_stream: TextIO | None = None,
) -> None:
    StdioSession(server, input_stream or sys.stdin, output_stream or sys.stdout).serve()


def _capabilities(value: str) -> frozenset[str]:
    granted = frozenset(item.strip() for item in value.split(",") if item.strip())
    allowed = MUTATING_ACTIONS | {"custom_tools"}
    unknown = granted - allowed
    if unknown:
        raise argparse.ArgumentTypeError(f"unknown capabilities: {sorted(unknown)}")
    return granted


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token-file", type=Path, required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9099)
    parser.add_argument("--capabilities", type=_capabilities, default=frozenset())
    parser.add_argument("--audit-log", type=Path, default=Path("runs/mcp-audit.jsonl"))
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--allow-adb", action="store_true")
    parser.add_argument("--adb-binary", default="adb")
    args = parser.parse_args(argv)
    try:
        capabilities = args.capabilities
        driver = GodotDriver(
            host=args.host,
            port=args.port,
            capabilities=capabilities,
            timeout_s=args.timeout,
            adb_binary=args.adb_binary,
        )
        driver.connect(token=read_token(args.token_file))
    except (OSError, DriverError, ValueError) as exc:
        print(f"Magic Lantern MCP could not connect: {exc}", file=sys.stderr)
        return 2
    server = McpServer(
        driver,
        capabilities=capabilities,
        gate=ApprovalGate(),
        audit=AuditLog(args.audit_log),
        allow_adb=args.allow_adb,
    )
    try:
        serve_stdio(server)
    finally:
        driver.close()
    return 0


MagicLanternMcpServer = McpServer


if __name__ == "__main__":
    raise SystemExit(main())
