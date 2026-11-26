# Security Report Template

Format of the report written by the [`security-auditor`](../SKILL.md).

```markdown
# Security Audit Report — <Project name>

> **Audit date:** YYYY-MM-DD
> **Mode:** `diff` (<branch> vs <base>) | `full`
> **Scope:** <diff files and the points they touch, or the directories analyzed>
> **Method note:** detected stack and how the categories were applied.

---

## Summary

### Findings by severity
| Severity | Count | Risk |
| :--- | :---: | :--- |
| **Critical** | X | Imminent risk of mass leakage or full takeover |
| **High** | X | Unauthorized access / IDOR / permission bypass |
| **Medium** | X | Contextual flaws or partial sanitization |
| **Low** | X | Configuration or header improvements |
| **Strengths** | X | Controls audited and verified as effective |

### Chart 1 — Findings by severity
\`\`\`mermaid
pie title Findings by severity
    "Critical" : X
    "High" : Y
    "Medium" : Z
    "Low" : W
\`\`\`

### Chart 2 — Findings by category
\`\`\`mermaid
xychart-beta
    title "Findings by audit category"
    x-axis ["Isolation", "Client AuthZ", "IDOR", "Secrets", "Injection/XSS", "Auth/Config"]
    y-axis "Findings" 0 --> <max>
    bar [a, b, c, d, e, f]
\`\`\`

> Set the Y axis slightly above the largest value. Categories declared not applicable to the stack get `0` and are listed under *Out of scope* — do not drop them from the axis, so the coverage of all 6 categories stays visible.

---

## Security posture

### Strengths (protected mechanisms)
- **Audited control:** <description> — *Evidence: `path/file.ext:line`*

### Weaknesses (central risks)
- **Structural vulnerability:** <main risk vector>

---

## Findings by category

### [Category n] <Category name>

| Severity | File:Line | Problem |
| :---: | :--- | :--- |
| Critical | `src/auth/handler.ts:42` | Handler does not validate the tenant ID |

#### Finding #1: <Title>
- **File:** `path/to/file.ts:L42-L48`
- **Severity:** `Critical` | `High` | `Medium` | `Low`
- **Reference:** `A01:2021 – Broken Access Control` | <link or name of the official doc violated>
- **Exploitability:** <why it is exploitable and under which conditions>
- **Evidence:**
\`\`\`ts
// Exact vulnerable code
\`\`\`
- **Suggested remediation:**
\`\`\`ts
// Fixed code
\`\`\`

---

## Prioritized recommendations
1. **Immediate:** <actions for Critical findings>
2. **Short term:** <actions for High findings>
3. **Medium term:** <Medium/Low actions and hardening>

---

## Out of scope (not audited)

> This audit covered the 6 categories above. The items below were **not** verified, and the absence of findings here does not mean the absence of risk.

| Area not audited | Reason | Recommendation |
| :--- | :--- | :--- |
| <e.g. transitive dependencies> | <e.g. `npm audit` not run in this environment> | <e.g. run it in CI> |
| <e.g. infrastructure / IaC> | <e.g. outside this skill's scope> | <e.g. run the devsecops-auditor> |
```

---

### Related Documentation

- [SKILL.md](../SKILL.md) - security-auditor protocol
- [categories.md](./categories.md) - The 6 categories

---

**Documentation updated on: 26/11/2026**
