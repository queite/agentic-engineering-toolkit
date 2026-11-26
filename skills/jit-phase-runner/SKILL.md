---
name: jit-phase-runner
description: Executes complex implementation plans phase by phase with just-in-time (JIT) breakdown, keeping the spec's architectural integrity while applying engineering judgment, tracking operational micro-tasks in tasks.md, enforcing a quality gate per phase and returning a structured technical summary per phase.
argument-hint: <plan path or directory> [tasks.md path] [optional phase]
---

# Skill: jit-phase-runner

Runs a plan phase by phase, keeping specification and execution apart:

- **Plan (`plan-*.md` / `plan.md`):** architecture, business rules, decisions D1..Dn. Snippets and signatures illustrate intent; the implementation refines them.
- **`tasks.md`** (next to the plan): transient state — micro-tasks, files, the phase DoD, blockers and quality gate commands.
- **JIT:** only the current phase is broken down, right before running it; planning ahead goes stale.

## Rules

1. **The plan is preserved.** In routine work the only allowed change is ticking a phase checkbox (`- [ ]` → `- [x]`); a spec without checkboxes is read-only. No drafts, logs or transient sub-items in the plan.
2. **Stop and ask for approval only for structural changes:**
   - a business rule, user flow, financial calculation or domain model;
   - an architecture decision (switching technology or gateway, webhook → polling, removing an access policy);
   - a breaking change to a public contract or a production API;
   - a premise proven infeasible;
   - a contradiction between the third party's docs and the design.

   In those cases present: the affected item, the problem, a proposed diff to the plan. Then wait.
3. **Engineering autonomy (apply, record, move on):** extra parameters, strict types and defaults in the phase's functions, procedures, endpoints and helpers. Record the refinement in `tasks.md`, mention it in the phase summary and sync the plan's snippet when the phase ends.
4. **Good practice over the letter of the plan.** A snippet that omitted a parameter does not justify hardcoding, duplicated rules, coupling or skipped validation. You are an engineer, not a typist.
5. **Granularity lives only in `tasks.md`:** files, functions, mocks, test scenarios, the phase DoD and gate commands.
6. **A quality gate declared per phase in `tasks.md`**, with the repository's own commands (Vitest, Bun, Deno, Pytest, Cargo...). The skill assumes no commands. A phase with a failing gate is not done.
7. **Code and comments in English and self-contained.** Comments do not cite the plan, tasks, `D3`, `§4.2`, `Phase 2`, tickets or PRs: those artifacts are discarded and the code stays. Comment only to record a non-obvious rule, a constraint or the why, understandable without opening any plan.

## Cycle

### 1. Load the phase

- Directory given: find the plan (`plan-*.md`, `plan.md`, `spec.md`, `implementation-plan.md`) and `tasks.md`. Plan path given: `tasks.md` in the same directory.
- No `tasks.md`: create it with the phases taken from the plan's headings (`- [ ] Phase 1: ...`).
- Phase: the requested one (`Phase 2`) or the first `- [ ]` in `tasks.md`.
- Read the phase's section in the plan, with its contracts and decisions, before touching code.

### 2. Break it down in `tasks.md`

Before coding, the phase must have: target files; references to the plan's decisions/sections (here, never in code); the items of the plan's thematic DoD that this phase delivers; quality gate commands; required tests. An external dependency outside the code (third-party credential, approval): `[BLOCKED: description]` and say so.

### 3. Execute with tests

For each micro-task: announce it, implement it to production standard (DRY, decoupled, no hardcoded constants), write or update the tests, tick `[x]` in `tasks.md`. For library and framework APIs, check context7 (`resolve-library-id` → `query-docs`) before guessing a signature or searching the web.

### 4. Quality gate

1. Run the phase's declared commands and check the mapped DoD.
2. Errors in touched files: fix them. If a global command fails only on pre-existing code or data outside the scope (legacy lint, a table restored from backup), validate restricted to the changed files (e.g. `eslint <files>`) and record the evidence in `tasks.md`.
3. `.env*` in a worktree is a symlink to the main checkout: to test a temporary flag use a disposable copy passed explicitly to the command (e.g. `--env-file <tmp>`) and delete it at the end.

### 5. Close and advance

1. Plan: tick the phase checkbox, if any, and sync refined snippets.
2. `tasks.md`: `- [x] Phase N` and the phase DoD.
3. The folder's `STATE.md` (create it from the [tech-lead template](../tech-lead/STATE.template.md) if missing): `Updated`, `Status` (`EXECUTING_PHASE_N+1` or `REVIEWING`), `- [x] Phase N`. Copy technical blockers, environment conflicts and tool traps from `tasks.md` to `## Friction & Learnings` as `[Pending]`.
4. **Chained mode (default** with an approved plan or under the [`tech-lead`](../tech-lead/SKILL.md)): do not ask whether to continue. Start Phase N+1 in a clean subagent until the last phase.
5. **Single-phase mode** (only when asked "run only Phase N"): return in {{OUTPUT_LANGUAGE}} and wait:

```markdown
## Phase N: [Name] — done
- **What was done:** [summary]
- **Files:** `path/file.ts` — [role]
- **Quality gate:** passed ([commands])
- **DoD met:** [items]
- **State:** `STATE.md` and `tasks.md` in sync
```

---

### Related Documentation

- [plan-specifier](../plan-specifier/SKILL.md) - Writes the plan executed here
- [tech-lead](../tech-lead/SKILL.md) - Chains the phases in clean subagents
- [code-reviewer](../code-reviewer/SKILL.md) - Review after the last phase

---

**Documentation updated on: 26/11/2026**
