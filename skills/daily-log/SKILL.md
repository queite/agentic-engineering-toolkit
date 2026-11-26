---
name: daily-log
description: Daily routine across projects. Maintains the work log file (<work_logs_dir>/daily-log.md), runs the daily close (calls daily-report, summarizes "Yesterday / Today", clears finished items, records engineering metrics) and drafts executive messages for the team chat without sending them.
---

# Skill: daily-log

Organizes the user's multi-project routine and drafts executive updates for the team with minimum cognitive load. It can be called directly or by the [`fleet-orchestrator`](../fleet-orchestrator/SKILL.md); the close runs in the orchestrator session when the user asks (or when a status after the configured close time carries `[DAILY CLOSE]`).

Runs on the light tier ([`models.md`](../tech-lead/models.md)): it is synthesis and formatting. Write in {{OUTPUT_LANGUAGE}}.

## Rules

1. **Directed scope:** only the projects the user names or the ones active in the log. No sweeping of random folders or branches.
2. **Evidence comes from [`daily-report`](../daily-report/SKILL.md):** do not run `git log` here. Use `{{WORK_LOGS_DIR}}/<project>/daily/<date>.md`; if it does not exist (or there is a new project), run `daily-report` first.
3. **Product language:** the update goes to the whole team (management, marketing, product, engineering). Talk about the feature, the business capability and the value delivered, without plumbing: no function names, RPC names, SQL, low-level protocols, CI runner pins or cookie formats.
4. **Synthesis, not copy:** `[x]` reminders in the log are informal notes ("test in the browser"). Cross them with the daily report and the task's real status to write 1 professional line per item.
5. **Clean log:** `[x]` records progress during the day; at the close it becomes "Yesterday" in the update and leaves the log. The new day's log holds only active `- [ ]` items.

**Tone examples:**
- `#557 [Checkout]: merged the temporary-promotions infrastructure into subscription checkout (PR merged to main)`
- `#628 [Access profiles]: finished and released per-plan access profiles, enabling feature control in the admin panel`
- `#654 [Ads tracking]: structured server-side purchase tracking for ad campaigns; waiting for marketing data to test and open the PR`

## Daily close

1. **Reports:** identify the projects worked on (the user's request or the active items in `{{WORK_LOGS_DIR}}/daily-log.md`), make sure each has its `daily-report`, and read them.
2. **Cross-check:** take the `[x]` items and the log's active items, match them with the reports and record the real status when something waits on a third party (marketing, QA, an open PR).
3. **Team update:**

```markdown
*Yesterday*
- [<Project>] <Issue> [<Module>]: <impact in 1 line, no code jargon>
*Today*
- [<Project>] <Issue> [<Module>]: <priority action>
```

4. **Log:** remove finished items, keep only active `- [ ]` items as short bullets with clickable links, and update the log's `*Last updated: DD/MM/YYYY*` stamp.
5. **Telemetry and learnings:**
   - `python3 {{TOOLKIT_DIR}}/skills/process-improver/scripts/ai-usage-report.py --save` → 3-line summary.
   - `python3 {{TOOLKIT_DIR}}/skills/process-improver/scripts/learnings-sweep.py --save` → 1 line with today's process changes and any proposals still waiting for an answer.
   - `python3 {{TOOLKIT_DIR}}/skills/daily-log/scripts/engineering-metrics.py --save` → writes the day's row to `{{WORK_LOGS_DIR}}/metrics/YYYY-MM.csv`; show only the line it prints. It needs to run every day: the transcripts behind the session and cost columns are deleted by the agent tools after about 30 days.

## Engineering metrics report (on demand)

When the user asks for a summary of a period: run `engineering-metrics.py --summary --days <period>` and write one page in business language from that output and the period's daily reports. Open with delivery and the monthly trend, then parallelism, quality and cost. Cost is the API-equivalent value, not what a subscription charges; say so. Do not claim impact that is not in the reports.

## Team messages (on demand)

There is no direct write to the team chat. Identify the goal and the audience, deliver the draft in a Markdown block (bold, short bullets, zero jargon) and wait for the user's OK; the user sends it.

---

### Related Documentation

- [fleet-orchestrator](../fleet-orchestrator/SKILL.md) - Where the close runs
- [daily-report](../daily-report/SKILL.md) - Input for the close

---

**Documentation updated on: 26/11/2026**
