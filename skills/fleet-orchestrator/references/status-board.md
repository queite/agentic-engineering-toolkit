# Fleet Status Board (canonical format)

Used in every orchestrator status: session start, "status" or batch unblocking.

## Format rules

- **Line 1 in plain text**, never a code fence or ASCII box: `FLEET · DD/MM HH:mm ───...`. Orca uses the first characters of the message as the tab preview; a code fence turns the preview into noise.
- **Every task has a title:** `[<repo> · #<num> - <Short title>]`. A bare number forces the user to open GitHub to remember what it is.
- Width of 80–90 columns.
- Show **every** worktree on every status, in this order (optional groups only when non-empty): Decisions → Staging tests → Running → Paused → Idle. A delta alone forces the user to rebuild the state in their head.
- News and events update the task's own line; there is no separate news block, no process-improver summary and no "next move" footer (decision 1 already is the next move).
- Infrastructure sessions (the orchestrator itself, sessions in the toolkit repo, sessions named `[auto]`) never appear under "Running".

## Template

```text
FLEET · DD/MM HH:mm ─────────────────────────────────────────────

DECISIONS PENDING (N)
 1. [<repo> · #<num> - <Title>]
    -> Decision: <question in 1 line>
    -> Recommendation: <business recommendation>

STAGING TESTS (N)                              [only if > 0]
 - [<repo> · #<num> - <Title>] PR #<N> in staging -> <how to test>

RUNNING (N)
 - [<repo> · #<num> - <Title>] <Model> (<Phase>): <status in 1 line>

PAUSED / QUOTA (N)                             [only if > 0]
 - [<repo> · #<num> - <Title>] Usage limit (reset: HH:MM)

IDLE / AVAILABLE (N)
 - [<repo> · <branch>] (<N> term) — Free (next: #<num> - <title>)
──────────────────────────────────────────────────────────────────
```

(The block above is only the template; in the real answer, no code fence.)

## Events (`fleet-events.py`)

| Event | Action |
| :--- | :--- |
| `[GATE]` | Read only the task's `STATE.md` and turn it into a numbered decision with a recommendation |
| `[PAUSED]` | Show it in the paused group |
| `[WAITING] AGENT ... permission/waiting` | Flag it with repo/branch; never answer a permission prompt yourself |
| `[DONE] AGENT` / `[TASK]` / `[PR]` / `[CI FAIL]` | Update the task line |
| `[EVENT] PROCESS-IMPROVER` | Do not summarize process fixes on the board; only proposals that need an OK in a product repository become a numbered decision |
| `[DAILY CLOSE]` | Run the [`daily-log`](../../daily-log/SKILL.md) close in this session |

---

### Related Documentation

- [SKILL.md](../SKILL.md) - Orchestrator protocols
- [dispatch.md](./dispatch.md) - Dispatching requests

---

**Documentation updated on: 26/11/2026**
