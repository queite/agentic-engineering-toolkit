# Design Decisions

The practices behind this toolkit, compared with common practice for agent workflows, and what was done about each. The goals are agent autonomy, fewer tokens per delivery, and code and deliveries a reviewer can trust.

## A. Practices in place

| # | Practice | Where | Why |
|---|---|---|---|
| 1 | A clean-context subagent for every step and every phase | `tech-lead`, `jit-phase-runner` | Caps the cost of re-reading context and the bias that builds up when the author reviews its own work |
| 2 | Task state in its own file (`.local/tasks/<task>/STATE.md`) | `tech-lead` | Any session resumes without re-reading history; parallel tasks do not overwrite each other |
| 3 | One worktree per task | `task-init`, Orca | Isolates parallel tasks |
| 4 | Process scaled by size S/M/L | `tech-lead` | A small task does not pay for heavy audits — the single largest token saving |
| 5 | Only 2 human gates | `tech-lead` | Real autonomy without losing control |
| 6 | Plan written and audited before code | `plan-specifier` → `plan-auditor` | Catches false premises before paying for execution |
| 7 | P0/P1 findings go to the human untouched; only P2/P3 are pre-triaged | `tech-lead` | The plan's author is biased toward dismissing findings against its own plan |
| 8 | Security audit runs last, on the final diff | `tech-lead` | What was audited is what goes into the PR |
| 9 | Model tiers per step, a cap of 2 concurrent frontier sessions, prose docs on the light tier | `models.md` | The expensive model only where it changes the outcome; prompts themselves are edited on the frontier tier |
| 10 | Repetitive work in scripts, not in the LLM | `fleet-radar.py`, `learnings-sweep.py`, `git-activity.py`, `ai-usage-report.py`, `engineering-metrics.py` | Scripts cost zero tokens and double as automation prechecks |
| 11 | Subagents return capped answers ("up to 15 lines") | `start-issue`, worker briefing | Keeps the caller's context small |
| 12 | Review and audit only the diff by default | `code-reviewer`, `security-auditor` | Minimal scope; a full audit only when asked |
| 13 | Tests first and a quality gate per phase | `jit-phase-runner` | Objective quality bar |
| 14 | Friction becomes process changes, with an explicit autonomy boundary | `process-improver` | Continuous improvement that never edits product code on its own |
| 15 | AI usage and cost telemetry | `ai-usage-report.py` | Basis for model-tier decisions |
| 16 | Agents never deploy to production; external writes need an OK | skills + hooks | See B3 |

## B. Practices adopted and their status

| # | Practice | Action | Status |
|---|---|---|---|
| B1 | **No duplicated agents and skills** | Each capability exists either as a skill or as an agent. A wrapper agent that only points at a skill duplicates its description in every session's prompt; to isolate context, run the skill in a subagent | Done |
| B2 | **Load only what is needed** | `SKILL.md` holds flow and rules (a few KB); templates, checklists and long commands live in `references/` and are read only when a step needs them | Done; enforced by the size budget in `check_skills.py` |
| B3 | **Safety rules enforced by tooling, not only by text** | A `PreToolUse` command guard for Claude Code blocks pushes to protected branches, force pushes, `--no-verify` and configured deploy commands; a git `pre-push` hook rejects pushes to protected branches for every runtime, since git runs it rather than the agent | Done (`hooks/`, `scripts/install-git-guards.sh`) |
| B4 | **Model and tools declared per agent** | Specialist agents declare read-only permissions and allowlisted commands; model tiers come from configuration, never hardcoded | Done for permissions; model per agent is left to the user's configuration |
| B5 | **Evaluate skills before accepting a change** | Fixed cases per critical skill (`plan-auditor`, `code-reviewer`, `tech-lead`), including negative cases, run before the process-improver commits a behavior change | Done (`evals/`) |
| B6 | **Size budget per skill** | Every new rule removes or merges a redundant one; the budget is checked automatically | Done (`check_skills.py`) |
| B7 | **CI for the toolkit itself** | Frontmatter, broken links, duplicate names, size budget, emoji and hardcoded-path checks, unit tests and secret scanning | Done (`.github/workflows/ci.yml`) |
| B8 | **Fixed output format for auditors** | The `cross-verifier` writes a fixed table (ID, severity, file:line, verified evidence, fix, sources) and re-checks every location | Done for the consolidated report; the individual auditors still write prose sections |
| B9 | **Cost per delivery, not only total cost** | Daily metrics with cost per PR, rework and critical findings stopped before production | Done (`engineering-metrics.py`) |
| B10 | **Instructions in English, answers in the user's language** | Skills are written in English; `{{OUTPUT_LANGUAGE}}` sets the answer language | Done |
| B11 | **Calm instructions** | Rules state the reason instead of "NEVER"/"FORBIDDEN"; current models overreact to emphatic caps and become rigid | Done |
| B12 | **Effort per kind of task** | `high` for plans, plan audits and security; `medium` for phases and reviews; `low` for mechanical work, docs and reports | Done (`models.md`) |
| B13 | **context7 before web search for library docs** | Version-matched docs with far fewer tokens | Done |
| B14 | **Evidence-backed checklists** | Review checklists start unchecked and an item is ticked only with the command and result next to it | Done (`code-reviewer`, eval `code-reviewer-clean-diff`) |
| B15 | **Stack-agnostic skills** | Skills detect the stack and use its own mechanisms; project-specific lessons belong in each repository's `AGENTS.md` | Done |

## C. Known limitations

- The parallel fleet flow depends on Orca's CLI.
- The command guard covers runtimes that support pre-execution hooks; the git `pre-push` guard covers the rest, but only for pushes, not for deploy commands.
- Eval graders are LLMs: a failure is rerun once before it blocks a change.

---

### Related Documentation

- [README.md](../README.md) - Overview, setup and catalog
- [skills/tech-lead/models.md](../skills/tech-lead/models.md) - Model tiers, effort and split by size
- [skills/process-improver/SKILL.md](../skills/process-improver/SKILL.md) - How changes to the skills are made and tested

---

**Documentation updated on: 26/11/2026**
