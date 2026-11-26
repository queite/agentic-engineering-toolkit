# Worktrees and Workers (Orca and native subagents)

Single source for the launch commands and canonical prompts used by the [`tech-lead`](./SKILL.md). `SKILL.md` and [`worker-briefing.md`](./worker-briefing.md) point here instead of repeating commands. Orca is the worktree and agent-terminal manager this toolkit was built on; any runtime that can open a worktree and launch an agent with a prompt fits the same contract.

## 1. Two kinds of clean delegation

1. **Same worktree (native subagents):** heavy investigation, the plan, each phase and the final review, without the bias of whoever wrote the code. When a step needs another model or agent runtime (for example `plan-auditor` on the frontier tier), launch an Orca worker in the same worktree (section 3).
2. **Several tasks in parallel:** one worktree per issue (`orca worktree create`). Each task keeps its state in `<repo>/.local/tasks/<folder>/` (`.local/` is a symlink shared between worktrees, hence one folder per task).

## 2. Conventions

- Branch: `<type>/issue-<number>-<slug>` (via `task-init`).
- State and artifacts: `<repo>/.local/tasks/issue-<number>-<slug>/` (plain `<slug>` for a request without an issue).
- Models, effort and frontier cap: [`models.md`](./models.md).

## 3. Launching a worker

```bash
ORCA agent launch --worktree path:<worktree> --agent <agent-runtime> \
  --model <model-id> --effort <low|medium|high> --surface terminal --json \
  --prompt "<CANONICAL PROMPT from section 4>"
ORCA terminal wait --terminal <handle> --for tui-idle --timeout-ms 1800000
# tui-idle can fire during an agent's login screen: confirm the output .md exists before closing
ORCA terminal close --terminal <handle>
```

`ORCA` is the Orca CLI resolved as described by Orca's own `orca-cli` skill (on Linux, a bare `orca` may be the GNOME screen reader). `--effort` requires `--model`.

## 4. Canonical prompts

Code review and audits always invoke the official skill and write to the standard file. A free-form persona prompt ("You are the senior auditor...") or an improvised file name breaks gate triage and the learnings sweep.

| Step | When | Prompt |
| :--- | :--- | :--- |
| Plan audit | M/L, before Gate 1 | `Apply the plan-auditor skill to .local/tasks/<folder>/plan.md and save the report to .local/tasks/<folder>/plan-audit.md. Do not edit any other file. Exit when done.` |
| Code review | S/M/L, after the last phase | `Apply the code-reviewer skill to the git diff against the base branch. Follow AGENTS.md and save the review to .local/tasks/<folder>/code-review.md. Do not edit files. Exit when done.` |
| Security | M/L, after the code review | `Apply the security-auditor skill in diff mode to the final git diff against the base branch. Cover the 6 categories for the detected stack and save the report to .local/tasks/<folder>/security-audit.md. Do not edit files. Exit when done.` |
| Layers | L, together with security | Same format with `backend-auditor` / `frontend-auditor`, saving to `backend-audit.md` / `frontend-audit.md`. |
| Cross-check | L, last | `Apply the cross-verifier skill to the reports in .local/tasks/<folder>/ (security-audit.md, backend-audit.md, frontend-audit.md) and save the consolidated report to .local/tasks/<folder>/cross-audit.md. Do not edit files. Exit when done.` |

## 5. New issue in a worktree

```bash
ORCA worktree create --repo <repo> --name "issue-<number>-<slug>" --agent <agent-runtime> \
  --prompt "Act as tech lead (tech-lead skill) for issue #<number>. Create .local/tasks/issue-<number>-<slug>/STATE.md and run Block 1."
```

## 6. `STATE.md` statuses

- `DIAGNOSING` / `PLANNING` / `EXECUTING_PHASE_N` / `REVIEWING`: autopilot.
- `GATE_1_PLAN`: audited plan waiting for the user (M/L only, or a business question).
- `GATE_2_DELIVERY`: tested and reviewed code waiting for the OK to push/open PR/merge to staging.
- `AWAITING_STAGING_TESTS` / `AWAITING_PROD_RELEASE`: validation or manual release pending.
- `BLOCKED` / `PAUSED_QUOTA`: stopped, reason in `Pending Decisions and Blockers`.
- `DONE`: PR merged.

Fleet radar: `python3 {{TOOLKIT_DIR}}/skills/fleet-orchestrator/scripts/fleet-radar.py`. When several worktrees stop at a gate or `BLOCKED`, the orchestrator presents one numbered list and relays each answer with `orca terminal send`.

---

### Related Documentation

- [SKILL.md](./SKILL.md) - Tech lead flow
- [worker-briefing.md](./worker-briefing.md) - Subagent prompt content
- [models.md](./models.md) - Models, effort and concurrency

---

**Documentation updated on: 26/11/2026**
