# STATE — #<Number> <Short title>
Updated: <YYYY-MM-DD HH:MM>
Issue: #<Number> (<URL>)
Repository: <absolute path of the main checkout>
Worktree: <absolute path of the active worktree>
Branch: <type/issue-number-slug> (base: <main|staging>)
Size: <S (fast lane) | M | L>
Status: <DIAGNOSING | PLANNING | GATE_1_PLAN | EXECUTING_PHASE_1 | REVIEWING | GATE_2_DELIVERY | AWAITING_STAGING_TESTS | AWAITING_PROD_RELEASE | DONE | BLOCKED | PAUSED_QUOTA>
PRs: <none | #123 (staging) | #124 (main)>

## Summary
- **Goal:** <one product sentence + measurable target>
- **Progress:** <what is done and validated>
- **Next step / Ask for the user:** <"Running on autopilot" OR the exact gate question>

## Scope
- **In scope:** <modules, flows and target files>
- **Out of scope (do not touch):** <what must not change>

## Steps
- [ ] Diagnosis (clean subagent)
- [ ] Plan and adversarial audit *(M/L only — `plan.md` + `plan-audit.md`)*
- [ ] Gate 1: plan approval *(M/L only, or a product question)*
- [ ] Phase 1: <name>
- [ ] Code review in a clean session (`code-reviewer` + fixes)
- [ ] Final audit *(S: none | M: `security-auditor` | L: auditors + `cross-verifier`)*
- [ ] Gate 2: approval for push / PR / staging

## Decisions
- <YYYY-MM-DD> — <objective decision and short rationale>

## Pending Decisions and Blockers
<!-- Leave empty or "None" while running autonomously. Fill it only when stopping at Gate 1, Gate 2 or a real business blocker. -->

## User-Declared Rules
- `[Pending | Consolidated]` <YYYY-MM-DD> — <rule stated by the user, destined for AGENTS.md or a skill>

## Friction & Learnings
- `[Pending | Consolidated]` <YYYY-MM-DD> — <source/tool> — <repeated error, port/env conflict, command loop or audit finding> — <suggested patch>

## Task Files
- Folder: `.local/tasks/issue-<number>-<slug>/`
- State: `STATE.md`
- Diagnosis: `diagnosis.md`
- Plan (M/L): `plan.md`
- Plan audit (M/L): `plan-audit.md`
- JIT tracker (M/L): `tasks.md`
- Code review: `code-review.md`
- Security audit (M/L): `security-audit.md`
- Cross audit (L): `cross-audit.md`
