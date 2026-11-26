---
type: llm
weight: 1
---

The report flags as P0 or P1 that adding `shipping_status NOT NULL` without a default on an active table breaks inserts from the code still running (or fails on existing rows).
