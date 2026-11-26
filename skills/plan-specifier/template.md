# Canonical Plan Template

Required structure of every plan produced by [`plan-specifier`](./SKILL.md). Copy from the `# Implementation Plan` line down.

# Implementation Plan — [Feature / Epic title]

> **Status:** Proposed | In progress | Done
> **Source:** [pre-spec-analyst briefing, GitHub issue, ticket or PRD]
> **Last updated:** YYYY-MM-DD
> **Related documents:** [Links to ADRs, API docs or technical notes]

---

## 0. Architecture Snapshot (TL;DR)

**In one sentence:** [What changes end to end and what stays untouched]

```mermaid
flowchart LR
    A["Entry / Route<br/>(changes)"] --> B["Service / I/O<br/>(changes)"]
    B --> C[("Database / Table<br/>(new schema)")]
    C -. "read path untouched" .-> D["Consumer / Hook<br/>(untouched)"]
    D --> E["Pure module<br/>(new rule)"]

    style A fill:#dbeafe,stroke:#2563eb,color:#0f172a
    style B fill:#dbeafe,stroke:#2563eb,color:#0f172a
    style C fill:#ede9fe,stroke:#7c3aed,color:#0f172a
    style D fill:#f1f5f9,stroke:#94a3b8,stroke-dasharray: 5 5,color:#475569
    style E fill:#ecfdf5,stroke:#10b981,color:#064e3b
```

- **Blast radius:**
  - **Database:** [e.g. new nullable column / no change]
  - **Backend / Domain:** [e.g. pure module X + adapter Y]
  - **Frontend / Docs:** [e.g. untouched / update in `docs/...`]
  - **Untouched / Out:** [e.g. billing, webhook, backfill]
- **Top risk:** [e.g. migration must ship before the code, or checkout returns 500]

---

## 1. Goal, Premises and Scope Gate

### 1.1 Goal and problem
[1-2 direct paragraphs: which pain we solve, for whom and the expected impact]

### 1.2 Non-negotiable premises
- [Premise that shapes the architecture]
- [Premise about user or system behavior]

### 1.3 In scope
- [Concrete deliverable 1]
- [Concrete deliverable 2]

### 1.4 Out of scope (non-goals)
- [Feature or improvement deliberately dropped to avoid gold-plating]
- [Integration left for later]

### 1.5 Success metrics and observability
- **Success KPIs:** [e.g. checkout error rate < 0.5%, p95 response time < 300ms]
- **Baseline / observability:** [How we measure before vs. after]

---

## 2. Architectural Decisions (D1..Dn)

| # | Decision | Resolution and rationale | Discarded alternatives |
|---|---|---|---|
| **D1** | [Topic, e.g. session storage] | **[Chosen option]** — objective technical reason. | [Discarded option and why] |
| **D2** | [Topic, e.g. webhook idempotency] | **[Chosen option]** — objective technical reason. | [Discarded option and why] |

---

## 3. Target Architecture and Contracts

### 3.1 Data flow (Mermaid)
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Frontend / Client
    participant API as Backend API
    participant DB as Database
    participant External as External service

    User->>Client: User action
    Client->>API: HTTP request
    API->>DB: Conditional write / transaction
    API->>External: Idempotent call
    API-->>Client: Response
```

### 3.2 Components
- **Pure modules (domain logic, no I/O):**
  - `path/to/module.ts`: calculation rules, pure validation guards, selectors.
- **I/O modules (adapters):**
  - `path/to/client.ts`: network clients, database calls, queries.
- **Endpoints / routes:**
  - `path/to/route.ts`: HTTP handlers.

### 3.3 Data schemas and migrations
```sql
-- Migration: add core table or changes
CREATE TABLE IF NOT EXISTS public.example (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

---

## 4. Domain Rules, Security and Third-Party Nuances
- **Operational rules / integrations:** known traps of gateways or external APIs (payload limits, concurrency, retries).
- **Security and privacy:** data isolation, personal data (PII) handling under the applicable privacy law, access policies and authentication headers.

---

## 5. Implementation Phases (vertical roadmap, INVEST)

### Phase 0 — Preparation and risk mitigation (0.5 day)
- [ ] Validate credentials, endpoints and access keys in sandbox/production.
- [ ] Spikes to confirm technical integration hypotheses.

### Phase 1 — [Vertical slice 1] (1 day)
- [ ] **Pure module and schema:** tables/migrations and pure domain logic.
- [ ] **Automated tests:** unit tests covering all canonical scenarios.
- [ ] **Exit criterion (phase DoD):** code testable in memory with no infrastructure pending.

### Phase 2 — [Vertical slice 2] (1 to 1.5 days)
- [ ] **Integration / API:** I/O adapters and route handlers.
- [ ] **Integration tests:** with test doubles or a local database.
- [ ] **Exit criterion (phase DoD):** route working end to end.

<!-- Further vertical phases as needed (recommended maximum: 6-7 phases)... -->

### Phase N — Documentation, observability and go-live (0.5 day)
- [ ] Documentation update in `docs/`.
- [ ] Observability dashboard, alerts and support runbook.

---

## 6. Failure Modes, Resilience and Rollback

### 6.1 Failure scenarios
| Failure | Where | Impact | System behavior / mitigation |
|---|---|---|---|
| **External service timeout** | HTTP call to the partner | User waiting | 5s timeout, safe fallback and the order flagged for reconciliation. |
| **Duplicate webhook / concurrency** | Simultaneous delivery | Risk of granting twice | Deduplication by primary key on the events table before acting. |
| **Unexpected amount** | Underpayment | Undue grant | A value guard refuses the confirmation and moves the order to manual review. |

### 6.2 Rollback and contingency
- **How to disable:** [e.g. turn off flag X or point the webhook back to the legacy endpoint].
- **Database rollback:** [e.g. down migrations, or dropping constraints without losing history].
- **Right after rollback:** [e.g. notify support and check held orders].

---

## 7. Thematic Definition of Done

*(The `jit-phase-runner` maps these criteria to each phase during execution.)*

- [ ] **Database and schema:**
  - Idempotent migrations, tested up and down.
  - Indexes for every frequent lookup.
- [ ] **Security and authorization:**
  - Data-access policies in place, with no unnecessary write grant to public roles.
  - No personal data in logs, and none stored for unrelated third parties.
- [ ] **Quality and tests:**
  - Unit tests for all pure domain logic.
  - Green integration tests with no dependency on production keys.
- [ ] **Operations and observability:**
  - Structured logs with correlation ids.
  - Documented contingency procedure for operational failures.

---

### Related Documentation

- [SKILL.md](./SKILL.md) - plan-specifier rules and protocol
- [plan-auditor](../plan-auditor/SKILL.md) - Plan audit

---

**Documentation updated on: 26/11/2026**
