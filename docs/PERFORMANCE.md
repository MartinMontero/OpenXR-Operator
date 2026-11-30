# Local inference measurement — 2026-11-30

This is a small executed benchmark, not a general performance promise. Hardware: the
existing AMD Ryzen 5 7530U-class Windows host using CPU inference; Ollama 0.40.16;
`qwen2.5vl:7b` (`5ced39dfa4ba` in `ollama list`); Godot 4.7.1 T3 demo capture. The task
was `Set the status label text to STATUS: RED`, with the real demo scene-tree fixture and
strict action schema. No action was executed by this benchmark.

| Case | Image | Wall time | Load | Prompt evaluation | Decode | Result |
|---|---:|---:|---:|---:|---:|---|
| Cold, original | 1152×648 | 96.339 s | 19.200 s | 65.906 s | 10.923 s / 57 tokens | valid `set_property` |
| First 768×432 copy | 768×432 | 98.516 s | 0.037 s | 85.295 s | 12.796 s / 57 tokens | valid `set_property` |
| Repeated identical 768×432 request | 768×432 | 12.203 s | 0.046 s | 0.221 s | 11.834 s / 57 tokens | valid `set_property` |

Ollama reported 1,394 prompt-evaluated tokens in all three cases. Therefore the image
resize did **not** reduce the reported token count or first-request latency on this
fixture. The third request demonstrates the value of model/prompt reuse, not a claimed
resize speedup. Decode remained approximately 4.5–5.2 tokens/s. No numeric latency SLO
has been approved, so the CPU-performance boundary remains open.

## Implemented measurement and preprocessing

- Ollama's documented duration fields remain nanoseconds and evaluation counts remain
  tokens. They are retained under their original names in `ModelResponse.usage`; total
  request duration is also carried separately in `duration_ns`.
- `AgentLoop` records model duration, usage, and inference-image filename in the audit
  event for each successful model response.
- `downscale_for_inference()` preserves the original capture and writes a bounded PNG
  copy (longest side 768 by default) for the model. This reduces image payload and memory
  pressure but is not represented as a proven inference-latency improvement.
- No hosted fallback, model substitution, approval change, or automatic action retry was
  introduced.

A future performance sign-off needs repeated cold/warm runs on representative complex XR
scene trees and captures, an agreed first-card and per-step latency budget, and equivalent
task-quality checks before claiming the boundary closed.

## Real release-agent cross-check

A separate two-step run against the actual release export used the complete agent path:
model, approval, protocol v3 mutation, readback, and audit. The first model response took
103.218 s (19.454 s load); after the image and tree changed, the second took 87.765 s.
The label became `STATUS: RED` and readback/audit verification passed. The model repeated
the same property mutation instead of finishing, so the run ended at `max_steps`. This
confirms instrumentation and execution, but also shows why the identical-request cache
result must not be generalized to normal changing observations or task reliability.
