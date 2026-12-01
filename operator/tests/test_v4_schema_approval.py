from __future__ import annotations

from typing import Any

import pytest

from openxr_operator.approval import describe_action
from openxr_operator.schema import (
    ACTION_SCHEMAS,
    ActionRejected,
    CapabilitySet,
    validate_action,
)


def _action(kind: str, **payload: Any) -> dict[str, Any]:
    return {"action": kind, "rationale": "test", **payload}


def test_every_action_variant_is_closed_and_v4_actions_validate() -> None:
    assert all(
        schema["additionalProperties"] is False for schema in ACTION_SCHEMAS.values()
    )
    actions = [
        _action("get_xr_state"),
        _action("list_ui_elements"),
        _action(
            "spatial_query",
            op="look_at",
            parameters={"from": [0, 0, 0], "target": [0, 0, -1]},
        ),
        _action("set_pose", target="head", target_position=[0, 1, 2]),
        _action(
            "move_smooth", target="left", target_position=[0, 1, 2], duration_ms=100
        ),
        _action("input_vector2", hand="left", action_name="thumbstick", x=0.1, y=-0.2),
        _action("pulse_button", hand="right", action_name="primary", hold_ms=50),
        _action("hand_gesture", hand="left", gesture="pinch", strength=0.5),
        _action(
            "set_hand_joints",
            hand="right",
            joints={"thumb_tip": {"position": [0, 0, -1]}},
        ),
        _action("set_gaze", target_world_pos=[0, 1, -2]),
        _action("release_control", target="all"),
    ]
    for action in actions:
        validate_action(action, frozenset({action["action"]}))


def test_cross_action_fields_and_bad_values_are_rejected() -> None:
    with pytest.raises(ActionRejected, match="schema"):
        validate_action(
            _action("set_pose", target="left", target_position=[0, 0, 0], hand="left"),
            frozenset({"set_pose"}),
        )
    with pytest.raises(ActionRejected, match="schema"):
        validate_action(
            _action(
                "move_smooth", target="left", target_position=[0, 0, 0], duration_ms=1
            ),
            frozenset({"move_smooth"}),
        )
    with pytest.raises(ActionRejected, match="schema"):
        validate_action(
            _action(
                "set_hand_joints",
                hand="left",
                joints={"thumb_tip": {"position": [0, 0, 0], "unexpected": 1}},
            ),
            frozenset({"set_hand_joints"}),
        )


def test_custom_tool_capability_fails_closed_unless_descriptor_is_read_only() -> None:
    action = _action("call_custom_tool", tool_name="app_tool", arguments={})
    with pytest.raises(ActionRejected, match="custom_tools"):
        validate_action(action, frozenset())
    validate_action(action, CapabilitySet(custom_tools=True))
    validate_action(action, frozenset(), custom_mutating=False)


def test_new_plain_language_approval_summaries_expose_effect_and_arguments() -> None:
    smooth = describe_action(
        _action(
            "move_smooth", target="head", target_position=[1, 2, 3], duration_ms=500
        )
    )
    assert "Smoothly move" in smooth.title
    assert any("500 milliseconds" in line for line in smooth.lines)
    custom = describe_action(
        _action(
            "call_custom_tool",
            tool_name="reset_stage",
            tool_description="Reset the stage",
            arguments={"label": "idle"},
        )
    )
    assert any("Reset the stage" in line for line in custom.lines)
    assert any("label: 'idle'" in line for line in custom.lines)
    vector = describe_action(
        _action("input_vector2", hand="left", action_name="thumbstick", x=0.5, y=-0.25)
    )
    assert "Horizontal: 0.5" in vector.lines
