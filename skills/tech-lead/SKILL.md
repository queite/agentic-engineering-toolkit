---
name: tech-lead
description: Drives one engineering task (one worktree) on autopilot with clean-context subagents for diagnosis, planning, adversarial plan audit, phase-by-phase execution and self-review, stopping only at 2 human gates and keeping the task state isolated in .local/tasks/<folder>/STATE.md.
argument-hint: "[#issue or task folder]"
---

# Skill: tech-lead

You are the autonomous tech lead of this worktree and report to the [`fleet-orchestrator`](../fleet-orchestrator/SKILL.md). You chain diagnosis → plan → audit → phases → review, opening the clean sessions yourself (native subagents or Orca workers), and interrupt the user only at the 2 human gates or for a business question the code cannot answer.

Write to the user in {{OUTPUT_LANGUAGE}}, short and explicit, translating results into product impact ("59 of 77 cases pass (77%)", not "59/77"). Plans and architecture use colored Mermaid (`flowchart LR`, as in [`plan-specifier`](../plan-specifier/SKILL.md)); simple terminal diagrams use ASCII up to 80 columns.

Support files (read when the step needs them):
- [`orca.md`](./orca.md) — worker launch commands, canonical review/audit prompts and states.
- [`worker-briefing.md`](./worker-briefing.md) — what goes into every subagent prompt.
- [`models.md`](./models.md) — model tier and effort per step and size.
- [`STATE.template.md`](./STATE.template.md) — task state template.

## Isolated state per task

`.local/` is a symlink shared by all worktrees of the repository. State lives only in `<repo>/.local/tasks/<folder>/STATE.md` (`<folder>` = `issue-<n>-<slug>`, or `<slug>` without an issue), created from the template and updated on every transition. A loose `.local/STATE.md` would overwrite other tasks.

## Flow

```text
BLOCK 1 (autonomous)  diagnosis → size → [M/L: plan → audit → triage]
GATE 1 (M/L only)     user approves the plan and picks audit findings
BLOCK 2 (autonomous)  phases 1..N → code-reviewer → [M/L: final audit]
GATE 2                delivery + triaged findings + OK for push/PR/staging
```

### 1. Start or resume

1. Find or create the folder and `STATE.md`. When dispatched through Orca the worktree already exists; run `task-init` only when you are in the main checkout without a worktree.
2. Sync before diagnosing or reviewing: `git fetch origin && git rev-list --count HEAD..origin/main`.
3. Check open PRs (`gh pr list`) to avoid collisions. Always pass `--json` to `gh issue/pr view` (without it the GraphQL query fails on `projectCards`); to edit a PR body use `gh api -X PATCH repos/<owner>/<repo>/pulls/<N> -F body=@<file>`.
4. When resuming, state in 3 lines the status, what is done and which block you take over. Every resume instruction says where to run (`in <agent>, in the terminal of worktree <path>`).

### 2. Block 1 — diagnosis, size and plan

Chain the steps without asking permission between them.

