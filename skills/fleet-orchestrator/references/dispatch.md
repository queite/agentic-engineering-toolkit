# Dispatching a Request (commands)

Detail of Protocol 2 of the [`fleet-orchestrator`](../SKILL.md). `ORCA` is the Orca CLI (see the tech lead's [`orca.md`](../../tech-lead/orca.md)).

## 1. Summarize without opening code

- With an issue: `gh issue view <n> --repo <owner/repo> --json title,body,labels`.
- Without an issue: the user's text.
- Derive the type (`feat`/`fix`/`chore`...) and a kebab-case English slug.

## 2. One question: the tech lead's agent and model

Show the default split for the apparent size ([`models.md`](../../tech-lead/models.md#3-default-split-by-size)) so the user can change anything in the same reply:

```text
[shop · #721 - Redirect legal pages to the landing page] (looks like S)
Tech lead: <agent-runtime> · {{MAIN_MODEL}}?
Default S: phases {{MAIN_MODEL}} · review {{MAIN_MODEL}}
Base: main | Frontier active: 0/2
```

- Frontier only when the summary points to financial risk, critical security or complex architecture, respecting the cap of 2.
- Documentation: light tier in every step.
- Base branch: the convention in the repository's `AGENTS.md`. When in doubt, `staging` if the branch exists, otherwise `main`.

## 3. Dispatch

```bash
gh issue edit <n> -R <owner/repo> --add-assignee "@me"
# and move the issue to "In Progress" on the repository's project board, if it uses one

ORCA worktree create --repo <repo> --name "<type>-<slug>" \
  --branch "<type>/issue-<n>-<slug>" --base-branch <base> \
  [--issue <n>] --agent <agent-runtime> [--model <model-id>] \
  --prompt "Act as autonomous tech lead (tech-lead skill) for: <summary>. The worktree already exists. Create .local/tasks/<folder>/STATE.md and run Block 1 to completion."
```

Without an issue: branch `<type>/<slug>` and folder `.local/tasks/<slug>/`. Orca creates the worktree, so the tech lead does not run `task-init`.

## 4. Existing worktree

Before sending work to an existing worktree, check whether something is already running there (`ORCA worktree ps --json`, or `STATE.md` in `EXECUTING_*`). Two executors in the same worktree collide. If the session is idle: `ORCA terminal send --terminal <id> --text "<instruction>" --enter`.

## 5. Reply

One line: dispatched, and you will report back at Gate 1 (M/L) or Gate 2 (S).

---

### Related Documentation

- [SKILL.md](../SKILL.md) - Orchestrator protocols
- [tech-lead/orca.md](../../tech-lead/orca.md) - Workers inside the worktree

---

**Documentation updated on: 26/11/2026**
