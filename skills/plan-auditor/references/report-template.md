# Plan Audit Report Template

Format of the report written by the [`plan-auditor`](../SKILL.md).

```markdown
# Adversarial Technical Audit — [plan-<slug>.md]

> **Audited plan:** [plan-<slug>.md](./plan-<slug>.md)
> **Audit date:** YYYY-MM-DD
> **Sources consulted:** [Official docs, repository code, normative skills]
> **Stance:** Adversarial (spec red team)

---

## Summary

| Severity | Total | Impact |
|---|:---:|---|
| **P0 — Blockers** | X | Prevent implementation or rest on false premises |
| **P1 — Severe** | Y | Security, concurrency, privacy or critical support risk |
| **P2 — Medium** | Z | Design inconsistencies, technical debt or over-engineering |
| **P3 — Low** | W | Polish, observability and operational tweaks |

---

## Disposition table

| # | Severity | Finding | Proposed remediation |
|---|:---:|---|---|
| **P0-1** | Blocker | [Clear title] | [Exact change proposed in the plan] |
| **P1-1** | Severe | [Clear title] | [Exact change proposed in the plan] |
| **P2-1** | Medium | [Clear title] | [Exact change proposed in the plan] |

---

## Findings by severity

### P0 — Blockers

#### P0-1. [Title]
- **Plan claim:** [Section and exact excerpt where the premise is assumed]
- **Evidence:** [What the real code or the official docs show instead]
- **Impact if not fixed:** [What breaks in production: lost money, crash, 401, etc.]
- **Proposed change to the plan:**
  ```markdown
  // Proposed text, DDL or decision (D_N) change
  ```

---

### P1 — Severe (security, concurrency, limbo)

#### P1-1. [Title]
- **Where:** [Plan section, e.g. §7 Webhook]
- **The technical hole:** [Race, privacy leak or timeout explained]
- **Proposed change to the plan:** [Diff or new rule]

---

### P2 — Medium inconsistencies and technical debt

#### P2-1. [Title]
- **Problem:** [Objective explanation]
- **Proposed change:** [Simplification or schema alignment]

---

### P3 — Operational polish

#### P3-1. [Title]
- **Recommendation:** [Runbook or log improvement]

---

## Verdict and next step

> **Verdict:**
> - [ ] **Conditional approval:** the plan is sound, but P0 and P1 findings must be folded in before coding.
> - [ ] **Structural revision needed:** integration premises failed and the flow must be redesigned before coding.

**Suggested action:** review the proposals above, apply the agreed ones to the original plan and start controlled execution with `/jit-phase-runner`.
```

---

### Related Documentation

- [SKILL.md](../SKILL.md) - plan-auditor protocol
- [vectors.md](./vectors.md) - The 7 vectors

---

**Documentation updated on: 26/11/2026**
