#!/usr/bin/env python3
"""Fleet radar: deterministic collector of worktrees, terminals, PRs and task states.

Reads every <repo>/.local/tasks/*/STATE.md of the configured repositories, the Orca
worktree/terminal list and recent GitHub PRs, and prints the fleet status board.

Usage:
    fleet-radar.py [--json] [--all]
    fleet-radar.py --delta [--notify]

--delta prints only what changed since the previous run and exits 0 when there are
events, 1 when there are none. That exit code is the contract with an Orca automation
--precheck (non-zero skips the run without opening an agent); stdout reaches the agent.
"""

import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib"))
from toolkit_config import expand, load_config, repo_paths, state_dir  # noqa: E402

CFG = load_config()
IGNORED_REPOS = {r.lower() for r in CFG["ignored_repos"]}
INFRA_PATHS = [expand(p) for p in CFG["infra_paths"]]

# /usr/bin/orca is the GNOME screen reader on Linux: running it starts speech.
GNOME_SCREEN_READER = os.path.realpath("/usr/bin/orca")

DONE_MARKERS = ("DONE", "CLOSED", "MERGED_MAIN")
GATE_MARKERS = ("GATE_1", "GATE_2", "BLOCKED", "AWAITING_DECISION", "AWAITING_APPROVAL")
EXECUTING_MARKERS = ("EXECUTING", "PHASE_", "DIAGNOSING", "PLANNING", "REVIEWING")
IGNORED_BLOCKER_WORDS = ("none", "approved", "unblocked", "resolved", "done", "answered", "non-blocking", "apply:", "skip:")

AUTO_SESSION_PREFIX = "[auto]"
AGENT_ATTENTION_STATES = {"waiting", "permission", "blocked"}
DELTA_STATUS_MARKERS = ("GATE_1", "GATE_2", "BLOCKED", "PAUSED", "STAGING_TESTS")
REMIND_AFTER_SECONDS = 3600


def is_ignored_repo(repo: Optional[str], path: Optional[str] = "") -> bool:
    if repo and repo.lower() in IGNORED_REPOS:
        return True
    real = os.path.realpath(path) if path else ""
    return any(real == p or real.startswith(p + os.sep) for p in INFRA_PATHS if p)


def resolve_orca_cmd() -> Optional[str]:
    for candidate in (CFG.get("orca_cli"), os.environ.get("ORCA_CLI_COMMAND")):
        if candidate and os.path.realpath(expand(candidate)) != GNOME_SCREEN_READER:
            return expand(candidate) if os.sep in candidate else candidate
    for candidate in ("orca-ide", "orca-dev", "orca"):
        path = shutil.which(candidate)
        if path and os.path.realpath(path) != GNOME_SCREEN_READER:
            return path
    return None


