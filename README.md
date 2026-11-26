# Agentic Engineering Toolkit

Skills, agents, guard hooks, evals and deterministic collectors for running software delivery with several autonomous coding agents in parallel, while a human stays in control of what reaches production.

Built to run engineering across several product repositories at once: each task gets its own git worktree and an autonomous "tech lead" agent that diagnoses, plans, gets the plan audited, implements phase by phase and reviews its own work, stopping only at two human gates. An orchestrator keeps one view over the whole fleet, and a process-improvement agent turns recurring friction into tested changes to the prompts themselves.

[Orca](#requirements) runs the fleet: it creates the worktrees, opens an agent terminal in each one with whichever coding agent and model fits the task (Claude Code, Codex, Antigravity, OpenCode) and schedules the automations. The skills are plain Markdown with no runtime-specific syntax, so every agent follows the same instructions; nothing here is tied to one vendor or model.

## How a task flows

```mermaid
flowchart LR
    R["Request or issue"] --> D["Diagnosis<br/>start-issue"]
    D --> S{"Size"}
    S -- "S" --> P["Phases<br/>jit-phase-runner"]
    S -- "M / L" --> PL["Plan<br/>plan-specifier"]
    PL --> AU["Adversarial audit<br/>plan-auditor"]
    AU --> G1(["Gate 1<br/>human approves plan"])
    G1 --> P
    P --> CR["Code review<br/>code-reviewer"]
    CR --> SA["Security audit<br/>security-auditor (+ layers)"]
    SA --> G2(["Gate 2<br/>human approves push/PR"])
    G2 --> PR["PR to staging/main"]

    style G1 fill:#fef3c7,stroke:#d97706,color:#0f172a
    style G2 fill:#fef3c7,stroke:#d97706,color:#0f172a
```

- Every step runs in a **fresh subagent** with a clean context, so the reviewer is never the author and context does not pile up.
- The task's state lives on disk in `.local/tasks/<task>/STATE.md`, so any session can resume it and several tasks run in parallel without colliding.
- Work is **sized S/M/L** and pays only for the process it needs: a typo fix skips the plan and the audits; a payment flow gets a frontier-model plan audit, a security audit and per-layer audits consolidated by a cross-verifier.
- **Production is never touched by an agent.** Merges to protected branches and deploys are human actions, enforced by hooks (see [Safety model](#safety-model)).

## Architecture

```mermaid
flowchart TD
    U["User"] <-->|"batched decisions"| O["fleet-orchestrator<br/>single command session"]
    O -->|"dispatch + follow-up"| T1["tech-lead<br/>worktree #1"]
    O -->|"dispatch + follow-up"| T2["tech-lead<br/>worktree #2"]
    O -->|"daily close"| DL["daily-log"]
    T1 --> W1["clean subagents / workers<br/>plan, phases, review, audits"]
    T2 --> W2["clean subagents / workers"]
    T1 & T2 -->|"[Pending] friction and rules"| PI["process-improver"]
    PI -->|"tested patches"| K["this toolkit<br/>(skills, briefings)"]
    PI -.->|"proposals, only with OK"| A["product repos<br/>AGENTS.md"]
    RD["fleet-radar.py<br/>zero-token collector"] --> O
```

- **fleet-orchestrator** is a chief of staff, not an executor: it never reads code. It dispatches each request to a worktree, verifies progress against real state (Orca, GitHub, `STATE.md`) instead of trusting agent self-reports, and turns every blocker across projects into one numbered decision list.
- **tech-lead** drives one worktree end to end on autopilot between the two gates.
- **process-improver** reads the friction agents record (repeated command failures, user corrections, role drift) and fixes the root cause in the process, not in product code. It commits freely in this toolkit, only proposes changes to product repositories, and must pass the evals before changing a critical skill.
- Repetitive collection is done by **scripts, not by the LLM**: the radar, the learnings sweep, the AI usage report and the metrics collector cost zero tokens, and they double as `--precheck` for scheduled automations, so a run with nothing new never opens an agent.

## What is inside

| Area | Skills / agents | Purpose |
| :--- | :--- | :--- |
| Orchestration | [`fleet-orchestrator`](skills/fleet-orchestrator/SKILL.md), [`tech-lead`](skills/tech-lead/SKILL.md), [`process-improver`](skills/process-improver/SKILL.md) | Fleet command, per-task autopilot, continuous improvement |
| Before code | [`start-issue`](skills/start-issue/SKILL.md), [`pre-spec-analyst`](skills/pre-spec-analyst/SKILL.md), [`plan-specifier`](skills/plan-specifier/SKILL.md), [`plan-auditor`](skills/plan-auditor/SKILL.md) | Skeptical diagnosis, vertical-slice plans with rollback and DoD, red-team audit graded P0..P3 |
| Execution | [`jit-phase-runner`](skills/jit-phase-runner/SKILL.md), [`task-init`](skills/task-init/SKILL.md), [`task-specifier`](skills/task-specifier/SKILL.md) | Phase-by-phase execution with a quality gate, worktree setup, durable issues |
| Review and audit | [`code-reviewer`](skills/code-reviewer/SKILL.md), [`security-auditor`](skills/security-auditor/SKILL.md), [`backend-auditor`](skills/backend-auditor/SKILL.md), [`frontend-auditor`](skills/frontend-auditor/SKILL.md), [`devops-auditor`](skills/devops-auditor/SKILL.md), [`cross-verifier`](skills/cross-verifier/SKILL.md), [`pragmatic-engineer`](skills/pragmatic-engineer/SKILL.md) | Diff review, 6-category OWASP audit, layer audits, evidence-based consolidation, KISS challenge |
| Domain knowledge | [`third-party-integrations`](skills/third-party-integrations/SKILL.md), [`prompt-engineer`](skills/prompt-engineer/SKILL.md), [`setup-agent-rules`](skills/setup-agent-rules/SKILL.md) | Hard-won integration lessons (webhooks, idempotency), prompt design, one `AGENTS.md` for every agent runtime |
| Routine and reporting | [`daily-log`](skills/daily-log/SKILL.md), [`daily-report`](skills/daily-report/SKILL.md), [`meeting-digest`](skills/meeting-digest/SKILL.md), [`pr-description-generator`](skills/pr-description-generator/SKILL.md) | Daily close, commit-based reports, business-language updates, meeting minutes, PR descriptions |
| Specialist agents | [`cicd-optimizer`](agents/cicd-optimizer.md), [`devsecops-auditor`](agents/devsecops-auditor.md), [`cloud-finops`](agents/cloud-finops.md), [`incident-sre`](agents/incident-sre.md) | Read-only, stack-agnostic specialists in isolated contexts |

**Skill vs. agent.** A skill is an on-demand procedure the current session loads and follows. An agent is a subagent with its own persona, permissions and isolated context. Each capability exists in exactly one of the two forms, so its description is not loaded twice into every session.

## Safety model

Rules written in a prompt are a request; these are enforced:

| Layer | What it does | Covers |
| :--- | :--- | :--- |
| [`hooks/command-guard.py`](hooks/command-guard.py) (Claude Code `PreToolUse`) | Blocks pushes to protected branches, force pushes, `--no-verify`, and the deploy commands you list in `blocked_command_patterns` | Claude Code; any runtime that can call `command-guard.py --check "<cmd>"` before a shell command |
| [`scripts/install-git-guards.sh`](scripts/install-git-guards.sh) | Installs a `pre-push` hook that rejects pushes to protected branches | Every agent runtime and humans, because git runs it |
| Human gates in the skills | Plan approval (Gate 1) and push/PR approval (Gate 2) | The workflow itself |
| Read-only agents | Specialist agents declare `edit: deny` and allowlisted read-only commands | Their own sessions |

## Quality of the agents' output

- **Evals** ([`evals/`](evals/)): fixed cases for the skills whose mistakes cost the most, run with `claude plugin eval`. They include **negative cases** — a healthy plan must not get a P0, a clean diff must not get an invented blocker, a review must not tick "quality gate passed" without evidence — because false positives are what make engineers stop trusting an agent.
- **Unit tests** ([`tests/`](tests/)) for the guard hooks and the state parsers that the orchestrator and the sweep depend on.
- **Static checks** ([`scripts/check_skills.py`](scripts/check_skills.py)): frontmatter, broken links, duplicate names, a size budget per skill (detail goes to `references/`, loaded only when a step needs it), no emojis, no hardcoded paths.
- **Evidence over self-report**: the code reviewer ticks a checklist item only with the command and result next to it; the cross-verifier re-opens every cited `file:line` and never escalates a finding because several models agreed on it.
- **No self-dismissal**: P0/P1 audit findings reach the human verbatim; the plan's author only triages P2/P3.

CI runs the static checks, the tests and gitleaks on every push.

## Observability

| Script | Output |
| :--- | :--- |
| [`fleet-radar.py`](skills/fleet-orchestrator/scripts/fleet-radar.py) | Fleet board: gates, staging tests, running, paused, idle; `--delta` for event-driven automations |
| [`learnings-sweep.py`](skills/process-improver/scripts/learnings-sweep.py) | Pending friction and rules across every task, plus a daily journal |
| [`ai-usage-report.py`](skills/process-improver/scripts/ai-usage-report.py) | Turns, tokens and API-equivalent value per model and project, and how much spend a cheaper tier could take |
| [`engineering-metrics.py`](skills/daily-log/scripts/engineering-metrics.py) | One CSV row per day: delivery, lead time, PR cycle, concurrent sessions, critical findings stopped before production, rework, cost per PR |

## Setup

### Requirements

- Python 3.10+, `git`, and the GitHub CLI (`gh`).
- Orca, the worktree and agent-terminal manager: worktrees, agent terminals for any coding agent, and scheduled automations. The fleet orchestrator and the parallel flow depend on it; single-task skills also work in a plain agent session. Its own `orca-cli` and `orchestration` skills ship with Orca and are not duplicated here.
- Any coding agent that loads Markdown skills (Claude Code, Codex, Antigravity, OpenCode). Claude Code is only needed for the `PreToolUse` command guard and the eval runner.

### Install

```bash
git clone <your-fork-url> ~/dev/agentic-engineering-toolkit
cd ~/dev/agentic-engineering-toolkit
cp config.example.json config.json   # set your emails, repos, models, paths and blocked deploy commands
python3 scripts/configure.py         # fills the {{...}} placeholders in skills and agents
python3 scripts/check_skills.py

# Make skills/ visible to your agents: link it into each agent's skills directory,
# or, in Claude Code, install the bundled manifest (also loads agents/ and the command guard)
claude plugin marketplace add ~/dev/agentic-engineering-toolkit
claude plugin install agentic-engineering-toolkit@agentic-engineering-toolkit-marketplace

# Git-level guard in each product repository (works for every agent)
scripts/install-git-guards.sh ~/dev/your-project main master
```

`config.json` is git-ignored. The placeholders filled by `configure.py` are the output language (`{{OUTPUT_LANGUAGE}}`: instructions stay in English, answers come in your language), one model per tier (frontier, main, light) and the local paths.

### Scheduled automations (Orca)

| Automation | Precheck | Effect |
| :--- | :--- | :--- |
| Process improver | `skills/process-improver/scripts/learnings-sweep.py --delta` | Opens an agent only when there is new friction to process |
| Fleet events (optional) | `skills/fleet-orchestrator/scripts/fleet-radar.py --delta` | Opens the orchestrator only when a gate, PR, CI failure or event happened |

A non-zero exit from the precheck skips the run without opening an agent, and its stdout is handed to the agent with the prompt.

### Running the evals

```bash
claude plugin eval . --tag plan-auditor --ablation none --no-publish --trust-plugin
```

Each case runs a full agent session, so the process-improver runs them only when a patch changes a critical skill's behavior.

## Repository layout

```text
.claude-plugin/   manifests so Claude Code discovers skills and agents
agents/           specialist subagents (read-only)
skills/<name>/    SKILL.md + references/ + scripts/
hooks/            command guard (Claude Code PreToolUse)
lib/              shared config loader for the scripts
scripts/          configure, static checks, git guard installer
evals/            regression cases with LLM graders
tests/            pytest suite
docs/             design decisions
```

## Limitations

- The orchestrator's parallel flow is built around Orca's CLI; the single-task skills work in any runtime.
- Eval graders are LLMs and can wobble; a failing case is rerun once before it blocks a change.
- Cost figures are API-equivalent estimates, not what a subscription charges. Prices come from the public [LiteLLM price table](https://github.com/BerriAI/litellm/blob/main/model_prices_and_context_window.json), fetched at most once a day and cached; `pricing_overrides` in `config.json` covers models it does not list, and models found in neither are reported as unpriced rather than given a guessed price.

### Related Documentation

- [docs/design-decisions.md](docs/design-decisions.md) - Practices adopted and why
- [skills/tech-lead/SKILL.md](skills/tech-lead/SKILL.md) - Per-task autopilot
- [skills/fleet-orchestrator/SKILL.md](skills/fleet-orchestrator/SKILL.md) - Fleet command
- [skills/process-improver/SKILL.md](skills/process-improver/SKILL.md) - Continuous improvement and its autonomy boundary
- [skills/tech-lead/models.md](skills/tech-lead/models.md) - Model tiers and effort per step

---

**Documentation updated on: 27/11/2026**
