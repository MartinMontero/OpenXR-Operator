"""Boundary and security contract tests for model and action validation."""

from __future__ import annotations

import json
from typing import Any

import pytest

from magic_lantern.model import ModelError, parse_model_response
from magic_lantern.schema import (
    ALL_ACTIONS,
    MUTATING_ACTIONS,
    READ_ONLY_ACTIONS,
    ActionRejected,
    is_mutating,
    validate_action,
    validate_custom_arguments,
)


def test_empty_model_response_is_rejected_before_json_parsing() -> None:
    with pytest.raises(ModelError, match="^empty content from model$") as caught:
        parse_model_response("", "model", "backend", "native", 123)

    assert caught.value.__cause__ is None


def test_malformed_model_response_is_a_named_error_with_bounded_context() -> None:
    malformed = '{"action":"observe","rationale":"unterminated'

    with pytest.raises(ModelError, match="^non-JSON from model:") as caught:
        parse_model_response(malformed, "model", "backend", "native", 123)

    assert isinstance(caught.value.__cause__, json.JSONDecodeError)
    assert malformed in str(caught.value)


@pytest.mark.parametrize("content", ["null", "[]", '"text"', "0", "false"])
def test_valid_json_must_still_contain_an_object(content: str) -> None:
    with pytest.raises(ModelError, match="^model returned JSON that is not an object$"):
        parse_model_response(content, "model", "backend", "native", 123)


@pytest.mark.parametrize(
    "obj",
    [
        {},
        {"action": "unknown", "rationale": "not in the contract"},
        {"action": "observe", "rationale": "ok", "unexpected": True},
        {"action": "observe", "rationale": "x" * 501},
        {
            "action": "press",
            "rationale": "invalid hand",
            "hand": "middle",
            "action_name": "grab",
            "float_value": 0.0,
        },
        {
            "action": "press",
            "rationale": "above the input range",
            "hand": "left",
            "action_name": "grab",
            "float_value": 1.01,
        },
        {
            "action": "move_controller",
            "rationale": "position must be a 3D vector",
            "hand": "right",
            "position": [0.0, 1.0],
            "rotation": [0.0, 0.0, 0.0, 1.0],
        },
    ],
)
def test_action_schema_rejects_malformed_or_out_of_bounds_actions(
    obj: dict[str, Any],
) -> None:
    with pytest.raises(ActionRejected, match="^schema:") as caught:
        validate_action(obj, frozenset(MUTATING_ACTIONS))

    assert caught.value.__cause__ is not None


_COMPLETE_ACTIONS: dict[str, dict[str, Any]] = {
    "set_property": {
        "action": "set_property",
        "rationale": "update text",
        "path": "/root/Label",
        "property": "text",
        "value": "updated",
    },
    "write_code": {
        "action": "write_code",
        "rationale": "add a script",
        "file_path": "scripts/example.gd",
        "code": "extends Node\n",
    },
    "assign_script": {
        "action": "assign_script",
        "rationale": "attach a script",
        "path": "/root/Player",
        "script_path": "res://scripts/player.gd",
    },
    "move_controller": {
        "action": "move_controller",
        "rationale": "move into position",
        "hand": "right",
        "position": [0.0, 1.0, -0.5],
        "rotation": [0.0, 0.0, 0.0, 1.0],
    },
    "press": {
        "action": "press",
        "rationale": "grab an object",
        "hand": "right",
        "action_name": "grab",
        "float_value": 1.0,
    },
    "assert_property": {
        "action": "assert_property",
        "rationale": "verify text",
        "path": "/root/Label",
        "property": "text",
        "value": "expected",
    },
    "finish": {
        "action": "finish",
        "rationale": "task complete",
        "summary": "The requested change is complete.",
    },
}

_REQUIRED_FIELDS = {
    "set_property": ("path", "property", "value"),
    "write_code": ("file_path", "code"),
    "assign_script": ("path", "script_path"),
    "move_controller": ("hand", "position", "rotation"),
    "press": ("hand", "action_name", "float_value"),
    "assert_property": ("path", "property", "value"),
    "finish": ("summary",),
}


@pytest.mark.parametrize(
    ("action", "missing_field"),
    [
        (action, field)
        for action, fields in _REQUIRED_FIELDS.items()
        for field in fields
    ],
)
def test_every_action_specific_required_field_is_enforced(
    action: str, missing_field: str
) -> None:
    obj = dict(_COMPLETE_ACTIONS[action])
    del obj[missing_field]

    with pytest.raises(ActionRejected, match=rf"^{action} requires '{missing_field}'$"):
        validate_action(obj, frozenset({action}))


@pytest.mark.parametrize("value", [None, False, 0, ""])
def test_required_value_is_checked_for_presence_not_truthiness(value: Any) -> None:
    obj = dict(_COMPLETE_ACTIONS["set_property"], value=value)

    assert validate_action(obj, frozenset({"set_property"})) is obj


@pytest.mark.parametrize("action", sorted(MUTATING_ACTIONS))
def test_complete_mutating_action_still_requires_explicit_capability(
    action: str,
) -> None:
    obj = (
        dict(_COMPLETE_ACTIONS[action])
        if action in _COMPLETE_ACTIONS
        else {"action": "restart_scene", "rationale": "restart the scene"}
    )

    with pytest.raises(ActionRejected, match="not granted by flow capabilities"):
        validate_action(obj, frozenset())


def test_mutation_classification_covers_the_complete_action_vocabulary() -> None:
    assert READ_ONLY_ACTIONS.isdisjoint(MUTATING_ACTIONS)
    assert READ_ONLY_ACTIONS | MUTATING_ACTIONS == ALL_ACTIONS

    for action in ALL_ACTIONS:
        assert is_mutating(action) is (action in MUTATING_ACTIONS)
    assert is_mutating("not_an_action") is False


@pytest.mark.parametrize("parameters", [None, [], {}, {"type": "array"}])
def test_custom_tool_requires_an_object_json_schema(parameters: Any) -> None:
    with pytest.raises(ActionRejected, match="must be an object JSON Schema"):
        validate_custom_arguments({"parameters": parameters}, {})


def test_custom_tool_rejects_an_invalid_json_schema() -> None:
    tool = {
        "parameters": {
            "type": "object",
            "properties": {"value": {"type": "not-a-real-type"}},
        }
    }

    with pytest.raises(ActionRejected, match="invalid JSON Schema"):
        validate_custom_arguments(tool, {})