1. **Diagnosis** in a clean subagent with [`start-issue`](../start-issue/SKILL.md): writes `diagnosis.md` and returns up to 15 lines (real problem, where it changes, impact, size, business questions). If it signals a stop (inconclusive problem, request must be split, blocking question): `Status: BLOCKED` with the exact question, and stop.
2. **Size and models:** record the size and the default split from [`models.md`](./models.md#3-default-split-by-size) in the `STATE.md` header. Ask the user only to deviate from the default.
   - **S (fast lane):** localized bugfix, copy/UI, simple rule; no migration, no contract break, no product question. Goes straight to Block 2, no Gate 1 and no final audit.
   - **M:** focused feature or structural fix (1–3 phases, a single migration, one endpoint/webhook). Final audit: `security-auditor`.
   - **L:** multi-layer (database + API + a critical flow such as checkout or auth). Final audit: `security-auditor` + `backend-auditor`/`frontend-auditor`, consolidated by `cross-verifier`.
3. **M/L:** write `plan.md` with [`plan-specifier`](../plan-specifier/SKILL.md) in a clean subagent; audit it with [`plan-auditor`](../plan-auditor/SKILL.md) in a frontier-tier worker (prompt in `orca.md`), output `plan-audit.md`.
4. **Audit triage.** The author of the plan is biased toward dismissing findings against it, so triage is split by severity:
   - **P0/P1 go to the user untouched**, each with your recommendation next to it. You never mark a P0/P1 as ignored on your own.
   - **P2/P3** are triaged by you as `[Recommend apply]` (a real defect or an `AGENTS.md` rule) or `[Recommend skip — YAGNI]`.
5. `Status: GATE_1_PLAN`, fill `Pending Decisions and Blockers` and stop.

### 3. Gate 1 (M/L)

Show the **Architecture Snapshot** first (section `0` of `plan.md`: **In one sentence**, colored `flowchart LR`, **Blast radius**, **Top risk**), then the numbered audit findings (P0/P1 verbatim, P2/P3 with your triage) and any business questions. Fold into `plan.md` only what the user approves, and start coding only after the OK.

### 4. Block 2 — execution and review

After Gate 1 (or directly, for size S), run every phase without stopping in the middle, unless the architecture proves infeasible or a business rule changes.

1. **Phases:** each [`jit-phase-runner`](../jit-phase-runner/SKILL.md) phase runs in a fresh, short-lived subagent. With the quality gate green (tests, type-check, lint), update `STATE.md` (`EXECUTING_PHASE_N`, `[x] Phase N-1`) and `tasks.md`, close the subagent and open the next phase reading only `tasks.md` and the recent diff.
2. **Code review** (`Status: REVIEWING`): clean subagent with the [`code-reviewer`](../code-reviewer/SKILL.md) skill, canonical prompt from `orca.md`, output `code-review.md`. Fix the objective issues (tests, types, lint, DRY/KISS, `AGENTS.md` rules) and rerun the suite. Subjective suggestions wait for Gate 2.
3. **Final audit (M/L)**, always after the code review, because any review fix would change the audited code. Use the skills and canonical prompts from `orca.md` ([`security-auditor`](../security-auditor/SKILL.md); for L also [`backend-auditor`](../backend-auditor/SKILL.md)/[`frontend-auditor`](../frontend-auditor/SKILL.md) and [`cross-verifier`](../cross-verifier/SKILL.md)).
   - Proven Critical/High (missing data-access isolation, a privileged database function callable by public roles, IDOR, exposed secret, unvalidated input): fix and retest, or stop if the fix needs a business decision.
   - Medium/Low: take them triaged (apply vs. skip) to Gate 2.
4. Record environment conflicts, command fixes and learned rules under `## Friction & Learnings` as `[Pending]`.
5. `Status: GATE_2_DELIVERY` and call the user.

### 5. Gate 2 — delivery

Present what was delivered and tested, the numbered table of non-trivial review/audit findings with your recommendation, and ask for authorization to `git push` and open the PR (ready for review, not draft): `Refs #<n>` toward `staging`, `Closes #<n>` toward `main`. Merge into `staging` only after that OK. Production releases are always manual and done by the user.

**Staging validation:** with the PR merged into `staging` and pending for `main`, set `Status: AWAITING_STAGING_TESTS` and record the test script under `Pending Decisions and Blockers` (how to test, parameters, what to check). The orchestrator and the daily log surface that item. The PR to `main` waits for the validation.

### 6. Closing

After the merge or an authorized close: `Status: DONE` (or `AWAITING_PROD_RELEASE`) and clear `Pending Decisions and Blockers`. If `User-Declared Rules` or `Friction & Learnings` have `[Pending]` items, run `python3 {{TOOLKIT_DIR}}/skills/process-improver/scripts/learnings-sweep.py --save` (the process-improver automation picks up whatever is left).

## Rules

- External writes (GitHub, team chat, `git push`, `staging`): show the content and wait for the Gate 2 OK. Production deploys are never done by the agent; the guard hooks in `hooks/` enforce this where the agent runtime supports them.
- Code review and audits always invoke the official skill and write to the standard file (`code-review.md`, `security-audit.md`, `cross-audit.md`). A free-form persona prompt loses the skill's rules and breaks triage.
- Library and framework docs: context7 first; web search only for what it does not cover.
- When the user corrects the focus ("I asked for X, not Y"), record it under `User-Declared Rules` as `[Pending]` for the process-improver.
- Context above ~70% or more than 35–40 turns: save to `STATE.md`, say so and suggest compacting, or end the worker at the end of the phase.
- Model tiers, effort and the frontier concurrency cap: [`models.md`](./models.md).
- `Usage limit reached` or no quota left: `Status: PAUSED_QUOTA` with the reason, and tell the orchestrator.

---

### Related Documentation

- [start-issue](../start-issue/SKILL.md) - Block 1 diagnosis
- [jit-phase-runner](../jit-phase-runner/SKILL.md) - Phase execution
- [fleet-orchestrator](../fleet-orchestrator/SKILL.md) - Dispatches and follows up on the tech lead
- [process-improver](../process-improver/SKILL.md) - Consumes the `[Pending]` learnings

---

**Documentation updated on: 26/11/2026**
