# Model Tiers and Allocation

Single source for model tiers, the default split by task size, effort per step, concurrency and session lifecycle. The toolkit never hardcodes a model: you choose one per tier in `config.json` and run `scripts/configure.py`, which fills the placeholders below.

## 1. Tiers

| Tier | Model | Use |
| :--- | :--- | :--- |
| **Frontier** (expensive, short quota) | `{{FRONTIER_MODEL}}` | Complex architecture, financial risk (payments, refunds), security/data isolation/concurrency, plans and audits of size L, every plan audit |
| **Main** (most of the work) | `{{MAIN_MODEL}}` | Implementation, tests, frontend, scripts, plans and reviews of size S/M |
| **Light** (operations and writing) | `{{LIGHT_MODEL}}` | Docs, READMEs, runbooks, daily log, reports, message drafts |

## 2. Fixed rules

- **Prose documentation runs on the light tier**, including the closing docs phase of a code epic. Skills and agent prompts are not documentation: they change agent behavior, so they are written and edited on the frontier tier.
- **Frontier cap:** at most 2 concurrent frontier sessions across all projects. Parallel tasks run mostly on the main tier. Frontier never goes to mechanical work.
- **`plan-auditor` always runs on the frontier tier**, whoever wrote the plan. If the tech lead runs on another agent runtime, launch the auditor as a separate worker with `--model {{FRONTIER_MODEL}}`.

## 3. Default split by size

The orchestrator asks for the tech lead's agent and model at dispatch. From then on the split below applies and is recorded in the `STATE.md` header without asking again. The tech lead asks the user only to deviate from it (frontier cap reached, risk higher than the size suggests).

| Step | S | M | L or critical risk* |
| :--- | :--- | :--- | :--- |
| Diagnosis (`start-issue`) | session model | session model | session model |
| Plan (`plan-specifier`) | — | Main | Frontier |
| Plan audit | — | Frontier | Frontier |
| Phases (`jit-phase-runner`) | Main | Main | Main |
| `code-reviewer` | Main | Main | Frontier |
| `security-auditor` / layer auditors / `cross-verifier` | — | Main | Frontier |

\* payments, auth/data isolation, destructive migration or concurrency.

## 4. Effort per step

Long reasoning only where it changes the outcome. Pass `--effort` to `orca agent launch` (requires `--model`) or `effort` to the native subagent.

| Step | Effort |
| :--- | :--- |
| Plan, plan audit, `security-auditor` | `high` |
| Diagnosis, phases with business logic, `code-reviewer`, `cross-verifier`, layer auditors | `medium` |
| Mechanical phases (rename, copy, config, test tweak), docs, daily log, reports | `low` |

## 5. Clean sessions

- End the subagent/worker at the end of each JIT phase; the next one starts by reading only `tasks.md` and the recent diff. This avoids accumulated bias, reduces cache reads and avoids context overflow.
- A continuous session above 35–40 turns or ~70% context: save everything to `STATE.md`, then compact or end at the end of the phase.

## 6. Quota exhausted (`PAUSED_QUOTA`)

On `Usage limit reached` or when credits run out:
1. `STATE.md` → `Status: PAUSED_QUOTA`, with the reason and the expected reset time under `Pending Decisions and Blockers`.
2. The orchestrator shows the block on the radar.
3. The worktree stays untouched until the quota returns or the user switches model.

---

### Related Documentation

- [SKILL.md](./SKILL.md) - Tech lead flow
- [orca.md](./orca.md) - Launching workers with `--model` and `--effort`
- [fleet-orchestrator](../fleet-orchestrator/SKILL.md) - Asks for the model at dispatch

---

**Documentation updated on: 26/11/2026**
