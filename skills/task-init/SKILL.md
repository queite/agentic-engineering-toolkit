---
name: task-init
description: Starts work on a GitHub issue by creating a semantic branch and an isolated worktree synced with the base branch, with local env files, .local and agent memory files linked to the main checkout.
argument-hint: <issue number or URL> [optional owner/repo] [optional base branch]
---

# Skill: task-init

You set up the workspace for an existing GitHub issue: pick the semantic branch name, confirm the base branch, and **create** the branch and an **isolated worktree** yourself, sharing the local environment with the main checkout.

## Core premises

1. **Strict decoupling:** this flow does not create issues or manage project boards (that is `task-specifier`). It only prepares the git environment for coding.
2. **Confirm the base first:** never create branches or run git commands that change state before the user confirms the base branch (`main`, `staging`...).
3. **Isolated worktrees:** the default is one worktree per task under `{{WORKTREES_DIR}}/<repo>/<slug>`, keeping the main checkout clean and allowing parallel work.
4. **Run it yourself:** execute the commands in the terminal; do not hand bash blocks to the user.

## Worktree rules

Every worktree links the local, unversioned configuration and agent memory files to the main checkout with **symlinks**:

1. **`.env*` files:** every local untracked env file (e.g. `.env.local`, service-specific `.env` files).
2. **`.local/` folder:** linked at the worktree root.
3. **Instant reflection:** any change to those files inside a worktree shows up in the main checkout (and every other linked worktree), because they point to the canonical source.
4. **Ignored agent files:** ignored root items that hold agent rules or memory (`AGENTS.md`, `.agents/`, `CLAUDE.md`, `.claude/`, `.gemini/`, `.opencode/`, `opencode.json`).

With **Orca**, these rules are applied natively through the repository's `symlinkPaths` configuration (e.g. `.local`, `.env*`, `AGENTS.md`, `CLAUDE.md`): creating the worktree with `orca worktree create` links them automatically.

## Protocol

### Phase 1: analyze the issue and propose a branch (read-only)

1. Get the issue:
   ```bash
   gh issue view <number> --json number,title,body,labels,url
   ```
2. Derive the semantic prefix and an English slug:
   - `feat`: new capability or improvement.
   - `fix`: bug fix.
   - `task` or `chore`: infra, dependencies, scripts.
   - `refactor`: refactoring fragile code or debt.
   - `sec`: security hardening or access policies.
   - `spike`: proof of concept or study.
   - Pattern: `<prefix>/issue-<number>-<slug>`
3. List the available base branches and ask the user, in {{OUTPUT_LANGUAGE}}, which one to branch from, showing the suggested branch name.

### Phase 2: git and worktree (after confirmation)

1. Check for pending changes: `git status --porcelain`.
2. Update the remote base: `git fetch origin <BASE_BRANCH>`.
3. Create the worktree with the new branch:
   ```bash
   git worktree add {{WORKTREES_DIR}}/<repo>/<slug> -b <prefix>/issue-<number>-<slug> origin/<BASE_BRANCH>
   ```
4. Environment sync:
   - Created with Orca: `symlinkPaths` handles `.local`, `.env*` and `AGENTS.md`.
   - Created with plain `git worktree add`: create the symlinks for `.local`, `.env*` and the agent files pointing at the main checkout.
   - If the user prefers no worktree: `git checkout -b <prefix>/issue-<number>-<slug> origin/<BASE_BRANCH>`.
5. **Initialize the isolated task state:**
   - Create `<repo>/.local/tasks/issue-<number>-<slug>/` and its `STATE.md` from [`STATE.template.md`](../tech-lead/STATE.template.md).
   - Never create a loose `.local/STATE.md`: `.local/` is shared by every worktree, so state lives only inside the task folder.
6. Show the summary: the worktree's absolute path, the `STATE.md` path, and confirmation that `.env`, `.local` and `AGENTS.md` are linked to the main checkout.

---

### Related Documentation

- [task-specifier](../task-specifier/SKILL.md) - Creates the issue
- [tech-lead](../tech-lead/SKILL.md) - Takes over the task inside the worktree

---

**Documentation updated on: 26/11/2026**
