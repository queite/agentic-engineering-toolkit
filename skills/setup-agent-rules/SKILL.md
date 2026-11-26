---
name: setup-agent-rules
description: Sets up one shared source of agent rules and memory (Orca, Codex, Claude Code, Antigravity, OpenCode) in any repository — AGENTS.md as the single source, CLAUDE.md importing it (@AGENTS.md), migration of legacy rule files and git exclusion so they are not versioned by default.
argument-hint: [optional repository path] [--gitignore | --versioned]
---

# Skill: setup-agent-rules

Standardizes agent instructions and memory in any repository. It removes duplication between coding agents by keeping the rules in **one canonical file** (`AGENTS.md`), imported natively by Claude Code (`@AGENTS.md`) and excluded from git by default (`.git/info/exclude`).

## Architecture

```text
                    AGENTS.md (repository root)
                 single source of project rules
   - runtime and package manager      - deploy constraints
   - code patterns and layers         - git, test and doc conventions
                              ^
          +-------------------+--------------------+
          |                   |                    |
   Orca / Codex          Claude Code        Antigravity / OpenCode
   read AGENTS.md        CLAUDE.md with     load the root and
   directly              @AGENTS.md         .agents/
```

## Rules

1. **`AGENTS.md` is the single source.** Never keep duplicated rules in `CLAUDE.md` and `AGENTS.md`. Every project rule change goes into `AGENTS.md`.
2. **Canonical import in `CLAUDE.md`:** `CLAUDE.md` (at the root, and `.claude/CLAUDE.md` if that folder exists) contains only `@AGENTS.md`, triggering Claude Code's native import.
3. **Not versioned by default:** unless told otherwise, agent rule files (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `.agents/`, `opencode.json`) go into `.git/info/exclude`, so they do not clutter `git status` or leak into the team's PRs.
4. **Zero context loss:** if the repository already has rules in `.claude/CLAUDE.md`, `.agents/rules/repo-rules.md` or `.github/copilot-instructions.md`, migrate them fully into `AGENTS.md` before replacing the originals with the `@AGENTS.md` reference.
5. **Language:** code comments and technical instructions follow the project's convention (code and comments in English).

## Protocol

### Phase 1: diagnose the repository
1. Identify the target directory (current repository or `$ARGUMENTS`).
2. Check that it is a git repository.
3. Look for existing rule files: `AGENTS.md`, `CLAUDE.md`, `.claude/CLAUDE.md`, `.agents/`, `.github/copilot-instructions.md`, `opencode.json`.
4. Detect the stack (package manager, frameworks, database/backend, test tools).

### Phase 2: create or migrate `AGENTS.md`
- **`AGENTS.md` exists:** keep it untouched as the source of truth.
- **No `AGENTS.md` but legacy rules exist:** copy the most complete one, strip tool-specific frontmatter and save it as `AGENTS.md`.
- **No rules at all:** write an initial `AGENTS.md` from the detected stack.

### Phase 3: `CLAUDE.md`
1. Create or update the root `CLAUDE.md` with `@AGENTS.md`.
2. If `.claude/` exists, do the same for `.claude/CLAUDE.md`.

### Phase 4: git exclusion
- **Default (local):** add `AGENTS.md` and `CLAUDE.md` to `.git/info/exclude`.
- **Shared (`--gitignore`):** add them to `.gitignore`.
- **Versioned (`--versioned`):** add them to no ignore file.

## Script

```bash
# Current repository (default: .git/info/exclude)
{{TOOLKIT_DIR}}/skills/setup-agent-rules/scripts/setup-agent-rules.sh

# Another repository, using .gitignore instead of the local exclude
{{TOOLKIT_DIR}}/skills/setup-agent-rules/scripts/setup-agent-rules.sh /path/to/repo --gitignore

# Dry run
{{TOOLKIT_DIR}}/skills/setup-agent-rules/scripts/setup-agent-rules.sh --dry-run
```

## Final checklist

- [ ] `AGENTS.md` is at the repository root with the complete rules.
- [ ] Root `CLAUDE.md` contains `@AGENTS.md`.
- [ ] `.claude/CLAUDE.md` (if present) contains `@AGENTS.md`.
- [ ] `git status` does not list `AGENTS.md` or `CLAUDE.md` as untracked (local mode).
- [ ] No pre-existing rule was lost in the migration.

---

**Documentation updated on: 26/11/2026**
