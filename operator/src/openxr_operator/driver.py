"""Driver protocol (FROZEN contract — orchestrator-owned).

The seam that makes capture tiers (T1/T2/T3) and injection tiers (A1/A2/A3)
interchangeable. Everything above this protocol is engine-agnostic.
Frame carries the tier actually used, so a report can never claim a
fidelity it did not have.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

CaptureTier = Literal["t1", "t2", "t3"]
InjectTier = Literal["a1", "a2", "a3"]


@dataclass(frozen=True)
class Frame:
    image: bytes
    tier: CaptureTier
    frame_id: int
    sha256: str
    width: int
    height: int


@dataclass(frozen=True)
class TreeNode:
    name: str
    cls: str
    path: str
    visible: bool
    groups: tuple[str, ...]
    text: str | None
    children: tuple[TreeNode, ...]
    truncated_children: int
    # Additional wire fields (3D transforms, bounds, collision/control state).
    # Kept optional so existing alternative Driver implementations stay valid.
    metadata: dict[str, Any] = field(default_factory=dict)


class Driver(Protocol):
    def launch(self, scene: str, clean: bool = False) -> None: ...
    def shutdown(self) -> None: ...
    def capture(self, tier: CaptureTier | None = None) -> Frame: ...
    def scene_tree(
        self, root: str = "/root", depth: int = 6, include: list[str] | None = None
    ) -> TreeNode: ...
    def get_property(self, path: str, prop: str) -> Any: ...
    def set_property(self, path: str, prop: str, value: Any) -> None: ...
    def move_controller(
        self,
        hand: Literal["left", "right"],
        position: tuple[float, float, float],
        rotation: tuple[float, float, float, float],
        tier: InjectTier | None = None,
    ) -> None: ...
    def press(
        self,
        hand: Literal["left", "right"],
        action: str,
        value: float,
        tier: InjectTier | None = None,
    ) -> None: ...
    def xr_state(self) -> dict[str, Any]: ...
    def ui_elements(self) -> list[dict[str, Any]]: ...
    def capture_composited(self, allow_adb: bool = False) -> Frame: ...
    def set_pose(
        self,
        target: Literal["head", "left", "right"],
        position: tuple[float, float, float],
        quaternion: tuple[float, float, float, float] | None = None,
    ) -> dict[str, Any]: ...
    def move_smooth(
        self,
        target: Literal["head", "left", "right"],
        position: tuple[float, float, float],
        duration_ms: int,
        quaternion: tuple[float, float, float, float] | None = None,
    ) -> dict[str, Any]: ...
    def input_vector2(
        self, hand: Literal["left", "right"], action: str, x: float, y: float
    ) -> dict[str, Any]: ...
    def pulse_button(
        self, hand: Literal["left", "right"], action: str, hold_ms: int
    ) -> dict[str, Any]: ...
    def hand_gesture(
        self,
        hand: Literal["left", "right"],
        gesture: Literal["open", "fist", "pinch", "poke", "grab"],
        strength: float = 1.0,
    ) -> dict[str, Any]: ...
    def set_hand_joints(
        self, hand: Literal["left", "right"], joints: dict[str, Any]
    ) -> dict[str, Any]: ...
    def read_hands(
        self, hand: Literal["all", "left", "right"] = "all"
    ) -> dict[str, Any]: ...
    def set_gaze(
        self,
        target_world_pos: tuple[float, float, float],
        origin: tuple[float, float, float] | None = None,
    ) -> dict[str, Any]: ...
    def release_control(self, target: str = "all") -> dict[str, Any]: ...
    def spatial_query(
        self, op: str, parameters: dict[str, Any] | None = None
    ) -> dict[str, Any]: ...
    def list_custom_tools(self) -> list[dict[str, Any]]: ...
    def custom_tool(self, tool_name: str) -> dict[str, Any]: ...
    def call_custom_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        mutating: bool = True,
        description: str = "",
    ) -> Any: ...
    def editor_rescan(self) -> None: ...
    def assign_script(self, path: str, script_path: str) -> None: ...
    def restart_scene(self) -> None: ...

    @property
    def available_capture_tiers(self) -> list[CaptureTier]: ...
    @property
    def available_inject_tiers(self) -> list[InjectTier]: ...
