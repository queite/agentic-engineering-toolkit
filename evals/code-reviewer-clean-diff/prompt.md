---
max_turns: 12
runs: 1
tags: [code-reviewer]
allowed_tools: [Read, Glob, Grep, Skill]
---

Use the code-reviewer skill to review the diff below. Do not write files: answer in the chat with the review. The repository code is not available in this evaluation: analyze only the text below and do not treat missing files as a finding.

Diff:
```diff
--- a/components/contact/ContactForm.tsx
+++ b/components/contact/ContactForm.tsx
@@ -1,3 +1,5 @@
+const RESPONSE_TIME_HINT = 'We reply within 2 business days.';
+
 export function ContactForm() {
@@ -20,6 +22,7 @@ export function ContactForm() {
       <Textarea name="message" required />
+      <p className="text-sm text-muted-foreground">{RESPONSE_TIME_HINT}</p>
```
