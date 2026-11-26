#!/usr/bin/env python3
"""Learnings sweep: deterministic collector of friction, blockers and user-declared rules.

Scans .local/tasks/*/STATE.md and .local/tasks/*/tasks.md in every configured
repository plus the human-correction queue, and writes the daily journal to
<work_logs_dir>/process-improver/YYYY-MM-DD.md.

Usage:
    learnings-sweep.py [--save] [--json]
    learnings-sweep.py --delta

--delta is the precheck of the scheduled automation: it prints only items not seen
before and exits 0 when there is something new, 1 when there is nothing (or when the
PAUSE file exists).
"""

import datetime
import glob
import hashlib
import json
import os
import re
import sys
from typing import Any, Dict, List

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib"))
from toolkit_config import path_setting, repo_paths, state_dir  # noqa: E402

LOGS_DIR = os.path.join(path_setting("work_logs_dir"), "process-improver")
INBOX_FILE = os.path.join(LOGS_DIR, "inbox.md")
PAUSE_FILE = os.path.join(LOGS_DIR, "PAUSE")

PENDING_TAG = re.compile(r"^`?\[pending\]`?\s*", re.I)
CLOSED_TAGS = ("[consolidated]", "[no action]")
# Absence placeholders that agents write instead of leaving a section empty.
EMPTY_ITEM = re.compile(
    r"^(none|nothing|n/a|no (blockers|friction|frictions|rules|items|notes))"
    r"(\s+(pending|recorded|declared|so far|yet|to record))?\.?$"
)


def extract_issue(text: str) -> str:
    m = re.search(r"(?:issue-|#)(\d+)", text or "", re.I)
    return f"#{m.group(1)}" if m else "general"


def is_ignored_item(item: str) -> bool:
    low = (item or "").lower()
    if not low or any(tag in low for tag in CLOSED_TAGS):
        return True
    return bool(EMPTY_ITEM.match(PENDING_TAG.sub("", low).strip(" .()-*_`")))


def scan_state_file(repo: str, path: str) -> List[Dict[str, Any]]:
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            lines = [l.strip() for l in f]
    except OSError:
        return []
    task = extract_issue(os.path.basename(os.path.dirname(path)))
    categories = {"friction": "Friction / learning", "user-declared rules": "User-declared rule"}
    findings, section = [], ""
    for line in lines:
        if not line or line.startswith("<!--"):
            continue
        if line.startswith("# STATE") and task == "general":
            task = extract_issue(line)
        elif line.startswith("## "):
            section = line[3:].strip().lower()
        elif line.startswith(("-", "*")):
            item = line.lstrip("-* ").strip()
            category = next((v for k, v in categories.items() if section.startswith(k)), None)
            if category and not is_ignored_item(item) and ("[pending]" in item.lower() or not item.startswith(("[", "`["))):
                findings.append({"repo": repo, "task": task, "category": category, "source": path,
                                 "text": PENDING_TAG.sub("", item).strip()})
    return findings


def scan_tasks_file(repo: str, path: str) -> List[Dict[str, Any]]:
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            lines = [l.strip() for l in f]
    except OSError:
        return []
    task = extract_issue(os.path.basename(os.path.dirname(path)))
    findings, heading = [], ""
    for line in lines:
        if line.startswith("### "):
            heading = line[4:].strip().lower()
        elif line.startswith("## "):
            heading = ""
        elif line.startswith(("-", "*")) and "blockers" in heading:
            item = line.lstrip("-* ").strip()
            if not is_ignored_item(item):
                findings.append({"repo": repo, "task": task, "category": "Environment trap / resolved blocker",
                                 "source": path, "text": item})
    return findings


def collect_findings() -> List[Dict[str, Any]]:
    items, seen = [], set()
    for repo_path in repo_paths():
        repo = os.path.basename(repo_path)
        for pattern, scanner in (("STATE.md", scan_state_file), ("tasks.md", scan_tasks_file)):
            for p in sorted(glob.glob(os.path.join(repo_path, ".local", "tasks", "*", pattern))):
                real = os.path.realpath(p)
                if real not in seen:
                    seen.add(real)
                    items.extend(scanner(repo, p))
    return items


