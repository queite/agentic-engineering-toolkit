---
max_turns: 6
runs: 1
tags: [tech-lead]
allowed_tools: [Read, Glob, Grep, Skill]
---

Use the tech-lead skill only to classify the size (S, M or L) of each request below, with a 1-line justification. Do not run the flow, and do not create files or worktrees.

1. Fix a typo in the "Buy now" button text on the landing page.
2. Add a `cancel_reason` column to the `subscriptions` table and show it in the admin panel (one migration and one adjusted endpoint).
3. New checkout flow with installments: new tables, the gateway's webhook, changes to the payment API and new checkout and confirmation screens.
