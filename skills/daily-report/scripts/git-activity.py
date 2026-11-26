#!/usr/bin/env python3
"""Collect and structure git commits from one or more repositories for a date range.

Commits are filtered by `author_emails` from config.json unless --author is given
(`--author all` disables the filter).

Usage:
    git-activity.py --repo <path> [<path> ...] --since YYYY-MM-DD --until YYYY-MM-DD [--author ...] [--json]
"""

import argparse
import datetime
import json
import os
import subprocess
import sys
from typing import Dict, List, Optional

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib"))
from toolkit_config import load_config  # noqa: E402


def run_git(repo: str, args: List[str]) -> str:
    try:
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout.strip()
    except subprocess.CalledProcessError as e:
        sys.stderr.write(f"git failed in {repo}: {e.stderr}\n")
        return ""


def day_label(date_str: str) -> str:
    """YYYY-MM-DD -> 'DD/MM (Weekday)'."""
    try:
        dt = datetime.datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return date_str
    return f"{dt.strftime('%d/%m')} ({dt.strftime('%A')})"


def parse_authors(values: Optional[List[str]]) -> List[str]:
    """Author filters from the CLI; empty list means no filter."""
    if not values:
        return list(load_config()["author_emails"])
    authors: List[str] = []
    for item in values:
        if item.lower() == "all":
            return []
        authors.extend(a.strip() for a in item.split(",") if a.strip())
    return authors


def collect_repo(repo_path: str, since: str, until: str, authors: List[str]) -> Optional[Dict]:
    path = os.path.abspath(os.path.expanduser(repo_path))
    if not os.path.exists(os.path.join(path, ".git")):
        sys.stderr.write(f"Error: {path} is not a git repository.\n")
        return None
    args = ["log", f"--since={since} 00:00:00" if len(since) == 10 else f"--since={since}",
            f"--until={until} 23:59:59" if len(until) == 10 else f"--until={until}",
            "--format=%h|%ad|%an|%ae|%s", "--date=short"]
    args += [f"--author={a}" for a in authors]
    commits, daily = [], {}
    for line in filter(None, run_git(path, args).split("\n")):
        parts = line.split("|", 4)
        if len(parts) < 5:
            continue
        sha, date_str, name, email, subject = parts
        stat = run_git(path, ["show", "--stat", "--format=", sha])
        files = [l.split("|")[0].strip() for l in stat.split("\n") if "|" in l]
        commit = {"hash": sha, "date": date_str, "day": day_label(date_str), "author": name,
                  "email": email, "subject": subject, "changed_files": files}
        commits.append(commit)
        daily.setdefault(commit["day"], []).append(commit)
    return {"repo_name": os.path.basename(path), "repo_path": path,
            "author_filter": ", ".join(authors) or "all", "total_commits": len(commits),
            "daily_commits": daily, "commits": commits}


def main() -> None:
    ap = argparse.ArgumentParser(description="Collect git commit data for activity reports.")
    ap.add_argument("--repo", nargs="+", required=True, help="Repository path(s)")
    ap.add_argument("--since", required=True, help="Start date (YYYY-MM-DD)")
    ap.add_argument("--until", required=True, help="End date (YYYY-MM-DD)")
    ap.add_argument("--author", nargs="+", help="Author name(s) or email(s); default: author_emails from config.json; 'all' for everyone")
    ap.add_argument("--json", action="store_true", help="Print JSON")
    a = ap.parse_args()
    authors = parse_authors(a.author)
    results = [r for r in (collect_repo(p, a.since, a.until, authors) for p in a.repo) if r]
    if a.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
        return
    for r in results:
        print("=" * 50)
        print(f"Project: {r['repo_name']} ({r['repo_path']})")
        print(f"Author filter: {r['author_filter']}")
        print(f"Period: {a.since} to {a.until}")
        print(f"Total commits: {r['total_commits']}")
        print("=" * 50 + "\n")
        for day, commits in sorted(r["daily_commits"].items()):
            print(f"### {day}")
            for c in commits:
                print(f"  - [{c['hash']}] {c['subject']} ({c['date']})")
                if c["changed_files"]:
                    shown = ", ".join(c["changed_files"][:5])
                    extra = len(c["changed_files"]) - 5
                    print(f"    Files: {shown}" + (f" (+{extra} files)" if extra > 0 else ""))
            print()


if __name__ == "__main__":
    main()
