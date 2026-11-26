---
name: start-issue
description: Critical first diagnosis of an engineering request (GitHub issue or ad hoc ask) — checks whether the problem is real, maps where the code changes and the blast radius, sizes it S/M/L for the tech-lead and challenges the proposed solution. Read-only; writes .local/tasks/<folder>/diagnosis.md. It is the investigation step of the tech-lead's Block 1.
argument-hint: <issue number or request text> [optional owner/repo]
---

# Skill: start-issue

Critical diagnosis of a request **before** any plan or code. It does not create a branch or worktree: Orca creates the worktree when the [`fleet-orchestrator`](../fleet-orchestrator/SKILL.md) dispatches (or [`task-init`](../task-init/SKILL.md) does it outside Orca).

## Rules

1. **Read-only:** no command that changes code, branches or the workspace (`git checkout`, `git pull`, editing sources). The only file written is `diagnosis.md`.
2. **Technical skepticism:** do not accept the request or its proposed solution passively. Check that the problem is real, the scope is right-sized and the solution attacks the root cause.
3. **Size with the [`tech-lead`](../tech-lead/SKILL.md) criterion:** S = localized change, no migration, no contract break, no product question; M = focused feature or structural fix, or a single migration; L = multi-layer or a critical flow (checkout, auth). When torn between two sizes, pick the larger.
4. **Clean context, no nesting:** this runs as the tech lead's subagent; do not open further subagents (nested subagents do not work in every agent runtime). Apply the skepticism of [`pre-spec-analyst`](../pre-spec-analyst/SKILL.md) directly. Return only the summary, never file dumps.
5. **Check the issue's numbers against reality:** deadlines, limits, constants and business numbers in the issue body are hypotheses; verify them against the code, tables and catalogs before accepting them.

## Protocol

### 1. Collect the request
- **Issue:** `gh issue view <number> --json number,title,body,state,labels,url,comments [--repo <owner/repo>]` (without `--json` the command fails on the deprecated `projectCards` GraphQL field).
- **Ad hoc request:** use the text received (from the user or the dispatch prompt).

### 2. Investigate
1. **Is the problem real?** A bug/gap or expected behavior? Is there enough information (reproduction, logs, context)? What is the apparent root cause?
2. **Where it changes:** affected files, modules and layers (database, API, frontend, jobs, integrations).
3. **Blast radius:** API contracts, migrations, external integrations, critical flows and what can regress.
4. **Proposed solution:** root fix or band-aid? Risks (performance, concurrency, coupling)? A simpler alternative (KISS/YAGNI)?
5. **Size S/M/L** with a 1-line justification.
6. **Business questions** the code cannot answer.
7. **Library and framework docs:** context7 (`resolve-library-id` → `query-docs`) before web search; it returns the docs for the version in use with far fewer tokens.
8. **Database queries from a worktree:** worktrees may not carry the CLI link state of the main checkout; run diagnostic `SELECT`s against the local database, or point the database CLI at the main checkout strictly read-only.

### 3. Write `.local/tasks/<folder>/diagnosis.md`
`<folder>` = `issue-<number>-<slug>` (with an issue) or `<slug>` (ad hoc). Never at the root of `.local/`, which is shared by all worktrees.

```markdown
# Diagnosis: <title>
Source: <#number + url | ad hoc request>

- Real problem?: [Yes | Partly | Inconclusive] — <justification>
- Where it changes: <layers and modules>
- Blast radius: <contracts, migrations, integrations, regression risks>
- Proposed solution: [Approved | With caveats | Alternative recommended | No proposal] — <critique>
- Size: [S | M | L] — <justification>
- Technical essence: <1-2 sentences on what really has to be done>

## Findings and recommendations
- <risks, gaps the request missed, alternatives>

## Business questions
- <or "None">
```

### 4. Output
- **Inside the tech lead (default):** return the diagnosis in up to 15 lines and **do not stop**. The tech lead moves on to sizing. Signal a stop only if the problem is inconclusive, the request must be split into several deliveries, or there is a blocking business question; the tech lead then sets `BLOCKED` in `STATE.md` with the exact question.
- **Called directly by the user:** show the diagnosis in {{OUTPUT_LANGUAGE}} and offer to dispatch it through the [`fleet-orchestrator`](../fleet-orchestrator/SKILL.md) (worktree + tech lead). Do not create a branch.

---

### Related Documentation

- [tech-lead](../tech-lead/SKILL.md) - Consumes this diagnosis in Block 1
- [fleet-orchestrator](../fleet-orchestrator/SKILL.md) - Dispatches the request before the diagnosis
- [task-init](../task-init/SKILL.md) - Branch/worktree creation outside Orca

---

**Documentation updated on: 26/11/2026**
