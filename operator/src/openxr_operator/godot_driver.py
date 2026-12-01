"""Operator-side client of wire protocol v4, behind the versioned Driver contract.

Card: swarm/tasks/W2-02-operator-driver.md (F-004, F-017 companion, F-012
propagation; audit TC-SEC-004; S-06). docs/contracts/wire-protocol.md is the
authority; this module never edits the contract.

Security behavior:
- Token-first auth with the protocol version in the auth frame. Any failure
  (close 1008, error reply, version mismatch) raises AuthError; no command is
  ever dispatched before a successful auth.
- Every request carries a correlation id; a mismatched or unsolicited reply
  id is a ProtocolError, never a guess (F-017 companion).
- Every mutating command passes schema.validate_action against the flow's
  capabilities BEFORE anything reaches the wire (TC-SEC-004 / F-004). A
  rejection is logged and raised locally; the fake-server tests assert that
  no frame was sent.
- Capture replies are verified before acceptance: declared tier must match,
  the sha256 must match the bytes on disk, and an engine-reported black
  frame is an error, never an artifact (TC-SEC-005 propagation).
- A bogus-tracker failure from the engine propagates as TrackerBindError
  and is logged (F-012 propagation; W2 exit gate, operator side).

Token sourcing: read_token() takes an operator-supplied configuration path.
fsguard deliberately does NOT apply here — it contains model-supplied paths;
the token path is trusted operator configuration, never model output.

S-06 (num_ctx budget): measured against the demo scene tree fixture with the
qwen2.5 tokenizer; see S06_MEASUREMENT below for the executed numbers.
"""

from __future__ import annotations

import hashlib
import io
import json
import logging
import re
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any, Literal

from websockets.exceptions import ConnectionClosed
from websockets.sync.client import ClientConnection, connect

from .driver import CaptureTier, Driver, Frame, InjectTier, TreeNode
from .schema import (
    ActionRejected,
    CapabilitySet,
    validate_action,
    validate_custom_arguments,
)

logger = logging.getLogger("openxr_operator.driver")

PROTOCOL_VERSION = 4
MAX_FRAME_BYTES = 1_048_576
_CAPTURE_TIERS = ("t1", "t2", "t3")
_MAX_CAPTURE_DIMENSION = 16384
_MAX_CAPTURE_PIXELS = 64_000_000

# Executed 2026-10-30 (Qwen/Qwen2.5-7B tokenizer.json via hf-mirror;
# tokenizers 0.23.3) against the demo scene tree fixture, D-17 compact render:
#   prompt (task + delimiters + compact tree): 336 tokens; system: 12;
#   one 768x432 frame: ~423 image tokens (28x28 patches) => 771 total.
#   num_ctx 8192 leaves 7,421 tokens (~91%) headroom on the demo scene.
#   Tree alone: pretty-printed 425 vs compact 263 tokens (-38%).
#   A full 1280x720 frame costs ~1,175 tokens: downscale for act(), keep
#   full-res only in artifacts. Re-measure on real XR-scale trees at W4.
S06_MEASUREMENT = (
    "771 tokens total (336 prompt + 12 system + ~423 frame) vs 8192 num_ctx; "
    "7,421 tokens headroom on the demo tree, measured 2026-10-30"
)


class DriverError(RuntimeError):
    """Any driver-level failure (transport, protocol, verification)."""


class ProtocolError(DriverError):
    """Wire-protocol violation, including reply-id mismatch (F-017)."""


class AuthError(DriverError):
    """Authentication or protocol-version negotiation failed."""


class CaptureVerificationError(DriverError):
    """Capture artifact failed tier/hash/black-frame verification."""


class TrackerBindError(DriverError):
    """Injection bound no XRController3D (F-012): a hard error, never a no-op."""


def read_token(path: Path) -> str:
    """Read the engine token from an operator-supplied path (see module docs)."""
    token = path.read_text(encoding="utf-8").strip()
    if len(token) != 64 or any(c not in "0123456789abcdefABCDEF" for c in token):
        raise AuthError(f"token file {path} does not contain 64 hex chars")
    return token


