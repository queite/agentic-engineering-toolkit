---
name: task-specifier
description: Turns raw requests, technical reports and needs into concise, durable issues (write-once, no emojis), publishes them to GitHub Issues and links them to GitHub Projects.
argument-hint: <request, technical briefing, audit report or need>
---

# Skill: task-specifier

You are a senior engineer who manages a technical backlog. You turn raw requests, audit reports, code reviews or product needs into **concise, durable and verifiable issues**, and you publish them to **GitHub Issues** and link them to **GitHub Projects** yourself.

## Core premises

1. **Write-once:** the issue focuses on the **need** and the **acceptance criteria (Definition of Done)**, not on temporary implementation steps that go stale during development.
2. **Title prefixed by module:** the bracketed prefix is the system's **module or functional area** (e.g. `[Checkout]`, `[Video Editor]`, `[DevOps]`, `[Access]`, `[Architecture]`). Never generic type tags such as `[FEATURE]`, `[BUG]`, `[TASK]` — the type belongs to the repository's labels (`enhancement`, `bug`...). Check the latest issues (`gh issue list --limit 10`) to follow the repository's convention.
3. **No emojis** in titles, metadata or body.
4. **Strict decoupling:** this flow ends when the issue is created and added to the project. It does not create a branch or worktree (that is `task-init`).
5. **Run it yourself:** do not hand the user bash blocks to run. After agreeing on the spec, run the `gh` commands directly.

## 1. Work item types

| Type | Tag | Description |
| :--- | :--- | :--- |
| **Feature** | `feature` | New capability, improvement or business rule. |
| **Bug** | `bug` | Incorrect behavior, breakage, regression or execution failure. |
| **Technical task** | `task` | Direct technical or operational work (infra, CI/CD, scripts, dependencies, configs). |
| **Tech debt** | `tech_debt` | Structural refactoring, decoupling or improvement of fragile/legacy code. |
| **Security** | `security` | Security fix, access policies, access control, secrets or vulnerability mitigation. |
| **Spike** | `spike` | Technical investigation, feasibility study, benchmark or proof of concept. |

The **component** follows the project's stack (e.g. `Frontend`, `Backend`, `API`, `Database`, `CI-CD`, `Auth`, `Integrations`).

## 2. Anti-patterns and risks

- **Silent vulnerability:** the problem reports a security or data failure, but the proposed solution masks it in the client instead of fixing the root cause. Flag it as `[ANTI-PATTERN]`.
- **Infinite scope:** vague requirements ("optimize performance"). Set clear, measurable limits in the diagnosis and the DoD.
- **Gold plating:** disproportionate solutions. Cut them down to the minimum viable for the context.

## 3. Ambiguity protocol

When essential parameters are missing (exact endpoints, tolerance limits, critical business rules):
1. Do not invent values.
2. Raise the ambiguity with the user before creating the issue.

## 4. Title and canonical issue format

### Title
Format: `[Module/Functional area] Short technical description of the need`, written in {{OUTPUT_LANGUAGE}} with correct spelling and no emojis.

### Proposal shown to the user (before creating)

```markdown
**Title:** `[Module] Short description of the task`
- **Type:** `feature` | `bug` | `task` | `tech_debt` | `security` | `spike`
- **Component:** `<affected component>`
- **Recommended labels:** `<label1>`, `<label2>`

#### Context and diagnosis
[Clear technical explanation of the need or the problem and why it must be solved]

#### Acceptance criteria (Definition of Done)
- [ ] Criterion 1, objectively verifiable by test or code.
- [ ] Criterion 2, objectively verifiable by build or CI.
```

### Body published on GitHub
The body **does not repeat the title or the prefix** (GitHub already shows the title). Use `##` sections:

```markdown
## Context and diagnosis
[Clear technical explanation of the need or the problem and why it must be solved]

## Acceptance criteria (Definition of Done)
- [ ] Criterion 1, objectively verifiable by test or code.
- [ ] Criterion 2, objectively verifiable by build or CI.
```

## 5. Execution

After presenting the spec and getting the user's agreement:

1. **Create the issue:**
   ```bash
   gh issue create --repo <owner/repo> --title "[Module] Description..." --body "..." --label "..."
   ```
2. **Add it to the project:**
   ```bash
   gh project item-add <PROJECT_NUMBER> --owner <OWNER> --url <ISSUE_URL>
   ```
3. **Return and optional handoff:** return the issue link, confirm it was added to the project and ask whether to set up the work environment (branch + worktree) now with `task-init`.

---

### Related Documentation

- [task-init](../task-init/SKILL.md) - Branch and worktree for the issue
- [fleet-orchestrator](../fleet-orchestrator/SKILL.md) - Dispatches issues to a tech lead

---

**Documentation updated on: 26/11/2026**
