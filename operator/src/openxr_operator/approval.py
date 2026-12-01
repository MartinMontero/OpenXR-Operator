"""Diff-then-approve gate with D-14 plain-language summaries (kit §3.4).

No file write, property change, script assignment, injection, or scene restart
executes without a human seeing a summary and approving it. The approval
surface speaks plain language: a non-developer can judge every proposed
mutation. Raw JSON is never the approval view; the model's rationale is shown
as a *quote from an untrusted source*, not as truth.

D-06: there is no auto-approve switch in v1. Rejections are recorded with the
proposed diff, exactly like approvals — the audit log must be able to answer
"what did the agent try to do, and who allowed it?"
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

logger = logging.getLogger("openxr_operator.approval")


@dataclass(frozen=True)
class PlainLanguageDiff:
    """What the human actually reviews. No raw JSON in this view."""

    title: str
    lines: tuple[str, ...]
    rationale: str  # the model's stated reason, quoted and labelled untrusted
    action: dict[str, Any] = field(repr=False)  # for the audit record, not the UI


@dataclass(frozen=True)
class ApprovalRecord:
    approved: bool
    diff: PlainLanguageDiff
    decided_at: str
    approver: str = "human"


def summarize(action: dict[str, Any]) -> PlainLanguageDiff:
    """Render one validated action as a plain-language review card."""
    kind = action.get("action")
    rationale = str(action.get("rationale", ""))
    lines: tuple[str, ...]
    if kind == "set_property":
        title = "Change a property in your scene"
        lines = (
            f"Node: {action.get('path')}",
            f'Set "{action.get("property")}" to: {_short(action.get("value"))}',
        )
    elif kind == "write_code":
        code = str(action.get("code", ""))
        title = "Write a script file"
        lines = (
            f"File: {action.get('file_path')}",
            f"Size: {len(code.splitlines())} lines",
            "The full script is shown below this card for review.",
        )
    elif kind == "assign_script":
        title = "Attach a script to a node"
        lines = (
            f"Node: {action.get('path')}",
            f"Script: {action.get('script_path')}",
            "The edited scene will be saved. Restarting the running scene is a separate approval.",
        )
    elif kind == "move_controller":
        title = f"Move the {action.get('hand')} controller"
        lines = (
            f"New position: {action.get('position')}",
            f"New rotation: {action.get('rotation')}",
        )
    elif kind == "press":
        title = f'Press "{action.get("action_name")}" on the {action.get("hand")} controller'
        lines = (f"Strength: {action.get('float_value')}",)
    elif kind == "set_pose":
        title = f"Move the {action.get('target')} pose"
        lines = (
            f"New position: {action.get('target_position')}",
            f"New rotation: {action.get('target_quaternion', 'keep current rotation')}",
        )
    elif kind == "move_smooth":
        title = f"Smoothly move the {action.get('target')} pose"
        lines = (
            f"Destination: {action.get('target_position')}",
            f"Rotation: {action.get('target_quaternion', 'keep current rotation')}",
            f"Travel time: {action.get('duration_ms')} milliseconds",
            "The app receives frame-by-frame motion and velocity.",
        )
    elif kind == "input_vector2":
        title = (
            f'Move "{action.get("action_name")}" on the {action.get("hand")} controller'
        )
        lines = (f"Horizontal: {action.get('x')}", f"Vertical: {action.get('y')}")
    elif kind == "pulse_button":
        title = f'Pulse "{action.get("action_name")}" on the {action.get("hand")} controller'
        lines = (f"Hold for: {action.get('hold_ms')} milliseconds, then release",)
    elif kind == "hand_gesture":
        title = (
            f"Make a {action.get('gesture')} gesture with the {action.get('hand')} hand"
        )
        lines = (f"Gesture strength: {action.get('strength', 1.0)}",)
    elif kind == "set_hand_joints":
        joints = action.get("joints", {})
        title = f"Set individual joints on the {action.get('hand')} hand"
        lines = (
            f"Joints: {', '.join(str(name) for name in joints)}",
            "Each listed joint moves to the reviewed position or rotation.",
        )
    elif kind == "set_gaze":
        title = "Aim synthetic eye gaze"
        lines = (f"Look at world position: {action.get('target_world_pos')}",)
    elif kind == "release_control":
        title = "Return synthetic XR control"
        lines = (
            f"Release: {action.get('target', 'all')}",
            "Restore the original hardware tracking where available.",
        )
    elif kind == "call_custom_tool":
        title = f'Run the app tool "{action.get("tool_name")}"'
        description = action.get("tool_description", "No tool description supplied.")
        arguments = action.get("arguments", {})
        argument_lines = tuple(
            f"{name}: {_short(value)}" for name, value in arguments.items()
        ) or ("Arguments: none",)
        lines = (f"What the tool does: {description}", *argument_lines)
    elif kind == "restart_scene":
        title = "Restart the current scene"
        lines = ("Anything unsaved in the running scene is lost.",)
    else:
        title = f"Action: {kind}"
        lines = (str({k: v for k, v in action.items() if k != "rationale"}),)
    return PlainLanguageDiff(
        title=title, lines=lines, rationale=rationale, action=action
    )


def describe_action(action: dict[str, Any]) -> PlainLanguageDiff:
    """Public v4 name for the same canonical plain-language summary."""
    return summarize(action)


def _short(value: Any, limit: int = 120) -> str:
    text = repr(value)
    return text if len(text) <= limit else text[: limit - 3] + "..."


class ApprovalGate:
    """The unbypassable gate. Every mutating action needs an ApprovalRecord."""

    def request(
        self,
        action: dict[str, Any],
        *,
        decide: Callable[[PlainLanguageDiff], bool],
    ) -> ApprovalRecord:
        """Present the plain-language diff; record the human's decision.

        ``decide`` is the human surface (CLI prompt, web UI dialog, or a test
        double). It returns True to approve, False to reject. The rejection
        record carries the proposed diff, so nothing is tried invisibly.
        """
        diff = summarize(action)
        approved = bool(decide(diff))
        record = ApprovalRecord(
            approved=approved,
            diff=diff,
            decided_at=datetime.now(UTC).isoformat(),
        )
        logger.info(
            "approval decision: %s action=%s title=%r",
            "APPROVED" if approved else "REJECTED",
            action.get("action"),
            diff.title,
        )
        return record


def render_card(diff: PlainLanguageDiff) -> str:
    """Text rendering shared by the CLI prompt and the web UI."""
    body = "\n".join(f"  {line}" for line in diff.lines)
    rationale = diff.rationale or "(none given)"
    return (
        f"{diff.title}\n{body}\n\n"
        f"Why the agent says it wants to do this (its words, not verified):\n"
        f"  {rationale}\n"
    )
