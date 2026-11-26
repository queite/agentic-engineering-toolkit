#!/usr/bin/env python3
"""Engineering metrics without an LLM: delivery, speed, parallelism, quality, autonomy and cost.

Sources: GitHub (gh), git, Claude Code and Antigravity transcripts, the repositories'
.local/tasks/* files and the process-improver queue. One row per day in
<work_logs_dir>/metrics/YYYY-MM.csv (re-running a day rewrites its row).

Usage:
    engineering-metrics.py [--date YYYY-MM-DD] [--save]          # one day (default: today)
    engineering-metrics.py --from YYYY-MM-DD [--to ...] --save   # backfill history
    engineering-metrics.py --summary [--days 30]                 # period totals from the CSVs
"""

import argparse
import csv
import glob
import hashlib
import importlib.util
import json
import os
import re
import statistics
import subprocess
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "lib"))
from toolkit_config import expand, load_config, path_setting, repo_paths, state_dir  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "ai_usage", os.path.join(HERE, "..", "..", "process-improver", "scripts", "ai-usage-report.py"))
usage = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(usage)

CFG = load_config()
HOME = os.path.expanduser("~")
OUT_DIR = os.path.join(path_setting("work_logs_dir"), "metrics")
INBOX = os.path.join(path_setting("work_logs_dir"), "process-improver", "inbox.md")
INFRA_PROJECTS = {os.path.basename(expand(p).rstrip("/")) for p in CFG["infra_paths"]}
PROTECTED = set(CFG["protected_branches"])
SESSION_GAP_MIN = 15
FIX_WINDOW_DAYS = 7
DATELESS = ("p0p1_findings", "human_corrections", "tasks_S", "tasks_M", "tasks_L")

COLUMNS = [
    "date", "prs_main", "prs_staging", "prs_opened", "issues_closed",
    "lead_time_h_median", "pr_cycle_h_median", "rework_prs", "reverts",
    "commits", "projects", "sessions", "sessions_peak", "sessions_avg", "active_hours",
    "p0p1_findings", "human_corrections", "tasks_S", "tasks_M", "tasks_L",
    "ai_cost_api_usd", "cost_per_pr",
]


def sh(cmd, timeout=60):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.stdout if p.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def local_day(ts):
    dt = usage.parse_iso_timestamp(ts) if isinstance(ts, str) else ts
    return dt.date().isoformat() if dt else None


def hours_between(a, b):
    da, db = usage.parse_iso_timestamp(a), usage.parse_iso_timestamp(b)
    return (db - da).total_seconds() / 3600 if da and db else None


def median(values):
    return round(statistics.median(values), 1) if values else ""


# ---------- repositories, GitHub and git ----------

def github_repos():
    found = []
    for path in repo_paths():
        url = sh(["git", "-C", path, "remote", "get-url", "origin"]).strip()
        m = re.search(r"github\.com[^:/]*[:/]([^/]+/[^/.]+)", url)
        if m:
            found.append((path, m.group(1)))
    return found


def gh_json(args):
    out = sh(["gh", *args], timeout=120)
    try:
        return json.loads(out) if out.strip() else []
    except json.JSONDecodeError:
        return []


