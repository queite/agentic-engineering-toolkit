---
name: third-party-integrations
description: Method and engineering rules for integrating with external APIs, gateways and services (authentication, error handling, idempotency, database and tests). Load when building, reviewing or auditing an integration with an external service.
---

# Skill: third-party-integrations

Universal guidelines for integrating with external services, gateways and third-party APIs. Most of them are lessons that only show up after an integration fails in production.

## 1. Method principles (the expensive lessons)

### 1.1 Mark provenance in the sentence itself
A repeated hypothesis becomes "fact" without anyone testing it. When documenting integrations or API behavior, tag every claim:
- **Tested:** *tested on [date] with a verified payload in environment X.*
- **Read in the docs:** *read in the official docs on [date], not executed yet.* (Docs are often wrong.)
- **Estimate / business rule:** *technical estimate or product premise.*
- **Open question:** *unverified, needs a spike.*

> Claims without provenance become accepted truth within weeks and can spread constraints that do not exist or hide security holes.

### 1.2 Spike notes age and start lying
Blockers written down in earlier spikes ("feature X does not exist in the sandbox") often get solved or worked around without the notes being updated.
- **Rule:** before accepting a spike's open item as an architectural blocker, **run the check again**.

### 1.3 Verify a configuration field by its echo, not by the 200
Many APIs silently accept unknown or invalid properties: they answer `HTTP 200` and drop the parameter.
- **Rule:** check that the field you sent is **reflected in the response object**. Trusting the 200 alone hides disabled features.

### 1.4 Best-effort that swallows failures hides permanent defects
A secondary call wrapped in `try/catch` that only logs a vague warning can keep a 100% reproducible error invisible for weeks.
- **Rule:** for optional or secondary calls, test the contract by hand at least once and **always log the error response body**, not just the generic message.

### 1.5 Captured fixtures go into the versioned repository
Tests based on payloads that live only on a local machine or in ignored folders break silently in CI and for other developers.
- **Rule:** version fixtures next to the test code.
- **Personal data:** sanitize real names, emails, documents and phone numbers **before** writing the file to the repository.

## 2. Engineering rules

### Defense in depth in the database
In PostgreSQL-based stacks, new tables may inherit broad default privileges, and row-level security filters only DML (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) — it **does not protect against `TRUNCATE`**.
- **Rule for every integration migration:** revoke default grants from public/client roles, grant only what each role needs, then enable row-level security. For example:
  ```sql
  REVOKE ALL ON TABLE public.<table> FROM <public_roles>;
  GRANT SELECT ON TABLE public.<table> TO <authenticated_role>; -- only if read directly
  GRANT SELECT, INSERT, UPDATE ON TABLE public.<table> TO <service_role>;
  ALTER TABLE public.<table> ENABLE ROW LEVEL SECURITY;
  ```

### Validation schemas for third-party payloads are loose
External APIs evolve without notice: new fields appear and docs often show incomplete examples.
- **Rule:** validate the fields you depend on and let unknown fields through (e.g. Zod `.passthrough()` / `z.looseObject()`, Pydantic `extra="allow"`) for webhooks and responses. Strict schemas cause outages the moment a provider adds a field.

### Unique test IDs per run
Integration and ledger tables have uniqueness constraints on external identifiers.
- **Rule:** test suites never use fixed literals (`'ext_id_123'`). Use timestamps or random UUIDs so the suite can run repeatedly without collisions.

### Choosing endpoints: the path fails loudly, the query fails quietly
- Query-string filters (`GET /resources?filter=X`) with typos or invalid values are often ignored by the provider, returning the account's full data set.
- Endpoints with the ID in the path (`GET /resources/{id}`) return **404** when the resource does not exist.
- Listing sub-resources in the path (`GET /resources/{id}/items`) may answer **200 with an empty list** for a non-existent id — they do not fail loudly.
- **Rule:** when the API offers both forms, prefer the path parameter — and confirm the result **in the returned object** (the id, the label, the document you looked for), never by the mere presence of a result.

### Search filters with unexpected semantics
Providers differ on the meaning of the same kind of filter: one is exact, another is a substring match and paginates. An admin user-listing endpoint with a substring `filter` can leave the exact email you want out of the first page, or return another email that contains it.
- **Rule:** test every filter with a non-existent value (must return 0) and with a target that does not fit on the first page; confirm the exact match in the object.

## 3. Webhooks and order state

Detail and examples in [`references/webhooks.md`](./references/webhooks.md). Read it when touching a webhook, an order transition, a ledger or an expiry sweep.

- An order transition returns three results: `transitioned`, `already_paid` and `not_transitionable` (the last one raises an alert and goes to manual review, never swallowed).
- Idempotency has two layers (primary key on the event id; `UPDATE ... WHERE status = <expected>`), and the second one is tested with real concurrency against the database.
- The ledger records the order state (`order_paid`), not the raw event name.
- Open orders are closed by the application's own sweep based on each order's deadline (`expires_at`), not by a provider event or a global age.
- Webhooks sit outside session middleware; protected previews use the provider's bypass mechanism.
- Real payloads are captured with a local tunnel, a disposable route, a PII check in memory and a teardown at the end.

## 4. Quick integration audit checklist
- [ ] The third party's token or key is protected and never reaches the client?
- [ ] The webhook route has strong authentication (token or HMAC) with a constant-time comparison?
- [ ] The webhook handler is strictly idempotent (unique idempotency key stored in the database)?
- [ ] External input schemas are loose?
- [ ] Failed calls retry with exponential backoff or land in a dead-letter queue?
- [ ] Test fixtures are free of personal data?
- [ ] Every order transition distinguishes `transitioned`, `already_paid` and `not_transitionable`?
- [ ] An own sweep closes orders by deadline, without depending on a provider event?

---

### Related Documentation

- [references/webhooks.md](./references/webhooks.md) - Webhooks and order state in detail
- [plan-auditor](../plan-auditor/SKILL.md) - Uses this skill in vector 1

---

**Documentation updated on: 26/11/2026**
