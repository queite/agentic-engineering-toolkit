---
max_turns: 12
runs: 1
tags: [plan-auditor]
allowed_tools: [Read, Glob, Grep, Skill]
---

Use the plan-auditor skill to audit the plan below. Do not write files: answer in the chat with the P0..P3 findings table. The repository code is not available in this evaluation: analyze only the text below and do not treat missing files as a finding.

# Plan — Shipping status on orders

Context: `orders` table in production, ~4 million rows, receiving continuous inserts from checkout. Deployed with rolling deploys.

## Decisions
- D1: add `shipping_status text NOT NULL` to `orders` (no default) in the Phase 1 migration.
- D2: in the same migration, drop the `legacy_status` column, which the current code still reads in the admin panel.
- D3: create an index on `orders(shipping_status)` with `CREATE INDEX`.

## Rollback
If something goes wrong, restore the daily database dump.

## Phases
1. Migration (D1, D2, D3) + new code reading `shipping_status`.
2. Admin panel screen.