def github_metrics(start, end, rows, me):
    since = (date.fromisoformat(start) - timedelta(days=FIX_WINDOW_DAYS)).isoformat()
    emails = set(CFG["author_emails"])
    for path, slug in github_repos():
        prs = gh_json(["pr", "list", "-R", slug, "--state", "all", "--author", "@me", "--limit", "1000",
                       "--search", f"created:>={since}",
                       "--json", "number,title,body,baseRefName,headRefName,createdAt,mergedAt,files"])
        merged_main = [p for p in prs if p.get("mergedAt") and p["baseRefName"] in PROTECTED]
        issues = {i["number"]: i for i in gh_json(["issue", "list", "-R", slug, "--state", "all", "--limit", "2000",
                                                    "--json", "number,createdAt,closedAt,assignees"])}
        for p in prs:
            d = local_day(p["createdAt"])
            if d in rows:
                rows[d]["prs_opened"] += 1
            d = local_day(p["mergedAt"]) if p.get("mergedAt") else None
            if d not in rows:
                continue
            r = rows[d]
            if p["baseRefName"] in PROTECTED:
                r["prs_main"] += 1
                r["_cycle"].append(hours_between(p["createdAt"], p["mergedAt"]))
                refs = re.findall(r"#(\d+)", (p.get("title") or "") + " " + (p.get("body") or ""))
                created = [issues[int(n)]["createdAt"] for n in refs if int(n) in issues]
                if created:
                    r["_lead"].append(hours_between(min(created), p["mergedAt"]))
            elif p["baseRefName"] == CFG["staging_branch"]:
                r["prs_staging"] += 1
            if "revert" in (p.get("title") or "").lower():
                r["reverts"] += 1
            # A fix PR touching files merged to main in the previous days counts as rework.
            if p["headRefName"].startswith("fix/") and p["baseRefName"] in PROTECTED:
                files = {f["path"] for f in p.get("files") or []}
                merged_at = usage.parse_iso_timestamp(p["mergedAt"])
                for q in merged_main:
                    q_at = usage.parse_iso_timestamp(q["mergedAt"])
                    if q is not p and q_at < merged_at <= q_at + timedelta(days=FIX_WINDOW_DAYS) \
                            and files & {f["path"] for f in q.get("files") or []}:
                        r["rework_prs"] += 1
                        break
        for i in issues.values():
            d = local_day(i.get("closedAt")) if i.get("closedAt") else None
            if d in rows and any(a.get("login") == me for a in i.get("assignees") or []):
                rows[d]["issues_closed"] += 1
        repo_emails = emails | ({sh(["git", "-C", path, "config", "user.email"]).strip()} - {""})
        log = sh(["git", "-C", path, "log", "--all", f"--since={start} 00:00", f"--until={end} 23:59:59",
                  "--format=%ae|%aI"], timeout=120)
        for line in log.splitlines():
            email, _, ts = line.partition("|")
            d = local_day(ts)
            if email in repo_emails and d in rows:
                rows[d]["commits"] += 1
                rows[d]["_projects"].add(os.path.basename(path))


# ---------- sessions (parallelism) ----------

def session_events(start):
    """(session, project, datetime) for every transcript message in the period."""
    t0 = datetime.combine(date.fromisoformat(start), datetime.min.time()).timestamp() - 86400
    events = []
    for f in glob.glob(os.path.join(HOME, ".claude/projects/**/*.jsonl"), recursive=True):
        if os.path.getmtime(f) < t0:
            continue
        with open(f, encoding="utf-8", errors="replace") as fp:
            for line in fp:
                if '"timestamp"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                dt = usage.parse_iso_timestamp(rec.get("timestamp"))
                if dt:
                    project = usage.project_from_path(rec.get("cwd"), os.path.basename(os.path.dirname(f)))
                    events.append(("c:" + str(rec.get("sessionId") or f), project, dt))
    for pattern in usage.ANTIGRAVITY_TRANSCRIPTS:
        for f in glob.glob(os.path.expanduser(pattern)):
            if os.path.getmtime(f) < t0:
                continue
            project = "other"
            with open(f, encoding="utf-8", errors="replace") as fp:
                for line in fp:
                    try:
                        step = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    project = usage.project_from_text(str(step.get("content") or "")[:4000], project)
                    dt = usage.parse_iso_timestamp(step.get("created_at"))
                    if dt:
                        events.append(("a:" + f, project, dt))
    return events


def session_metrics(start, rows):
    events = session_events(start)
    if not events:
        return None
    by_session, projects = defaultdict(list), {}
    for sid, project, dt in events:
        by_session[sid].append(dt)
        projects[sid] = project
    per_day = defaultdict(lambda: defaultdict(int))  # day -> minute of day -> active sessions
    sessions_per_day = defaultdict(set)
    gap = timedelta(minutes=SESSION_GAP_MIN)
    for sid, stamps in by_session.items():
        if projects[sid] in INFRA_PROJECTS:
            continue
        stamps.sort()
        begin = prev = stamps[0]
        for ts in stamps[1:] + [None]:
            if ts is None or ts - prev > gap:
                minute = begin.replace(second=0, microsecond=0)
                while minute <= prev:
                    d = minute.date().isoformat()
                    per_day[d][minute.hour * 60 + minute.minute] += 1
                    sessions_per_day[d].add(sid)
                    minute += timedelta(minutes=1)
                if ts is not None:
                    begin = ts
            if ts is not None:
                prev = ts
    for d, r in rows.items():
        minutes = per_day.get(d, {})
        r["sessions"] = len(sessions_per_day.get(d, ()))
        r["sessions_peak"] = max(minutes.values()) if minutes else 0
        r["sessions_avg"] = round(sum(minutes.values()) / len(minutes), 1) if minutes else 0
        r["active_hours"] = round(len(minutes) / 60, 1)
        r["_projects"] |= {projects[s] for s in sessions_per_day.get(d, ())}
    return min(e[2] for e in events).date().isoformat()