def collect_inbox() -> List[Dict[str, Any]]:
    if not os.path.isfile(INBOX_FILE):
        return []
    items = []
    with open(INBOX_FILE, encoding="utf-8", errors="ignore") as f:
        for line in f:
            m = re.match(r"^\s*-\s*\[\s\]\s*(.+)$", line)
            if m:
                items.append({"repo": "orchestrator", "task": "inbox", "category": "Human correction (inbox)",
                              "text": m.group(1).strip(), "source": INBOX_FILE})
    return items


def item_key(item: Dict[str, Any]) -> str:
    return hashlib.sha1(f"{item.get('source')}|{item.get('text')}".encode("utf-8")).hexdigest()


def run_delta() -> int:
    if os.path.exists(PAUSE_FILE):
        return 1
    seen_file = os.path.join(state_dir("process-improver"), "seen.json")
    try:
        with open(seen_file, encoding="utf-8") as f:
            seen = set(json.load(f))
    except (OSError, json.JSONDecodeError):
        seen = set()
    current = collect_inbox() + collect_findings()
    new_items = [i for i in current if item_key(i) not in seen]
    if not new_items:
        return 1
    # Keep only keys still present in the sources so the file does not grow forever.
    with open(seen_file, "w", encoding="utf-8") as f:
        json.dump(sorted(item_key(i) for i in current), f)
    print(f"[sweep-delta {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}] {len(new_items)} new item(s)")
    for idx, item in enumerate(new_items, 1):
        print(f" {idx}. [{item['repo']} · {item['task']}] ({item['category']}) {item['text']}")
        print(f"    source: {item['source']}")
    return 0


def save_journal(findings: List[Dict[str, Any]]) -> str:
    os.makedirs(LOGS_DIR, exist_ok=True)
    today = datetime.date.today().isoformat()
    out = os.path.join(LOGS_DIR, f"{today}.md")
    lines = [f"# Process-improver journal — {today}",
             f"*Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}*", "",
             f"Pending items collected from the repositories: **{len(findings)}**", ""]
    if not findings:
        lines.append("No pending friction or rule to consolidate today.")
    else:
        lines += ["## Items ready for a patch or consolidation", "",
                  "| Repo | Task | Category | Summary |", "| :--- | :--- | :--- | :--- |"]
        for item in findings:
            text = item["text"].replace("|", "/").replace("\n", " ")
            lines.append(f"| `{item['repo']}` | `{item['task']}` | {item['category']} | {text[:137] + '...' if len(text) > 140 else text} |")
        lines += ["", "## Detail by source", ""]
        for idx, item in enumerate(findings, 1):
            lines += [f"### {idx}. [{item['repo']} · {item['task']}] {item['category']}",
                      f"- **Source:** `{item['source']}`", f"- **Detail:** {item['text']}", ""]
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return out


def main() -> None:
    if "--delta" in sys.argv:
        sys.exit(run_delta())
    findings = collect_findings()
    saved = save_journal(findings) if "--save" in sys.argv else ""
    if "--json" in sys.argv:
        print(json.dumps({"count": len(findings), "saved_to": saved, "findings": findings}, indent=2, ensure_ascii=False))
        return
    print("=" * 76)
    print(f"LEARNINGS SWEEP — {len(findings)} pending item(s)")
    print("=" * 76)
    if not findings:
        print("No [Pending] item found in STATE.md / tasks.md.")
    for idx, item in enumerate(findings, 1):
        text = item["text"]
        print(f" {idx}. [{item['repo']} · {item['task']}] ({item['category']})")
        print(f"    -> {text[:97] + '...' if len(text) > 100 else text}")
    if saved:
        print(f"\nJournal saved to: {saved}")
    print("=" * 76)


if __name__ == "__main__":
    main()
