# The 7 Stress Vectors

Detailed questions for each vector of the [`plan-auditor`](../SKILL.md). Run the plan through all of them.

## 1. False premises and hallucinations about third-party APIs
- Does the plan claim the third-party API supports a given parameter or webhook?
- Do the official docs confirm it, or does the gateway silently drop the parameter?
- Were token, credential and webhook lifecycles considered (do keys expire after inactivity? do webhooks pause after N failures?)?

## 2. Concurrency, idempotency and races
- If the same webhook or a double click happens in the same millisecond, are two rows created?
- Does the conditional write really close the race (`UPDATE ... WHERE status = 'pending'`), or is there an unprotected read-then-write window?
- Is the idempotency key unique per event, or does it truncate data?

## 3. Security, isolation and privacy
- Does the plan store personal data (PII) of other companies' or products' customers in shared accounts?
- Who enforces authorization and access rules: the server (row-level policies/middleware) or the client?
- Do privileged service credentials leak to the client (an admin key in the frontend bundle)?

## 4. Failure modes and operational limbo
- What happens when an external call times out (504)?
- What happens if the transactional email stalls or lands in spam? Can the buyer still sign in, or are they left without access?
- Is there batch reconciliation (cron) as a safety net for lost events?

## 5. Inconsistency with the repository
- Does the plan cite functions, tables, columns or types it assumes already exist?
- Inspect the real files: do they exist? Do they have exactly the names, constraints and signatures the plan describes?

## 6. Slicing and infeasible dependencies
- Are the phases vertical slices that deliver value (INVEST)?
- Are there phases with circular dependencies, or steps that leave the system broken or inconsistent halfway through?

## 7. Production risk, backward compatibility and zero-downtime
- **Expand & contract in the database:**
  - Does the plan rename or drop columns/tables in a single step?
  - During a rolling deploy (old and new code running side by side for minutes), will the old version fail with `column not found` or a serialization error?
  - Do new `NOT NULL` columns have a safe default so inserts from the still-running old code do not fail?
- **Locks and DDL concurrency:**
  - Do migrations create indexes on large tables without `CONCURRENTLY` (Postgres)?
  - Is there an `ALTER TABLE` that takes an exclusive table lock (`AccessExclusiveLock`), queuing requests and cascading timeouts in production?
- **Stale clients and API contracts:**
  - Was a payload changed drastically, a route renamed or a response field removed from an API already in use?
  - Will users with open tabs (cached SPAs), outdated mobile apps or external webhooks get `400`/`500` until they reload?
- **Legacy data:**
  - Does the plan assume every existing row obeys the new business premise?
  - What about rows created in the past with null fields, old formats or historical inconsistencies?
- **Asymmetric or impossible rollback:**
  - If the deploy fails and must roll back immediately, is the migrated database still 100% compatible with the previous code, or does rollback require a catastrophic backup restore?
- **Blast radius and kill switches:**
  - Is the activation all-or-nothing (big bang), or is there a gradual rollout / emergency flag in case the queue, database or third party degrades?

---

### Related Documentation

- [SKILL.md](../SKILL.md) - plan-auditor protocol
- [report-template.md](./report-template.md) - Report format

---

**Documentation updated on: 26/11/2026**