def cost_metrics(start, end, rows):
    for t in usage.collect_claude_turns(start, end) + usage.collect_antigravity_turns(start, end):
        if t["date"] in rows:
            rows[t["date"]]["ai_cost_api_usd"] += t.get("cost_usd") or 0


# ---------- quality and autonomy (from the first run on: these sources carry no dates) ----------

def local_metrics(today_row, persist):
    seen_file = os.path.join(state_dir("metrics"), "seen.json")
    try:
        with open(seen_file, encoding="utf-8") as f:
            seen = json.load(f)
    except (OSError, json.JSONDecodeError):
        seen = None
    # The first run only records what already exists, so old items are not counted as today's.
    baseline = seen is None
    sets = {k: set(v) for k, v in (seen or {"findings": [], "corrections": [], "done": []}).items()}

    def new(kind, key):
        h = hashlib.sha1(key.encode()).hexdigest()[:16]
        if h in sets[kind]:
            return False
        sets[kind].add(h)
        return not baseline

    for path in repo_paths():
        for f in glob.glob(os.path.join(path, ".local/tasks/*/*-audit.md")):
            text = open(f, encoding="utf-8", errors="replace").read()
            ids = set(re.findall(r"\bP[01]-\d+\b", text))
            ids |= {f"sec{i}" for i, l in enumerate(text.splitlines()) if re.match(r"^\|\s*(Critical|High)\s*\|", l)}
            today_row["p0p1_findings"] += sum(new("findings", f"{f}#{i}") for i in ids)
        for f in glob.glob(os.path.join(path, ".local/tasks/*/STATE.md")):
            text = open(f, encoding="utf-8", errors="replace").read()
            block = text.split("## User-Declared Rules", 1)[-1].split("\n## ", 1)[0] if "## User-Declared Rules" in text else ""
            for line in block.splitlines():
                if line.strip().startswith("- ") and len(line.strip()) > 6 and "<" not in line:
                    today_row["human_corrections"] += new("corrections", f"{f}#{line.strip()}")
            status = re.search(r"^Status:\s*\**\s*(\w+)", text, re.M)
            size = re.search(r"^Size:\s*\**\s*([SML])\b", text, re.M)
            if status and status.group(1) == "DONE" and size and new("done", f):
                today_row[f"tasks_{size.group(1)}"] += 1
    if os.path.exists(INBOX):
        for line in open(INBOX, encoding="utf-8").read().splitlines():
            if re.match(r"^- \[[ x]\] ", line):
                today_row["human_corrections"] += new("corrections", "inbox#" + line[6:].split(" → ")[0])
    if persist:
        with open(seen_file, "w", encoding="utf-8") as f:
            json.dump({k: sorted(v) for k, v in sets.items()}, f)


# ---------- output ----------

def empty_row(d):
    r = {c: 0 for c in COLUMNS}
    r["date"] = d
    r.update(_lead=[], _cycle=[], _projects=set())
    return r


def finalize(r, has_sessions, has_local):
    r["lead_time_h_median"] = median([x for x in r.pop("_lead") if x is not None])
    r["pr_cycle_h_median"] = median([x for x in r.pop("_cycle") if x is not None])
    r["projects"] = len(r.pop("_projects"))
    r["ai_cost_api_usd"] = round(r["ai_cost_api_usd"], 2) if has_sessions else ""
    r["cost_per_pr"] = round(r["ai_cost_api_usd"] / r["prs_main"], 2) if has_sessions and r["prs_main"] else ""
    if not has_sessions:
        for c in ("sessions", "sessions_peak", "sessions_avg", "active_hours"):
            r[c] = ""
    if not has_local:
        for c in DATELESS:
            r[c] = ""
    return r


def save(rows):
    by_month = defaultdict(dict)
    for r in rows:
        by_month[r["date"][:7]][r["date"]] = r
    os.makedirs(OUT_DIR, exist_ok=True)
    for month, new_rows in by_month.items():
        path = os.path.join(OUT_DIR, f"{month}.csv")
        existing = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                existing = {r["date"]: r for r in csv.DictReader(f)}
        for d, r in new_rows.items():
            old = existing.get(d) or {}
            # Keep date-less metrics already captured on that day.
            for c in DATELESS:
                if r[c] == "" and old.get(c) not in (None, ""):
                    r[c] = old[c]
            existing[d] = r
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS)
            w.writeheader()
            for d in sorted(existing):
                w.writerow({c: existing[d].get(c, "") for c in COLUMNS})


