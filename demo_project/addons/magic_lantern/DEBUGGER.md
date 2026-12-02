# S-07 — EngineDebugger channel availability matrix (W2-04-addon-debugger-matrix)

Channel: `magic_lantern:*` (protocol.gd `DEBUGGER_CAPTURE`), over
EngineDebugger message captures. Game-side endpoint: `editor_bridge.gd`.
The original matrix used `demo_project/addons/magic_lantern_debug_probe/`. The 2026-11-30
update adds and exercises the addon's production `plugin.gd` and
`debugger_plugin.gd`; the demo probe remains only an auto-play fixture.

Every cell is CONFIRMED by execution (evidence named) or UNTESTED with the
reason. Nothing here is claimed from documentation alone.

| Build / run type | Channel available? | Evidence |
|---|---|---|
| Editor run (game launched by the editor, debugger attached) | **CONFIRMED — full round trip** | 2026-10-30: windowed editor (`-e --magic-lantern-autoplay`, probe plugin) played `main.tscn`; game's harness server took `editor_rescan` over the wire; editor captured `magic_lantern:rescan`, ran `EditorInterface.get_resource_filesystem().scan()` (scanned=true), acked; game bridge received ack and replied `{ok: true, ack: ["rescan", true, ...]}`. Logs: `runs/w2-04-addon-debugger/24-editor.log`, `25-client.log`, game-side `user://magic_lantern_game_debug.log` |
| Game with `--remote-debug` to a listening editor (not editor-launched) | **CONFIRMED — channel connects (`is_active()` true) but the session is NOT active** (`EditorDebuggerSession.is_active()` false); editor captures do not fire. Editor-launched is the working shape. | `runs/w2-04-addon-debugger/07-editor-instrumented.log` (`sessions=1 states=[[false, false]]`), `08-game-instrumented.log` |
| Headless editor (`-e --headless`) as debugger host | **CONFIRMED — editor plugins load and register the capture; nothing listens on the debugger port** (connection refused from the game) | `runs/w2-04-addon-debugger/01-editor-import.log` (plugin loaded), `03-game-roundtrip.log` ("Remote Debugger: Unable to connect") |
| Plain process, no debugger (headless or not) == the release-export code path | **CONFIRMED — unavailable, fails loudly** | gdUnit4 `tests/editor_bridge_test.gd`: `channel_available()` false, `editor_rescan` → `{ok:false, error:"…EngineDebugger is inactive…"}`, connection stays up, push_warning asserted |
| Debug export binary | **SUPERSEDED by the 2026-11-30 actual-binary matrix below** | Original cell was untested; do not use the old inference. |
| Release export binary | **SUPERSEDED by the 2026-11-30 actual-binary matrix below** | Original cell was untested; actual unattached release now passes. |

## Executed protocol findings (recorded for the addon's future plugin.gd)

- Editor debugger listens on **6006**, not the oft-assumed 6007, on this
  4.7.1 install (netstat evidence in session logs).
- **Asymmetry:** editor-side `EditorDebuggerPlugin._capture` receives the full
  message (`magic_lantern:rescan`); the game-side capture callable receives
  the message with the capture prefix **stripped** (`ack`). `editor_bridge.gd`
  accepts both forms.
- The first editor filesystem scan after play can take >10 s; the bridge ack
  budget in the demo harness is 30 s (`ack_timeout_ms`, code-only knob).
- Editor-run games have stdout captured by the editor UI; the bridge logs to
  `user://magic_lantern_game_debug.log` for evidence.

## Protocol v3 / actual export update — 2026-11-30

Godot 4.7.1 stable (`a13da4feb`) and its already-installed matching Windows templates
were used. The new production editor assignment path passed in a disposable demo copy:
`assign_script` loaded and compiled a new Label script, mapped `/root/Main/StatusLabel`
to the edited scene, saved the scene, then a separately requested restart loaded it and
an independent property readback returned `production-editor-roundtrip`.

| Actual binary cell | Result |
|---|---|
| Windows debug export, no debugger | **PASS:** rescan and assignment return named `EngineDebugger is inactive` errors; readback and verified non-black T3 capture still work. |
| Windows release export, no debugger | **PASS:** same named errors; readback and verified non-black T3 capture still work. |
| Windows debug export with `--remote-debug tcp://127.0.0.1:6006` to a listening editor | **FAIL / OPEN:** game reports an active debugger but no editor capture round trip completes. After the demo's 30 s bound it returns `no matching editor ack; outcome unknown; do not retry automatically`. Do not claim this cell works. |

Godot 4.7.1 rejected the old bare `127.0.0.1:6006` form and explicitly required the
`tcp://` URI. An initial 8 s client timeout was also shorter than the demo's intentional
30 s editor-ack budget; extending it exposed the real no-ack result. These are execution
findings, not inferred support. Headset capture, T1, and human usability remain untested.