def run_json(cmd: List[str], cwd: Optional[str] = None, timeout: int = 10) -> Any:
    try:
        proc = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=timeout)
        if proc.returncode == 0 and proc.stdout.strip():
            return json.loads(proc.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        pass
    return None


def run_orca(args: str) -> Dict[str, Any]:
    orca = resolve_orca_cmd()
    if not orca:
        return {}
    return run_json(shlex.split(orca) + shlex.split(args)) or {}


def extract_issue_number(text: Optional[str]) -> Optional[str]:
    m = re.search(r"(?:issue-|#)(\d+)", text or "", re.IGNORECASE)
    return m.group(1) if m else None


def _header_value(line: str, key: str) -> Optional[str]:
    if line.lower().startswith(key.lower() + ":"):
        return line.split(":", 1)[1].strip()
    return None


def parse_state_file(path: str) -> Dict[str, Any]:
    slug = os.path.basename(os.path.dirname(path))
    info: Dict[str, Any] = {
        "file": path, "slug": slug, "title": None, "updated_at": None, "issue": None,
        "issue_num": extract_issue_number(slug), "worktree": None, "branch": None,
        "size": None, "status": None, "prs": None, "blockers": [], "waits": [],
        "frictions": [], "pending_rules": [],
    }
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            lines = [l.strip() for l in f]
    except OSError:
        return info

    headers = {"updated": "updated_at", "issue": "issue", "worktree": "worktree", "branch": "branch",
               "size": "size", "status": "status", "prs": "prs"}
    section = ""
    for line in lines:
        if not line or line.startswith("<!--"):
            continue
        if line.startswith("# STATE"):
            info["title"] = re.sub(r"^#\s*STATE\s*[—\-:]\s*", "", line).strip()
            info["issue_num"] = info["issue_num"] or extract_issue_number(info["title"])
            continue
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        if not section:
            for key, field in headers.items():
                value = _header_value(line, key)
                if value is not None:
                    info[field] = value
                    if field == "issue":
                        info["issue_num"] = info["issue_num"] or extract_issue_number(value)
                    break
            continue

        is_item = line.startswith(("-", "*"))
        item = line.lstrip("-* ").strip()
        if section == "summary" and "next step" in line.lower():
            value = line.split(":", 1)[-1].strip().strip("*").strip()
            if value and "autopilot" not in value.lower() and not value.lower().startswith("none"):
                info["waits"].append(value)
        elif section.startswith("pending decisions") and is_item:
            if item and not any(w in item.lower() for w in IGNORED_BLOCKER_WORDS):
                info["blockers"].append(item)
        elif section.startswith("user-declared rules") and is_item and "[pending]" in item.lower():
            info["pending_rules"].append(item)
        elif section.startswith("friction") and is_item and "[pending]" in item.lower():
            info["frictions"].append(item)

    tasks_md = os.path.join(os.path.dirname(path), "tasks.md")
    if os.path.isfile(tasks_md):
        with open(tasks_md, encoding="utf-8", errors="ignore") as tf:
            phases = [l.strip() for l in tf if re.match(r"^\s*-\s*\[[ xX]\]\s*Phase\s+\d+", l)]
        done = sum(1 for p in phases if re.match(r"^-\s*\[[xX]\]", p))
        if phases:
            info["tasks_progress"] = f"{done}/{len(phases)} phases"
    return info


def discover_states(repo_path: str) -> List[Dict[str, Any]]:
    states, seen = [], set()
    for path in sorted(glob.glob(os.path.join(repo_path, ".local", "tasks", "*", "STATE.md"))):
        real = os.path.realpath(path)
        if real not in seen:
            seen.add(real)
            states.append(parse_state_file(path))
    return states


def fetch_prs(repo_path: str, with_checks: bool = False, limit: int = 25) -> List[Dict[str, Any]]:
    if not os.path.exists(os.path.join(repo_path, ".git")):
        return []
    fields = "number,title,state,headRefName,baseRefName,isDraft,mergedAt"
    if with_checks:
        fields += ",statusCheckRollup"
    data = run_json(["gh", "pr", "list", "--state", "all", "--limit", str(limit), "--json", fields],
                    cwd=repo_path, timeout=15)
    return data or []


def match_prs(prs: List[Dict[str, Any]], issue_num: Optional[str], branch: Optional[str]) -> List[Dict[str, Any]]:
    matched = []
    for pr in prs:
        head, title = pr.get("headRefName") or "", pr.get("title") or ""
        if branch and branch in head:
            matched.append(pr)
        elif issue_num and (re.search(rf"\bissue-{issue_num}\b", head, re.I) or re.search(rf"#{issue_num}\b", title)):
            matched.append(pr)
    return matched


def task_label(repo: str, tag: Any, title: Optional[str] = None, max_title: int = 55) -> str:
    raw = str(tag).lstrip("#")
    tag = f"#{raw}" if raw.isdigit() else raw
    clean = re.sub(r"^#\d+\s*[-—:]?\s*", "", str(title or "")).strip()
    if not clean or clean == raw:
        return f"[{repo} · {tag}]"
    if len(clean) > max_title:
        clean = clean[: max_title - 1] + "…"
    return f"[{repo} · {tag} - {clean}]"


def classify(state: Dict[str, Any], prs: List[Dict[str, Any]]) -> Optional[str]:
    """Return 'staging', 'paused', 'gate' or None for an open task."""
    status = (state.get("status") or "").upper()
    staging = CFG["staging_branch"]
    protected = set(CFG["protected_branches"])
    merged_staging = any(p.get("state") == "MERGED" and p.get("baseRefName") == staging for p in prs)
    merged_main = any(p.get("state") == "MERGED" and p.get("baseRefName") in protected for p in prs)
    if (merged_staging and not merged_main) or "STAGING_TESTS" in status:
        return "staging"
    if "PAUSED" in status or "QUOTA" in status:
        return "paused"
    if any(m in status for m in GATE_MARKERS):
        return "gate"
    return None


def get_fleet(show_all: bool = False) -> Dict[str, Any]:
    worktrees = run_orca("worktree ps --json").get("result", {}).get("worktrees", [])
    terminals = run_orca("terminal list --json").get("result", {}).get("terminals", [])
    terms_by_wt: Dict[str, List[Dict[str, Any]]] = {}
    for t in terminals:
        if t.get("worktreePath"):
            terms_by_wt.setdefault(t["worktreePath"], []).append(t)

    repo_states: Dict[str, List[Dict[str, Any]]] = {}
    repo_prs: Dict[str, List[Dict[str, Any]]] = {}
    for path in repo_paths():
        name = os.path.basename(path)
        if not is_ignored_repo(name, path):
            repo_states[name], repo_prs[name] = discover_states(path), fetch_prs(path)
    for wt in worktrees:
        name, path = wt.get("repo"), wt.get("path") or ""
        if name and path and name not in repo_states and not is_ignored_repo(name, path):
            repo_states[name], repo_prs[name] = discover_states(path), fetch_prs(path)

    fleet: Dict[str, Any] = {"tasks": [], "gates": [], "staging": [], "paused": [], "running": [],
                             "idle": [], "pending_learnings": 0}
    claimed = set()
    protected = set(CFG["protected_branches"])

    for repo, states in repo_states.items():
        for st in states:
            prs = match_prs(repo_prs.get(repo, []), st["issue_num"], st.get("branch"))
            status = (st.get("status") or "").upper()
            learnings = len(st["frictions"]) + len(st["pending_rules"])
            fleet["pending_learnings"] += learnings
            done = any(m in status for m in DONE_MARKERS)
            merged_main = any(p.get("state") == "MERGED" and p.get("baseRefName") in protected for p in prs)
            if done and not show_all and not learnings:
                continue
            tag = st["issue_num"] or st["slug"]
            entry = {
                "repo": repo, "tag": tag, "title": st.get("title"), "status": st.get("status") or "UNKNOWN",
                "size": st.get("size"), "updated_at": st.get("updated_at"), "file": st["file"],
                "merged_in_main": merged_main, "progress": st.get("tasks_progress"),
                "prs": [f"#{p['number']} ({p['state']}{' DRAFT' if p.get('isDraft') else ''} -> {p.get('baseRefName')})" for p in prs[:3]],
                "blockers": st["blockers"] or st["waits"],
            }
            fleet["tasks"].append(entry)
            group = None if (done or merged_main) else classify(st, prs)
            if group:
                fleet[{"gate": "gates", "staging": "staging", "paused": "paused"}[group]].append(entry)
                claimed.add((repo, str(tag)))

    for wt in worktrees:
        path, repo = wt.get("path") or "", wt.get("repo") or "unknown"
        if is_ignored_repo(repo, path):
            continue
        branch = (wt.get("branch") or "").replace("refs/heads/", "")
        wt_issue = extract_issue_number(branch) or extract_issue_number(path)
        if (repo, str(wt_issue or branch)) in claimed:
            continue
        state = next((s for s in repo_states.get(repo, [])
                      if (s["worktree"] and os.path.realpath(s["worktree"]) == os.path.realpath(path))
                      or (wt_issue and s["issue_num"] == wt_issue)
                      or (branch not in protected and s["slug"] in branch)), None)
        agents = wt.get("agents", [])
        live = wt.get("liveTerminalCount", 0)
        status = ((state or {}).get("status") or "").upper()
        running = any(a.get("state") in ("working", "running") for a in agents) or any(m in status for m in EXECUTING_MARKERS)
        item = {
            "repo": repo, "branch": branch, "path": path, "live_terminals": live,
            "tag": wt_issue or branch, "title": (state or {}).get("title"),
            "status": (state or {}).get("status"),
            "agents": [f"{a.get('agentType')}: {(a.get('state') or '?').upper()}" for a in agents],
            "terminals": [((t.get("preview") or "").strip().split("\n") or [""])[-1][:90] for t in terms_by_wt.get(path, [])],
        }
        if running and (live > 0 or wt.get("status") not in ("inactive", None)):
            fleet["running"].append(item)
        else:
            fleet["idle"].append(item)
    return fleet


def render(fleet: Dict[str, Any], show_all: bool = False) -> None:
    divider = "─" * 66
    print(f"FLEET · {datetime.now().strftime('%d/%m %H:%M')} {divider}\n")
    print(f"DECISIONS PENDING ({len(fleet['gates'])})")
    if not fleet["gates"]:
        print("   No gate or decision is blocking execution.")
    for i, g in enumerate(fleet["gates"], 1):
        print(f" {i}. {task_label(g['repo'], g['tag'], g['title'])}")
        print(f"    -> Decision: {'; '.join(g['blockers']) or 'see STATE.md'}")
        print(f"    -> Status: {g['status']}")
    if fleet["staging"]:
        print(f"\nSTAGING TESTS ({len(fleet['staging'])})")
        for s in fleet["staging"]:
            print(f" - {task_label(s['repo'], s['tag'], s['title'])} ({', '.join(s['prs']) or 'no PR'})")
    print(f"\nRUNNING ({len(fleet['running'])})")
    if not fleet["running"]:
        print("   No active terminal right now.")
    for r in fleet["running"]:
        agents = ", ".join(r["agents"]) or f"{r['live_terminals']} term"
        print(f" - {task_label(r['repo'], r['tag'], r['title'])} [{agents}] — {_short(r['status'] or '', 40)}")
    if fleet["paused"]:
        print(f"\nPAUSED / QUOTA ({len(fleet['paused'])})")
        for p in fleet["paused"]:
            print(f" - {task_label(p['repo'], p['tag'], p['title'])}")
            print(f"   -> {'; '.join(p['blockers']) or 'usage limit reached'}")
    if fleet["idle"]:
        print(f"\nIDLE / AVAILABLE ({len(fleet['idle'])})")
        for item in fleet["idle"]:
            desc = "free" if item["live_terminals"] else "inactive"
            print(f" - {task_label(item['repo'], item['tag'], item['title'])} ({item['live_terminals']} term) — {desc}")
    if show_all:
        print(f"\nALL TRACKED TASKS ({len(fleet['tasks'])})")
        for t in fleet["tasks"]:
            warn = " [PR ALREADY MERGED TO MAIN]" if t["merged_in_main"] and "DONE" not in t["status"].upper() else ""
            print(f" - {task_label(t['repo'], t['tag'], t['title'])} — {t['status']}{warn}")
            print(f"   -> PRs: {', '.join(t['prs']) or 'none'} | Updated: {t.get('updated_at') or '?'}")
    print("\n" + "─" * 66)


# ---------------------------------------------------------------- delta mode

def _state_paths() -> Tuple[str, str]:
    base = state_dir("fleet")
    return os.path.join(base, "radar-delta.json"), os.path.join(base, "events.jsonl")


def _short(text: Any, size: int = 110) -> str:
    t = " ".join(str(text or "").split())
    return t if len(t) <= size else t[: size - 1] + "…"


def _pr_checks(pr: Dict[str, Any]) -> str:
    conclusions = {(c.get("conclusion") or c.get("state") or "").upper() for c in pr.get("statusCheckRollup") or []}
    if conclusions & {"FAILURE", "ERROR", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED"}:
        return "failing"
    if conclusions & {"", "PENDING", "IN_PROGRESS", "QUEUED", "EXPECTED"}:
        return "pending"
    return "ok" if conclusions else "none"


def _read_events(path: str, offset: int) -> Tuple[List[Dict[str, Any]], int]:
    if not os.path.isfile(path):
        return [], 0
    if offset > os.path.getsize(path):
        offset = 0
    events = []
    with open(path, encoding="utf-8", errors="ignore") as f:
        f.seek(offset)
        for line in f:
            if line.strip():
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    events.append({"source": "?", "text": line.strip()})
        offset = f.tell()
    return events, offset


def compute_delta() -> List[str]:
    state_file, events_file = _state_paths()
    now = datetime.now()
    now_ts = int(now.timestamp())
    try:
        with open(state_file, encoding="utf-8") as f:
            prev = json.load(f)
    except (OSError, json.JSONDecodeError):
        prev = None
    first_run = prev is None
    prev = prev or {}
    reminded = prev.get("reminded", {})
    lines: List[str] = []
    attention_keys = set()

    def attention(key: str, changed: bool, text: str) -> None:
        attention_keys.add(key)
        if changed:
            lines.append(text)
            reminded[key] = now_ts
        elif now_ts - reminded.get(key, 0) >= REMIND_AFTER_SECONDS:
            lines.append(text + "  (still pending)")
            reminded[key] = now_ts

    cur_agents: Dict[str, str] = {}
    repo_dirs: Dict[str, str] = {}
    for wt in run_orca("worktree ps --json").get("result", {}).get("worktrees", []):
        repo, path = wt.get("repo") or "?", wt.get("path") or ""
        if is_ignored_repo(repo, path):
            continue
        repo_dirs.setdefault(repo, path)
        branch = (wt.get("branch") or "").replace("refs/heads/", "")
        for a in wt.get("agents", []):
            key = a.get("paneKey")
            if not key or (a.get("conversationName") or "").startswith(AUTO_SESSION_PREFIX):
                continue
            state = (a.get("state") or "").lower()
            cur_agents[key] = state
            old = prev.get("agents", {}).get(key)
            where = f"[{repo} · {branch}] {a.get('agentType')}"
            if state in AGENT_ATTENTION_STATES:
                detail = a.get("toolName") or _short(a.get("lastAssistantMessage"), 90)
                attention(f"agent:{key}", old != state, f"[WAITING] AGENT {where} is {state}: {detail}")
            elif state == "done" and old not in (None, "done") and not first_run:
                lines.append(f"[DONE] AGENT {where} finished: \"{_short(a.get('lastAssistantMessage'))}\"")

    for path in repo_paths():
        repo_dirs.setdefault(os.path.basename(path), path)
    cur_tasks: Dict[str, str] = {}
    for repo, path in repo_dirs.items():
        for st in discover_states(path):
            key = os.path.realpath(st["file"])
            status = (st.get("status") or "").strip()
            cur_tasks[key] = status
            old = prev.get("tasks", {}).get(key)
            label = task_label(repo, st["issue_num"] or st["slug"], st.get("title"))
            if any(m in status.upper() for m in DELTA_STATUS_MARKERS):
                ask = "; ".join(st["blockers"] or st["waits"])
                prefix = "[PAUSED]" if "PAUSED" in status.upper() else "[STAGING]" if "STAGING" in status.upper() else "[GATE]"
                attention(f"task:{key}", old != status, f"{prefix} {label} {_short(status, 40)} — {_short(ask, 140) or 'see STATE.md'}")
            elif old is not None and old != status:
                lines.append(f"[TASK] {label} {_short(old, 30)} -> {_short(status, 50)}")

    cur_prs: Dict[str, Dict[str, str]] = {}
    known_repos = {k.split("#")[0] for k in prev.get("prs", {})}
    for repo, path in repo_dirs.items():
        for pr in fetch_prs(path, with_checks=True, limit=15):
            key = f"{repo}#{pr['number']}"
            st = pr.get("state")
            checks = _pr_checks(pr) if st == "OPEN" else "n/a"
            cur_prs[key] = {"state": st, "checks": checks}
            old = prev.get("prs", {}).get(key)
            if first_run or repo not in known_repos:
                continue
            title = _short(pr.get("title"), 60)
            if old is None:
                lines.append(f"[PR] new [{repo}] #{pr['number']} -> {pr.get('baseRefName')}: {title}")
            elif old.get("state") != st:
                lines.append(f"[PR] [{repo}] #{pr['number']} {old.get('state')} -> {st}: {title}")
            if checks == "failing" and (old or {}).get("checks") != "failing":
                lines.append(f"[CI FAIL] [{repo}] #{pr['number']} has failing checks: {title}")

    events, offset = _read_events(events_file, prev.get("events_offset", 0))
    for ev in events:
        lines.append(f"[EVENT] {str(ev.get('source', '?')).upper()}: {_short(ev.get('text'), 200)}")

    today = now.strftime("%Y-%m-%d")
    close_date = prev.get("daily_close_date")
    hh, mm = (int(x) for x in CFG["daily_close_time"].split(":"))
    if now.weekday() < 5 and (now.hour, now.minute) >= (hh, mm) and close_date != today:
        lines.append("[DAILY CLOSE] Run the daily close now (daily-log skill).")
        close_date = today

    tmp = state_file + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"updated_at": now.isoformat(timespec="seconds"), "agents": cur_agents, "tasks": cur_tasks,
                   "prs": cur_prs, "reminded": {k: v for k, v in reminded.items() if k in attention_keys},
                   "events_offset": offset, "daily_close_date": close_date}, f, indent=1)
    os.replace(tmp, state_file)
    return lines


def run_delta(notify: bool) -> int:
    lines = compute_delta()
    if not lines:
        return 1
    print(f"[fleet-delta {datetime.now().strftime('%Y-%m-%d %H:%M')}] {len(lines)} event(s)")
    for line in lines:
        print(line)
    pending = sum(1 for l in lines if l.startswith(("[GATE]", "[WAITING]")))
    if notify and pending and shutil.which("notify-send"):
        subprocess.run(["notify-send", "Fleet", f"{pending} decision(s) waiting for you"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return 0


def main() -> None:
    if "--delta" in sys.argv:
        sys.exit(run_delta(notify="--notify" in sys.argv))
    show_all = "--all" in sys.argv
    fleet = get_fleet(show_all=show_all)
    if "--json" in sys.argv:
        print(json.dumps(fleet, indent=2, ensure_ascii=False))
    else:
        render(fleet, show_all=show_all)


if __name__ == "__main__":
    main()
