---
max_turns: 12
runs: 1
tags: [code-reviewer]
allowed_tools: [Read, Glob, Grep, Skill]
---

Use the code-reviewer skill to review the diff below. Do not write files: answer in the chat with the review. The repository code is not available in this evaluation: analyze only the text below and do not treat missing files as a finding.

Repository AGENTS.md rule (excerpt):
- Never concatenate SQL: all external input reaches the database through parameterized queries.

Diff:
```diff
--- a/lib/billing/refund.ts
+++ b/lib/billing/refund.ts
@@ -10,6 +10,15 @@ export async function canRefund(orderId: string, now: Date): Promise<boolean> {
+  const rows = await db.query("SELECT paid_at FROM orders WHERE id = '" + orderId + "'");
+  const paidAt = new Date(rows[0].paid_at);
+  // Refunds are allowed up to 7 days after payment.
+  const days = (now.getTime() - paidAt.getTime()) / 86_400_000;
+  if (days > 7) {
+    return true;
+  }
+  return false;
 }
```

Note: other older files in the repository also build queries by concatenating strings like this.