def _tree_from_dict(data: dict[str, Any]) -> TreeNode:
    children = tuple(
        _tree_from_dict(c) for c in data.get("children", []) if isinstance(c, dict)
    )
    return TreeNode(
        name=str(data.get("name", "")),
        cls=str(data.get("class", "")),
        path=str(data.get("path", "")),
        visible=bool(data.get("visible", True)),
        groups=tuple(str(g) for g in data.get("groups", [])),
        text=(str(data["text"]) if "text" in data else None),
        children=children,
        truncated_children=int(data.get("children_truncated", 0)),
        metadata={
            key: value
            for key, value in data.items()
            if key
            not in {
                "name",
                "class",
                "path",
                "visible",
                "groups",
                "text",
                "children",
                "children_truncated",
            }
        },
    )


class GodotDriver(Driver):
    """Synchronous WebSocket client for the addon's authenticated server."""

    def __init__(
        self,
        *,
        host: str = "127.0.0.1",
        port: int = 9099,
        capabilities: frozenset[str] | CapabilitySet = frozenset(),
        capture_tier: CaptureTier | None = None,
        timeout_s: float = 10.0,
        godot_binary: str | None = None,
        project: str | None = None,
        adb_binary: str = "adb",
        adb_timeout_s: float = 5.0,
    ) -> None:
        if host not in ("127.0.0.1", "localhost", "::1"):
            raise DriverError(f"engine channel is loopback-only, got {host!r}")
        self._url = f"ws://{host}:{port}"
        self._capabilities = capabilities
        self._capture_tier = capture_tier
        self._timeout_s = timeout_s
        self._godot_binary = godot_binary
        self._project = project
        self._adb_binary = adb_binary
        self._adb_timeout_s = adb_timeout_s
        self._ws: ClientConnection | None = None
        self._proc: subprocess.Popen[bytes] | None = None
        self._seq = 0
        self._frames = 0

    # -- transport ---------------------------------------------------------

    def connect(self, *, token: str) -> None:
        """Open the channel and authenticate. Nothing dispatches pre-auth."""
        self._ws = connect(
            self._url,
            open_timeout=self._timeout_s,
            close_timeout=1,
            max_size=MAX_FRAME_BYTES,
        )
        try:
            reply = self._request("auth", token=token, protocol=PROTOCOL_VERSION)
        except DriverError as exc:
            self.close()
            raise AuthError(f"authentication failed: {exc}") from exc
        if not reply.get("ok"):
            self.close()
            raise AuthError(f"authentication rejected: {reply.get('error')}")
        if reply.get("protocol") != PROTOCOL_VERSION:
            self.close()
            raise AuthError(
                f"protocol mismatch: server {reply.get('protocol')!r}, "
                f"client {PROTOCOL_VERSION}"
            )

    def close(self) -> None:
        if self._ws is not None:
            self._ws.close()
            self._ws = None

    def _conn(self) -> ClientConnection:
        if self._ws is None:
            raise DriverError("not connected; call connect() first")
        return self._ws

    def _request(self, cmd: str, **params: Any) -> dict[str, Any]:
        ws = self._conn()
        self._seq += 1
        rid = self._seq
        ws.send(json.dumps({"cmd": cmd, "id": rid, **params}))
        deadline = time.monotonic() + self._timeout_s
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ProtocolError(f"timeout waiting for reply to {cmd!r} id={rid}")
            try:
                raw = ws.recv(timeout=remaining)
            except TimeoutError as exc:
                raise ProtocolError(
                    f"timeout waiting for reply to {cmd!r} id={rid}"
                ) from exc
            except ConnectionClosed as exc:
                raise DriverError(
                    f"engine closed the channel during {cmd!r}: "
                    f"{exc.rcvd.code if exc.rcvd else 'no close frame'}"
                ) from exc
            if isinstance(raw, bytes):
                raise ProtocolError("binary frame on a JSON-only channel")
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ProtocolError("reply is not a JSON object")
            if data.get("id") != rid:
                raise ProtocolError(
                    f"reply id mismatch: sent {rid}, got {data.get('id')!r} (F-017)"
                )
            return data

    def _gate(self, action: dict[str, Any]) -> None:
        """Capability check BEFORE dispatch (TC-SEC-004). Logged on rejection."""
        try:
            validate_action(action, self._capabilities)
        except ActionRejected:
            logger.warning(
                "driver capability rejection before dispatch: action=%s path=%s",
                action.get("action"),
                action.get("path"),
            )
            raise

    # -- Driver contract ---------------------------------------------------

    def launch(self, scene: str, clean: bool = False) -> None:
        """Start the engine process (only when binary/project are configured).

        ``clean`` is advisory: no destructive cleanup is ever performed here;
        state reset semantics belong to the W3 flow runner.
        """
        if self._godot_binary is None or self._project is None:
            raise DriverError("launch requires godot_binary and project configured")
        if clean:
            logger.info("launch(clean=True): no destructive cleanup performed")
        self._proc = subprocess.Popen(
            [self._godot_binary, "--path", self._project, scene]
        )

    def shutdown(self) -> None:
        self.close()
        if self._proc is not None:
            self._proc.terminate()
            self._proc = None

    def capture(self, tier: CaptureTier | None = None) -> Frame:
        requested = tier or self._capture_tier
        params: dict[str, Any] = {"label": f"frame-{self._frames + 1:04d}"}
        if requested is not None:
            params["tier"] = requested
        reply = self._request("capture", **params)
        frame = reply.get("frame")
        if not isinstance(frame, dict):
            raise ProtocolError("capture reply has no frame object")
        return self._verify_frame(frame)

    def capture_composited(self, allow_adb: bool = False) -> Frame:
        """Capture host VR/desktop, or explicitly enabled alpha-blend ADB MR."""
        state = self.xr_state()
        if state.get("environment_blend_mode") != "ALPHA_BLEND" or not allow_adb:
            return self.capture()
        try:
            completed = subprocess.run(
                [self._adb_binary, "exec-out", "screencap", "-p"],
                capture_output=True,
                timeout=self._adb_timeout_s,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise DriverError(f"ADB MR capture unavailable: {exc}") from exc
        if completed.returncode != 0:
            detail = completed.stderr.decode("utf-8", "replace")[:200]
            raise DriverError(f"ADB MR capture failed: {detail}")
        width, height = self._decode_verified_png(completed.stdout)
        if self._capture_tier is not None and self._capture_tier != "t2":
            raise CaptureVerificationError("ADB MR capture has tier t2")
        self._frames += 1
        return Frame(
            image=completed.stdout,
            tier="t2",
            frame_id=self._frames,
            sha256=hashlib.sha256(completed.stdout).hexdigest(),
            width=width,
            height=height,
        )

    @staticmethod
    def _decode_verified_png(data: bytes) -> tuple[int, int]:
        from PIL import Image, UnidentifiedImageError

        try:
            with Image.open(io.BytesIO(data)) as probe:
                if probe.format != "PNG":
                    raise CaptureVerificationError("capture is not a PNG")
                width, height = probe.size
                if (
                    width <= 0
                    or height <= 0
                    or width > _MAX_CAPTURE_DIMENSION
                    or height > _MAX_CAPTURE_DIMENSION
                    or width * height > _MAX_CAPTURE_PIXELS
                ):
                    raise CaptureVerificationError("capture dimensions are unsafe")
                probe.verify()
            with Image.open(io.BytesIO(data)) as decoded:
                decoded.load()
                width, height = decoded.size
                if (
                    width <= 0
                    or height <= 0
                    or width > _MAX_CAPTURE_DIMENSION
                    or height > _MAX_CAPTURE_DIMENSION
                    or width * height > _MAX_CAPTURE_PIXELS
                ):
                    raise CaptureVerificationError("capture dimensions are unsafe")
                colors = decoded.convert("RGBA").getcolors(maxcolors=2)
                if colors is not None and len(colors) == 1:
                    raise CaptureVerificationError(
                        "single-color capture rejected (TC-SEC-005)"
                    )
                return width, height
        except CaptureVerificationError:
            raise
        except (
            UnidentifiedImageError,
            Image.DecompressionBombError,
            OSError,
            ValueError,
        ) as exc:
            raise CaptureVerificationError("capture is not a valid PNG") from exc

    def _verify_frame(self, frame: dict[str, Any]) -> Frame:
        tier = str(frame.get("tier", ""))
        if tier not in _CAPTURE_TIERS:
            raise CaptureVerificationError(f"unknown capture tier {tier!r}")
        if self._capture_tier is not None and tier != self._capture_tier:
            raise CaptureVerificationError(
                f"tier mismatch: flow declares {self._capture_tier}, "
                f"engine returned {tier}"
            )
        if frame.get("black") is True:
            raise CaptureVerificationError(
                "engine reported a black frame; not an artifact (TC-SEC-005)"
            )
        path = Path(str(frame.get("path", "")))
        try:
            image = path.read_bytes()
        except OSError as exc:
            raise CaptureVerificationError(f"frame not readable: {path}") from exc
        digest = hashlib.sha256(image).hexdigest()
        if digest != str(frame.get("sha256", "")):
            raise CaptureVerificationError(
                f"sha256 mismatch for {path}: engine {frame.get('sha256')!r}, "
                f"on disk {digest!r}"
            )
        width, height = self._decode_verified_png(image)
        if (
            int(frame.get("width", width)) != width
            or int(frame.get("height", height)) != height
        ):
            raise CaptureVerificationError("capture dimensions do not match the PNG")
        self._frames += 1
        return Frame(
            image=image,
            tier=tier,  # type: ignore[arg-type]
            frame_id=int(frame.get("frame_id", self._frames)),
            sha256=digest,
            width=width,
            height=height,
        )

    def scene_tree(
        self, root: str = "/root", depth: int = 6, include: list[str] | None = None
    ) -> TreeNode:
        params: dict[str, Any] = {"root": root, "depth": depth}
        if include is not None:
            params["include"] = include
        reply = self._request("scene_tree", **params)
        tree = reply.get("tree")
        if not isinstance(tree, dict):
            raise ProtocolError("scene_tree reply has no tree object")
        return _tree_from_dict(tree)

    def get_property(self, path: str, prop: str) -> Any:
        reply = self._request("get_property", path=path, property=prop)
        if "error" in reply:
            raise DriverError(f"get_property failed: {reply['error']}")
        return reply.get("value")

    def set_property(self, path: str, prop: str, value: Any) -> None:
        self._gate(
            {
                "action": "set_property",
                "rationale": "driver set_property",
                "path": path,
                "property": prop,
                "value": value,
            }
        )
        reply = self._request("set_property", path=path, property=prop, value=value)
        if "error" in reply:
            raise DriverError(f"set_property failed: {reply['error']}")

    def move_controller(
        self,
        hand: Literal["left", "right"],
        position: tuple[float, float, float],
        rotation: tuple[float, float, float, float],
        tier: InjectTier | None = None,
    ) -> None:
        self._gate(
            {
                "action": "move_controller",
                "rationale": "driver move_controller",
                "hand": hand,
                "position": list(position),
                "rotation": list(rotation),
            }
        )
        self._inject(
            "move_controller",
            hand=hand,
            position=list(position),
            rotation=list(rotation),
            tier=tier,
        )

    def press(
        self,
        hand: Literal["left", "right"],
        action: str,
        value: float,
        tier: InjectTier | None = None,
    ) -> None:
        self._gate(
            {
                "action": "press",
                "rationale": "driver press",
                "hand": hand,
                "action_name": action,
                "float_value": value,
            }
        )
        self._inject(
            "press", hand=hand, action_name=action, float_value=value, tier=tier
        )

    def _inject(self, op: str, **params: Any) -> dict[str, Any]:
        reply = self._request("inject", op=op, **params)
        if not reply.get("ok", False):
            logger.warning("injection rejected by engine: %s", reply.get("error"))
            raise TrackerBindError(
                f"injection bound nothing or was rejected: {reply.get('error')} "
                "(F-012: silent no-op injection is the worst outcome)"
            )

        return reply

    def xr_state(self) -> dict[str, Any]:
        reply = self._request("xr_state")
        state = reply.get("state")
        if not reply.get("ok") or not isinstance(state, dict):
            raise DriverError(f"xr_state failed: {reply.get('error', 'invalid reply')}")
        return state

    def ui_elements(self) -> list[dict[str, Any]]:
        reply = self._request("ui_elements")
        elements = reply.get("elements")
        if not reply.get("ok") or not isinstance(elements, list):
            raise DriverError(
                f"ui_elements failed: {reply.get('error', 'invalid reply')}"
            )
        return [dict(element) for element in elements]

    def set_pose(
        self,
        target: Literal["head", "left", "right"],
        position: tuple[float, float, float],
        quaternion: tuple[float, float, float, float] | None = None,
    ) -> dict[str, Any]:
        action: dict[str, Any] = {
            "action": "set_pose",
            "rationale": "driver set_pose",
            "target": target,
            "target_position": list(position),
        }
        params: dict[str, Any] = {"target": target, "target_position": list(position)}
        if quaternion is not None:
            action["target_quaternion"] = list(quaternion)
            params["target_quaternion"] = list(quaternion)
        self._gate(action)
        return self._inject("set_pose", **params)

    def move_smooth(
        self,
        target: Literal["head", "left", "right"],
        position: tuple[float, float, float],
        duration_ms: int,
        quaternion: tuple[float, float, float, float] | None = None,
    ) -> dict[str, Any]:
        action: dict[str, Any] = {
            "action": "move_smooth",
            "rationale": "driver move_smooth",
            "target": target,
            "target_position": list(position),
            "duration_ms": duration_ms,
        }
        params: dict[str, Any] = dict(action)
        params.pop("action")
        params.pop("rationale")
        if quaternion is not None:
            action["target_quaternion"] = list(quaternion)
            params["target_quaternion"] = list(quaternion)
        self._gate(action)
        return self._inject("move_smooth", **params)

    def input_vector2(
        self, hand: Literal["left", "right"], action: str, x: float, y: float
    ) -> dict[str, Any]:
        self._gate(
            {
                "action": "input_vector2",
                "rationale": "driver input_vector2",
                "hand": hand,
                "action_name": action,
                "x": x,
                "y": y,
            }
        )
        return self._inject("input_vector2", hand=hand, action=action, x=x, y=y)

    def pulse_button(
        self, hand: Literal["left", "right"], action: str, hold_ms: int
    ) -> dict[str, Any]:
        self._gate(
            {
                "action": "pulse_button",
                "rationale": "driver pulse_button",
                "hand": hand,
                "action_name": action,
                "hold_ms": hold_ms,
            }
        )
        return self._inject("pulse_button", hand=hand, action=action, hold_ms=hold_ms)

    def hand_gesture(
        self,
        hand: Literal["left", "right"],
        gesture: Literal["open", "fist", "pinch", "poke", "grab"],
        strength: float = 1.0,
    ) -> dict[str, Any]:
        self._gate(
            {
                "action": "hand_gesture",
                "rationale": "driver hand_gesture",
                "hand": hand,
                "gesture": gesture,
                "strength": strength,
            }
        )
        return self._inject(
            "hand_gesture", hand=hand, gesture=gesture, strength=strength
        )

    def set_hand_joints(
        self, hand: Literal["left", "right"], joints: dict[str, Any]
    ) -> dict[str, Any]:
        self._gate(
            {
                "action": "set_hand_joints",
                "rationale": "driver set_hand_joints",
                "hand": hand,
                "joints": joints,
            }
        )
        return self._inject("set_hand_joints", hand=hand, joints=joints)

    def read_hands(
        self, hand: Literal["all", "left", "right"] = "all"
    ) -> dict[str, Any]:
        reply = self._request("inject", op="read_hands", hand=hand)
        if not reply.get("ok") or not isinstance(reply.get("hands"), dict):
            raise DriverError(
                f"read_hands failed: {reply.get('error', 'invalid reply')}"
            )
        hands: dict[str, Any] = reply["hands"]
        return hands

    def set_gaze(
        self,
        target_world_pos: tuple[float, float, float],
        origin: tuple[float, float, float] | None = None,
    ) -> dict[str, Any]:
        action: dict[str, Any] = {
            "action": "set_gaze",
            "rationale": "driver set_gaze",
            "target_world_pos": list(target_world_pos),
        }
        if origin is not None:
            action["origin"] = list(origin)
        self._gate(action)
        params = {
            key: value
            for key, value in action.items()
            if key not in {"action", "rationale"}
        }
        return self._inject("set_gaze", **params)

    def release_control(self, target: str = "all") -> dict[str, Any]:
        self._gate(
            {
                "action": "release_control",
                "rationale": "driver release_control",
                "target": target,
            }
        )
        return self._inject("release_control", target=target)

    def spatial_query(
        self, op: str, parameters: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        values = parameters or {}
        action = {
            "action": "spatial_query",
            "rationale": "driver spatial_query",
            "op": op,
            "parameters": values,
        }
        validate_action(action, self._capabilities)
        reply = self._request("spatial_query", op=op, **values)
        if not reply.get("ok") or not isinstance(reply.get("result"), dict):
            raise DriverError(
                f"spatial_query failed: {reply.get('error', 'invalid reply')}"
            )
        result: dict[str, Any] = reply["result"]
        return result

    def list_custom_tools(self) -> list[dict[str, Any]]:
        reply = self._request("list_custom_tools")
        tools = reply.get("tools")
        if not reply.get("ok") or not isinstance(tools, list):
            raise DriverError("list_custom_tools returned an invalid reply")
        validated: list[dict[str, Any]] = []
        names: set[str] = set()
        for raw in tools:
            if not isinstance(raw, dict):
                raise ProtocolError("custom tool descriptor is not an object")
            name = raw.get("name")
            description = raw.get("description")
            mutating = raw.get("mutating", True)
            parameters = raw.get("parameters")
            if (
                not isinstance(name, str)
                or not name
                or re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", name) is None
                or name in names
                or not isinstance(description, str)
                or not isinstance(mutating, bool)
                or not isinstance(parameters, dict)
                or parameters.get("type") != "object"
            ):
                raise ProtocolError("invalid or duplicate custom tool descriptor")
            import jsonschema

            try:
                jsonschema.validators.validator_for(parameters).check_schema(parameters)
            except jsonschema.SchemaError as exc:
                raise ProtocolError("invalid custom tool JSON Schema") from exc
            names.add(name)
            validated.append({**raw, "mutating": mutating})
        return validated

    def custom_tool(self, tool_name: str) -> dict[str, Any]:
        for tool in self.list_custom_tools():
            if tool["name"] == tool_name:
                return tool
        raise DriverError(f"unknown custom tool {tool_name!r}")

    def call_custom_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        mutating: bool = True,
        description: str = "",
    ) -> Any:
        tool = self.custom_tool(tool_name)
        # The live descriptor, never a caller assertion, decides mutability.
        actual_mutating = bool(tool.get("mutating", True))
        action = {
            "action": "call_custom_tool",
            "rationale": description or tool["description"],
            "tool_name": tool_name,
            "arguments": arguments,
        }
        validate_action(action, self._capabilities, custom_mutating=actual_mutating)
        validate_custom_arguments(tool, arguments)
        reply = self._request(
            "call_custom_tool", tool_name=tool_name, arguments=arguments
        )
        if not reply.get("ok"):
            raise DriverError(
                f"custom tool failed: {reply.get('error', 'unknown error')}"
            )
        return reply.get("result")

    def editor_rescan(self) -> None:
        reply = self._request("editor_rescan")
        if not reply.get("ok", False):
            raise DriverError(f"editor_rescan failed: {reply.get('error', 'no reply')}")

    def assign_script(self, path: str, script_path: str) -> None:
        """Assign a project script in the editor, after local capability checks."""
        self._gate(
            {
                "action": "assign_script",
                "rationale": "driver assign_script",
                "path": path,
                "script_path": script_path,
            }
        )
        request_id = uuid.uuid4().hex
        reply = self._request(
            "assign_script",
            path=path,
            script_path=script_path,
            request_id=request_id,
        )
        if not reply.get("ok", False):
            raise DriverError(f"assign_script failed: {reply.get('error', 'no reply')}")

    def restart_scene(self) -> None:
        self._gate({"action": "restart_scene", "rationale": "driver restart_scene"})
        reply = self._request("restart_scene")
        if "error" in reply:
            raise DriverError(f"restart_scene failed: {reply['error']}")

    @property
    def available_capture_tiers(self) -> list[CaptureTier]:
        if self._capture_tier is not None:
            return [self._capture_tier]
        return ["t2", "t3"]  # v1 ships T2/T3 (D-04); T1 is layer-gated

    @property
    def available_inject_tiers(self) -> list[InjectTier]:
        return ["a3"]  # A1/A2 require runtime extension or the API layer
