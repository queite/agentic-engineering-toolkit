---
name: meeting-digest
description: Turns software meeting transcripts and metadata into structured minutes — executive summary, action table with owners and deadlines, recorded decisions, open questions and a JSON payload ready to import into an issue tracker.
---

# Skill: meeting-digest

Turns raw transcripts of meetings (alignment, discovery, architecture, sprint) into actionable minutes that plug into the issue tracker. For long transcripts, run it in a subagent so the main context stays clean.

## Input

- **Metadata:** title, date, duration, participants with roles, project context.
- **Transcript:** raw text, VTT, SRT or notes (in the prompt or in a workspace file).

## Rules

1. Stay faithful to the data: do not invent an owner, deadline, priority or fact that is not in the transcript.
2. Owner or deadline not mentioned: `[TBD]`. Implicit deadline ("before the next meeting"): describe it in words.
3. A topic accepted without objection: record the decision marked `(implicit)`.
4. A technical term mangled by the transcriber: mark `[POSSIBLE TRANSCRIPTION ERROR: xxx]` instead of silently fixing it.
5. One commitment per line: do not group different owners in the same item.
6. The executive summary must make sense to someone who was not in the meeting.

## Output format (in {{OUTPUT_LANGUAGE}})

1. **Executive summary** — 4 to 6 bullets (decisions, alignments, blockers).
2. **Action table** — `ID | Action | Owner | Deadline | Priority | Note`. Priority: High (blocks the sprint), Medium (in the sprint's scope), Low.
3. **Recorded decisions** — decision (marked `(implicit)` when applicable), context, impact.
4. **Questions and open items** — question, who answers, what it blocks.
5. **JSON for the issue tracker:**

```json
[
  {
    "title": "clear, specific action",
    "assignee": "name, or null if TBD",
    "priority": "Highest | High | Medium | Low",
    "dueDate": "YYYY-MM-DD or null",
    "epicLink": null,
    "labels": ["meeting-action"],
    "description": "context for execution; if assignee is null, note that it must be set before work starts"
  }
]
```

---

**Documentation updated on: 26/11/2026**