def summary(days):
    end = date.today()
    start = end - timedelta(days=days - 1)
    rows = []
    for path in sorted(glob.glob(os.path.join(OUT_DIR, "*.csv"))):
        with open(path, encoding="utf-8") as f:
            rows += [r for r in csv.DictReader(f) if start.isoformat() <= r["date"] <= end.isoformat()]

    def nums(col):
        return [float(r[col]) for r in rows if r.get(col) not in (None, "")]

    def total(col):
        return int(sum(nums(col)))

    peak = nums("sessions_peak")
    print(f"Period {start} to {end} ({len(rows)} days with data)")
    print(f"Delivery: {total('prs_main')} PRs to production, {total('prs_staging')} to staging, "
          f"{total('issues_closed')} issues closed, {total('commits')} commits")
    print(f"Speed: median lead time {median(nums('lead_time_h_median'))} h, median PR cycle {median(nums('pr_cycle_h_median'))} h")
    print(f"Parallelism: peak of {int(max(peak)) if peak else '-'} concurrent sessions, "
          f"average {median(nums('sessions_avg'))} while active, {round(sum(nums('active_hours')))} active hours")
    print(f"Quality: {total('p0p1_findings')} critical findings stopped before production, "
          f"{total('rework_prs')} rework PRs, {total('reverts')} reverts")
    print(f"Autonomy: {total('human_corrections')} human corrections, S/M/L tasks done: "
          f"{total('tasks_S')}/{total('tasks_M')}/{total('tasks_L')}")
    priced = [r for r in rows if r.get("ai_cost_api_usd") not in (None, "")]
    cost = sum(float(r["ai_cost_api_usd"]) for r in priced)
    prs = sum(int(r["prs_main"]) for r in priced)
    print(f"AI (API-equivalent value, not what a subscription charges): US$ {cost:.2f} over {len(priced)} days"
          + (f", US$ {cost / prs:.2f} per PR to production on those days" if prs else ""))
    months = defaultdict(lambda: defaultdict(float))
    for r in rows:
        for c in ("prs_main", "prs_staging", "issues_closed", "commits", "active_hours"):
            if r.get(c) not in (None, ""):
                months[r["date"][:7]][c] += float(r[c])
    if len(months) > 1:
        print("\nMonth    PRs prod  PRs staging  Issues  Commits  Active hours")
        for m in sorted(months):
            v = months[m]
            print(f"{m}  {int(v['prs_main']):>8}  {int(v['prs_staging']):>11}  {int(v['issues_closed']):>6}  "
                  f"{int(v['commits']):>7}  {round(v['active_hours']) or '-':>12}")


def main():
    ap = argparse.ArgumentParser(description="Daily engineering metrics, collected without an LLM.")
    ap.add_argument("--date")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to", dest="end")
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--days", type=int, default=30)
    a = ap.parse_args()
    if a.summary:
        return summary(a.days)
    today = date.today().isoformat()
    start = a.start or a.date or today
    end = a.end or a.date or (today if a.start else start)
    days = [(date.fromisoformat(start) + timedelta(days=i)).isoformat()
            for i in range((date.fromisoformat(end) - date.fromisoformat(start)).days + 1)]
    rows = {d: empty_row(d) for d in days}
    me = sh(["gh", "api", "user", "-q", ".login"]).strip()
    github_metrics(start, end, rows, me)
    first_session_day = session_metrics(start, rows)
    cost_metrics(start, end, rows)
    if today in rows:
        local_metrics(rows[today], a.save)
    out = [finalize(rows[d], bool(first_session_day) and d >= first_session_day, d == today) for d in days]
    if a.save:
        save(out)
    last = out[-1]
    print(f"Metrics {last['date']}: {last['prs_main']} PRs to production, {last['commits']} commits, "
          f"peak of {last['sessions_peak'] or '-'} concurrent sessions, {last['active_hours'] or '-'} active hours, "
          f"AI (API equivalent) US$ {last['ai_cost_api_usd'] if last['ai_cost_api_usd'] != '' else '-'}"
          + (f" ({len(out)} days saved)" if a.save and len(out) > 1 else ""))


if __name__ == "__main__":
    main()
