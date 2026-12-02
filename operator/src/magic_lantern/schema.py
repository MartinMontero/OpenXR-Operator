"""Strict Wire Protocol v4 action schemas and deny-all capabilities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

READ_ONLY_ACTIONS = frozenset(
    {
        "observe",
        "assert_property",
        "finish",
        "get_xr_state",
        "list_ui_elements",
        "read_hands",
        "spatial_query",
        "list_custom_tools",
    }
)
MUTATING_ACTIONS = frozenset(
    {
        "set_property",
        "write_code",
        "assign_script",
        "move_controller",
        "press",
        "restart_scene",
        "set_pose",
        "move_smooth",
        "input_vector2",
        "pulse_button",
        "hand_gesture",
        "set_hand_joints",
        "set_gaze",
        "release_control",
        "call_custom_tool",  # fail closed unless a live descriptor proves read-only
    }
)
ALL_ACTIONS = READ_ONLY_ACTIONS | MUTATING_ACTIONS

_NUMBER = {"type": "number"}
_VEC3 = {"type": "array", "items": _NUMBER, "minItems": 3, "maxItems": 3}
_VEC4 = {"type": "array", "items": _NUMBER, "minItems": 4, "maxItems": 4}
_PATH = {"type": "string", "maxLength": 512}
_HAND = {"type": "string", "enum": ["left", "right"]}
_ACTION_NAME = {"type": "string", "minLength": 1, "maxLength": 64}
_JOINT_TRANSFORM = {
    "type": "object",
    "additionalProperties": False,
    "properties": {"position": _VEC3, "quaternion": _VEC4},
    "minProperties": 1,
}

_REQUIRED_FIELDS: dict[str, tuple[str, ...]] = {
    "set_property": ("path", "property", "value"),
    "write_code": ("file_path", "code"),
    "assign_script": ("path", "script_path"),
    "move_controller": ("hand", "position", "rotation"),
    "press": ("hand", "action_name", "float_value"),
    "assert_property": ("path", "property", "value"),
    "restart_scene": (),
    "observe": (),
    "finish": ("summary",),
    "get_xr_state": (),
    "list_ui_elements": (),
    "list_custom_tools": (),
    "set_pose": ("target", "target_position"),
    "move_smooth": ("target", "target_position", "duration_ms"),
    "input_vector2": ("hand", "action_name", "x", "y"),
    "pulse_button": ("hand", "action_name", "hold_ms"),
    "hand_gesture": ("hand", "gesture"),
    "set_hand_joints": ("hand", "joints"),
    "read_hands": (),
    "set_gaze": ("target_world_pos",),
    "release_control": (),
    "spatial_query": ("op", "parameters"),
    "call_custom_tool": ("tool_name", "arguments"),
}

_PAYLOADS: dict[str, dict[str, Any]] = {
    "set_property": {
        "path": _PATH,
        "property": {"type": "string", "maxLength": 128},
        "value": {},
    },
    "write_code": {"file_path": _PATH, "code": {"type": "string", "maxLength": 65536}},
    "assign_script": {"path": _PATH, "script_path": _PATH},
    "move_controller": {"hand": _HAND, "position": _VEC3, "rotation": _VEC4},
    "press": {
        "hand": _HAND,
        "action_name": _ACTION_NAME,
        "float_value": {"type": "number", "minimum": -1.0, "maximum": 1.0},
    },
    "assert_property": {
        "path": _PATH,
        "property": {"type": "string", "maxLength": 128},
        "value": {},
    },
    "finish": {"summary": {"type": "string", "maxLength": 1000}},
    "set_pose": {
        "target": {"enum": ["head", "left", "right"]},
        "target_position": _VEC3,
        "target_quaternion": _VEC4,
    },
    "move_smooth": {
        "target": {"enum": ["head", "left", "right"]},
        "target_position": _VEC3,
        "target_quaternion": _VEC4,
        "duration_ms": {"type": "integer", "minimum": 16, "maximum": 10000},
    },
    "input_vector2": {
        "hand": _HAND,
        "action_name": _ACTION_NAME,
        "x": {"type": "number", "minimum": -1.0, "maximum": 1.0},
        "y": {"type": "number", "minimum": -1.0, "maximum": 1.0},
    },
    "pulse_button": {
        "hand": _HAND,
        "action_name": _ACTION_NAME,
        "hold_ms": {"type": "integer", "minimum": 16, "maximum": 5000},
    },
    "hand_gesture": {
        "hand": _HAND,
        "gesture": {"enum": ["open", "fist", "pinch", "poke", "grab"]},
        "strength": {"type": "number", "minimum": 0.0, "maximum": 1.0},
    },
    "set_hand_joints": {
        "hand": _HAND,
        "joints": {
            "type": "object",
            "minProperties": 1,
            "additionalProperties": _JOINT_TRANSFORM,
        },
    },
    "read_hands": {"hand": {"enum": ["all", "left", "right"]}},
    "set_gaze": {"target_world_pos": _VEC3, "origin": _VEC3},
    "release_control": {
        "target": {"enum": ["all", "head", "left", "right", "hands", "gaze"]}
    },
    "spatial_query": {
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
    "call_custom_tool": {
        "tool_name": {"type": "string", "minLength": 1, "maxLength": 64},
        "arguments": {"type": "object"},
    },
}


def _variant(action: str) -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["action", "rationale", *_REQUIRED_FIELDS[action]],
        "properties": {
            "action": {"const": action},
            "rationale": {"type": "string", "maxLength": 500},
            **_PAYLOADS.get(action, {}),
        },
    }


ACTION_SCHEMAS = {action: _variant(action) for action in sorted(ALL_ACTIONS)}
ACTION_SCHEMA: dict[str, Any] = {"oneOf": list(ACTION_SCHEMAS.values())}


@dataclass(frozen=True)
class CapabilitySet:
    """Typed flags plus a legacy action set; every field defaults to denied."""

    actions: frozenset[str] = frozenset()
    custom_tools: bool = False
    set_pose: bool = False
    move_smooth: bool = False
    input_vector2: bool = False
    pulse_button: bool = False
    hand_gesture: bool = False
    set_hand_joints: bool = False
    set_gaze: bool = False
    release_control: bool = False

    def granted(self) -> frozenset[str]:
        flags = {
            "custom_tools": self.custom_tools,
            **{
                name: getattr(self, name)
                for name in (
                    "set_pose",
                    "move_smooth",
                    "input_vector2",
                    "pulse_button",
                    "hand_gesture",
                    "set_hand_joints",
                    "set_gaze",
                    "release_control",
                )
            },
        }
        return self.actions | frozenset(
            name for name, enabled in flags.items() if enabled
        )


class ActionRejected(ValueError):
    pass


def _granted(capabilities: frozenset[str] | CapabilitySet) -> frozenset[str]:
    return (
        capabilities.granted()
        if isinstance(capabilities, CapabilitySet)
        else capabilities
    )


def validate_action(
    obj: dict[str, Any],
    capabilities: frozenset[str] | CapabilitySet,
    *,
    custom_mutating: bool | None = None,
    enforce_capability: bool = True,
) -> dict[str, Any]:
    """Validate one exact variant, then enforce its pre-dispatch capability."""
    import jsonschema

    action = obj.get("action")
    if action in _REQUIRED_FIELDS:
        # Preserve the established actionable missing-field error rather than
        # exposing a backend-specific JSON Schema pointer to non-developers.
        for field in _REQUIRED_FIELDS[action]:
            if field not in obj:
                raise ActionRejected(f"{action} requires '{field}'")
    try:
        jsonschema.validate(obj, ACTION_SCHEMA)
    except jsonschema.ValidationError as exc:
        raise ActionRejected(f"schema: {exc.message}") from exc
    kind = obj["action"]
    if not enforce_capability:
        return obj
    granted = _granted(capabilities)
    if kind == "call_custom_tool":
        mutating = True if custom_mutating is None else custom_mutating
        if mutating and not ({"custom_tools", "call_custom_tool"} & granted):
            raise ActionRejected(
                f"'custom_tools' not granted by flow capabilities {sorted(granted)}"
            )
    elif kind in MUTATING_ACTIONS and kind not in granted:
        raise ActionRejected(
            f"'{kind}' not granted by flow capabilities {sorted(granted)}"
        )
    return obj


def validate_custom_arguments(tool: dict[str, Any], arguments: dict[str, Any]) -> None:
    """Apply the discovered tool's own JSON Schema before approval/execution."""
    import jsonschema

    schema = tool.get("parameters")
    if not isinstance(schema, dict) or schema.get("type") != "object":
        raise ActionRejected("custom tool parameters must be an object JSON Schema")
    try:
        jsonschema.validators.validator_for(schema).check_schema(schema)
        jsonschema.validate(arguments, schema)
    except jsonschema.SchemaError as exc:
        raise ActionRejected("custom tool has an invalid JSON Schema") from exc
    except jsonschema.ValidationError as exc:
        raise ActionRejected(f"custom tool arguments: {exc.message}") from exc


def is_mutating(action: str, *, custom_mutating: bool | None = None) -> bool:
    if action == "call_custom_tool" and custom_mutating is not None:
        return custom_mutating
    return action in MUTATING_ACTIONS
