# Swarm status

| Role | Session title | State | Current task | Updated |
|---|---|---|---|---|
| orchestrator | ml-orchestrator | W2-01-orchestrator-adapters done (evidence in swarm/done/) | awaiting worker reports / next orchestrator task | 2026-10-29 |
| engine worker | ml-w-addon | cards ready | W2-01..04-addon (server blocked on QA demo project) | 2026-10-29 |
| agent-core worker | ml-w-operator | cards ready | W2-01-operator-fsguard (no deps) | 2026-10-29 |
| ui worker | ml-w-ui | idle | — | — |
| layer worker | ml-w-layer | gated on D-04 | — | — |
| qa worker | ml-w-qa | cards ready | W2-01-qa-demo-project (first; unblocks integration tests) | 2026-10-29 |

Coordination rules: exclusive file ownership per role; contract changes via
swarm/requests/ ruled on by the orchestrator (recorded in swarm/decisions/);
task cards in swarm/tasks/ move to swarm/done/ only with executed evidence.
