# Subagent and Worker Briefing

Every prompt the `tech-lead` hands to a clean subagent or Orca worker carries three blocks. Code review and audits use the canonical prompts in [`orca.md`](./orca.md#4-canonical-prompts) plus the COMMON block below.

## 1. Identification

- Task: `#<number> [Module] <Name>`
- Folder: `<repo>/.local/tasks/issue-<number>-<slug>/`
- State: `<folder>/STATE.md`

## 2. COMMON (house rules)

- Work only in the current worktree (`pwd`) and on the branch already created: other issues run in parallel in the same repository.
- Write only inside the task folder. `.local/` is a symlink shared between worktrees; a loose `.local/STATE.md` overwrites other tasks' state. If the agent's file tools refuse to follow a symlink outside the worktree (`.local/`, `AGENTS.md`), use the shell instead.
- Strict scope: change only the files of your task or phase.
- Production: no writes and no deploys; releases are manual and done by the user.
- Staging: merge/deploy only after the user's explicit OK at Gate 2.
- PR: ready for review (not draft), title `[Module] <Description> (#issue)`; `Refs #<n>` toward `staging`, `Closes #<n>` only toward `main`.
- Destructive local operations (database reset, dropping local data, deleting branches) only with explicit confirmation.
- Bring data before asking: investigate the code before raising a question.
- Library and framework docs: context7 first (`resolve-library-id` → `query-docs`); web search only for what it does not cover.
- Port conflicts, command quirks or environment errors: fix them when safe and record them under `## Friction & Learnings` in `STATE.md` as `[Pending]`.

## 3. Step-specific

- **Investigation (`start-issue`):** raw details go to the task folder; return up to 15 lines (root cause, affected files, suggested size S/M/L).
- **Plan (`plan-specifier`):** write `plan.md`. The audit (`plan-auditor`) runs in another worker, see `orca.md`.
- **Phase N (`jit-phase-runner`):** implement only phase N, run the quality gate until green, tick `[x]` in `tasks.md`, update `STATE.md` and return up to 10 lines (what changed, test results, open items).
- **Code review / audits:** canonical prompt from `orca.md`. The tech lead fixes the objective findings and retests; the rest goes triaged to Gate 2.

---

### Related Documentation

- [SKILL.md](./SKILL.md) - Tech lead flow
- [orca.md](./orca.md) - Launch commands and canonical prompts
- [models.md](./models.md) - Models and effort per step

---

**Documentation updated on: 26/11/2026**
