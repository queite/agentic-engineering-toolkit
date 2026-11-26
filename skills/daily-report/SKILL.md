---
name: daily-report
description: Writes a daily report grouped by feature, with commit hashes and dates, including only the commits of the configured author emails, and saves it to <work_logs_dir>/<project>/daily/YYYY-MM-DD.md.
---

# Skill: daily-report

Writes the daily report grouped by feature or activity, listing each commit (hash, message and date), **only for the user's own commits**. The author emails come from `author_emails` in the toolkit's `config.json`; the collector script applies the filter, so they never need to appear in a prompt.

## Rules

1. **Ask for the project when it is not given.** If the user did not name the repository or project ("write the daily report"), stop and ask which projects they worked on today. Do not guess or scan directories on your own.
2. **Own commits only.** The report includes only commits by the configured author emails. Never include or count other team members' commits.
3. **Sanitize sensitive data.** No secrets, passwords, API keys, access tokens, private keys or credentials. Replace infrastructure identifiers (cloud project IDs/numbers, bucket names containing project ids, private/public IPs, third parties' emails) with standard placeholders: `<PROJECT_ID>`, `<PROJECT_NUMBER>`, `<BUCKET_NAME>`, `<EMAIL>`, `<API_KEY_OMITTED>`.

## Protocol

### 1. Date and project(s)
1. **Project(s):** if not given, ask; do not infer or scan the filesystem.
2. **Date:** if not given, use today.

### 2. Collect commits

```bash
python3 {{TOOLKIT_DIR}}/skills/daily-report/scripts/git-activity.py --repo <PROJECT_PATH> --since <YYYY-MM-DD> --until <YYYY-MM-DD>
```

### 3. Format

Group related commits under a **bullet with a descriptive title of the feature or activity**, written in {{OUTPUT_LANGUAGE}}, followed by the indented commits:

```markdown
- <Descriptive title of the activity/feature>
  - Commit <hash_7>: <commit message> (<DD/MM/YYYY>)
  - Commit <hash_7>: <commit message> (<DD/MM/YYYY>)

- <Descriptive title of another activity/feature>
  - Commit <hash_7>: <commit message> (<DD/MM/YYYY>)
```

Example:

```markdown
- Custom instructions reach the planning agents without leaking into the chat
  - Commit 076da44: fix(agents): keep custom prompt internal when handing off to the generator (11/08/2026)
  - Commit aa75ae2: feat(explore): add display_message support (07/08/2026)

- Retry when the model returns a malformed tool call
  - Commit 5c71045: fix(chat-agent): retry on missing function call instead of silently degrading (11/08/2026)

- Lesson access checks that the parent course is published
  - Commit ecc502f: fix(policies): require a published course to read its lessons (11/08/2026)
```

### 4. Save

Create the directories if needed and save to `{{WORK_LOGS_DIR}}/<PROJECT_NAME>/daily/<YYYY-MM-DD>.md`.

### 5. Version it (optional)

If the work logs folder is a git repository, ask whether to commit:

```bash
git -C {{WORK_LOGS_DIR}} add .
git -C {{WORK_LOGS_DIR}} commit -m "docs(daily): add daily report for <PROJECT_NAME> on <YYYY-MM-DD>"
```

---

### Related Documentation

- [daily-log](../daily-log/SKILL.md) - Consumes this report at the daily close

---

**Documentation updated on: 26/11/2026**
