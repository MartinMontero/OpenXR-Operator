# Wire protocol v4

Game process <-> agent. Loopback WebSocket on `127.0.0.1:9099`.

## Transport and authentication

- The first frame on every connection MUST be
  `{"cmd":"auth","token":"<64 hex>","protocol":4}` with a correlation `id`.
  Exactly one authentication attempt is allowed, with a 2-second deadline;
  failure closes with 1008. Token comparison is constant-time.
- Nothing dispatches before authentication, including error messages that
  confirm command names. A protocol mismatch closes with a clear error.
- Limits remain 1 MiB per inbound frame (close 1009), four concurrent peers,
  50 messages/second/peer (close 1008), and a 120-second idle timeout
  (close 1001).
- Every request carries `id`; every reply echoes the same integral `id`.
  Replies are JSON text frames, never binary frames.
- Frames are written to disk. The channel carries `{path, tier, sha256, ...}`,
  never base64 image data.
- Editor-side work uses the EngineDebugger capture channel
  (`openxr_operator:*`), never `EditorInterface` from the game process.

## Commands

Protocol v4 retains the v3 commands and adds the following Godot-native XR
surface. Both ends must change version together.

| Command | Purpose |
| --- | --- |
| `ping` | Authenticated liveness check. |
| `scene_tree` | Scene hierarchy with 3D transforms, world bounds, collision state, and interactive-control state where applicable. |
| `capture` | Verified T2 non-XR mirror or T3 desktop capture. Single-color/blank images are reported and never accepted as evidence. |
| `get_property`, `set_property` | Read or change a node property. |
| `inject` | Legacy `move_controller`/`press`, plus tracker pose, smooth motion, Vector2 input, timed button pulses, articulated hands/readback, gaze, and control release. |
| `restart_scene` | Restart the current scene after operator-side approval. |
| `editor_rescan`, `assign_script` | Editor filesystem and script-assignment integration. |
| `xr_state` | XR interface, blend/play-area mode, frame timing, head pose, and registered trackers. |
| `ui_elements` | Root Controls and SubViewport-backed 3D panel controls, including UV-derived world position and normal. |
| `spatial_query` | Deterministic `look_at`, `raycast`, `transform_point`, `distance_and_bounds`, and `room_entities` queries. |
| `list_custom_tools` | Discover validated descriptors from nodes in `magic_lantern_tools`. |
| `call_custom_tool` | Invoke a discovered app tool and return a JSON-safe result. |

The engine listener is not an authorization boundary for remote agents:
operator-side capability checks, human approval for mutations, and the
hash-chained audit log remain mandatory in the internal agent and MCP bridge.

## Version history

- v4 adds the eight native Godot XR capability groups and dynamic app tools.
- v3 was the original nine-action scene-editing contract.
