#!/usr/bin/env python3
"""AI usage and cost telemetry from local agent transcripts.

Reads Claude Code session logs (~/.claude/projects) and Antigravity transcripts
(CLI, IDE and Orca chat) and reports turns, tokens, API-equivalent value per model
and per project, and how much of the spend comes from light turns that a cheaper or
local model could take. Prices come from lib/pricing.py: `pricing_overrides` in
config.json first, then the public LiteLLM price table; models found in neither are
listed as unpriced instead of getting a guessed price.

Usage:
    ai-usage-report.py [--date YYYY-MM-DD] [--days N] [--save] [--json]
"""

import argparse
import glob
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib"))
from pricing import DEFAULT_PRICE_TABLE_URL, PriceBook  # noqa: E402
from toolkit_config import load_config, path_setting  # noqa: E402

CFG = load_config()
PRICES = PriceBook(CFG.get("pricing_overrides") or {}, CFG.get("price_table_url", DEFAULT_PRICE_TABLE_URL), "agentic-toolkit")
HOME = os.path.expanduser("~")

ANTIGRAVITY_TRANSCRIPTS = [
    "~/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript.jsonl",
    "~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl",
    "~/.gemini/antigravity-ide/brain/*/.system_generated/logs/transcript.jsonl",
    "~/.config/orca/antigravity-chat/*/brain/*/.system_generated/logs/transcript.jsonl",
]


def parse_iso_timestamp(ts: Optional[str]) -> Optional[datetime]:
    """Parse an ISO-8601 timestamp into the machine's local timezone."""
    if not ts or not isinstance(ts, str):
        return None
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None
    # Naive timestamps are taken as local time.
    return dt.astimezone()


def project_from_path(path: Optional[str], fallback: str = "other") -> str:
    """Repository name for a working directory, counting a worktree as its repository."""
    p = (path or "").rstrip("/")
    if not p:
        return fallback
    for pattern in (r"/orca/workspaces/([^/]+)", r"/\.?worktrees/([^/]+)"):
        m = re.search(pattern, p)
        if m:
            return m.group(1)
    for repo in CFG["repos"]:
        base = os.path.basename(os.path.expanduser(repo).rstrip("/*"))
        if base and f"/{base}" in p + "/":
            return base
    return os.path.basename(p) or fallback


def project_from_text(text: str, current: str) -> str:
    """Antigravity steps carry no cwd; infer the project from absolute paths they mention."""
    m = re.search(re.escape(HOME) + r"/[^\s\"']*", text)
    return project_from_path(m.group(0), current) if m else current


def is_heavy_turn(context_tokens: int, output_tokens: int, thinking_tokens: int, tool_calls: int) -> bool:
    """Whether a turn plausibly needed a strong model. Base prompt + tool schemas already
    take ~25-35k cached tokens, so the context threshold sits well above that."""
    return context_tokens > 65_000 or thinking_tokens > 350 or output_tokens > 750 or tool_calls >= 3


def _turn(provider, day, model, project, session, inp, cw, cr, out, think, tools, cw_1h=0) -> Dict[str, Any]:
    return {"provider": provider, "date": day, "model": model, "project": project, "session_id": session,
            "input_tokens": inp, "cache_write_tokens": cw, "cache_read_tokens": cr, "output_tokens": out,
            "thinking_tokens": think, "tool_calls": tools, "cost_usd": PRICES.cost(model, inp, cw, cr, out, cw_1h),
            "is_heavy": is_heavy_turn(inp + cw + cr, out, think, tools)}


def collect_claude_turns(start: str, end: str) -> List[Dict[str, Any]]:
    """Assistant turns from Claude Code transcripts, deduplicated by message id."""
    turns: Dict[str, Dict[str, Any]] = {}
    for path in glob.glob(os.path.join(HOME, ".claude/projects/**/*.jsonl"), recursive=True):
        folder = os.path.basename(os.path.dirname(path))
        try:
            with open(path, encoding="utf-8", errors="replace") as fp:
                for line in fp:
                    if '"usage"' not in line:
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    msg = rec.get("message")
                    usage = msg.get("usage") if isinstance(msg, dict) else None
                    dt = parse_iso_timestamp(rec.get("timestamp"))
                    if not isinstance(usage, dict) or not dt:
                        continue
                    day = dt.strftime("%Y-%m-%d")
                    msg_id = msg.get("id") or rec.get("requestId") or rec.get("uuid")
                    model = msg.get("model") or "unknown"
                    if not (start <= day <= end) or not msg_id or model == "<synthetic>":
                        continue
                    out = int(usage.get("output_tokens") or 0)
                    if msg_id in turns and turns[msg_id]["output_tokens"] > out:
                        continue
                    tools = sum(1 for c in msg.get("content") or [] if isinstance(c, dict) and c.get("type") == "tool_use")
                    turns[msg_id] = _turn(
                        "Claude Code", day, model, project_from_path(rec.get("cwd"), folder),
                        str(rec.get("sessionId") or folder), int(usage.get("input_tokens") or 0),
                        int(usage.get("cache_creation_input_tokens") or 0), int(usage.get("cache_read_input_tokens") or 0),
                        out, int((usage.get("output_tokens_details") or {}).get("thinking_tokens") or 0), tools,
                        int((usage.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0))
        except OSError:
            continue
    return list(turns.values())


def model_from_settings_change(text: str) -> Optional[str]:
    m = re.search(r"Model Selection`\s+from\s+.*?\s+to\s+([^\.\n]+)", text)
    return re.sub(r"\s+", "-", m.group(1).strip().lower()) if m else None


def collect_antigravity_turns(start: str, end: str) -> List[Dict[str, Any]]:
    """Planner turns from Antigravity transcripts. Older transcripts carry no token
    counts, so those are estimated from characters (~4 chars per token)."""
    t0 = datetime.strptime(start, "%Y-%m-%d").timestamp() - 86400
    turns: List[Dict[str, Any]] = []
    for pattern in ANTIGRAVITY_TRANSCRIPTS:
        for path in glob.glob(os.path.expanduser(pattern)):
            try:
                if os.path.getmtime(path) < t0:
                    continue
            except OSError:
                continue
            parts = path.split("/")
            conv = parts[-4] if len(parts) >= 4 else "unknown"
            model, project, chars = "antigravity-unknown", "other", 24_000
            try:
                with open(path, encoding="utf-8", errors="replace") as fp:
                    for line in fp:
                        try:
                            step = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        content, thinking = str(step.get("content") or ""), str(step.get("thinking") or "")
                        calls = step.get("tool_calls") or []
                        calls_str = json.dumps(calls)
                        if step.get("type") == "USER_SETTINGS_CHANGE":
                            model = model_from_settings_change(content) or model
                        project = project_from_text(content + " " + calls_str, project)
                        chars += len(content) + len(thinking) + len(calls_str)
                        if step.get("type") != "PLANNER_RESPONSE":
                            continue
                        dt = parse_iso_timestamp(step.get("created_at"))
                        if not dt or not (start <= dt.strftime("%Y-%m-%d") <= end):
                            continue
                        if step.get("input_tokens") is not None or step.get("output_tokens") is not None:
                            inp, cr = int(step.get("input_tokens") or 0), int(step.get("cache_read_tokens") or 0)
                            out = int(step.get("output_tokens") or 0)
                        else:
                            ctx = min(180_000, max(6_000, chars // 4))
                            inp, cr = int(ctx * 0.15), int(ctx * 0.85)
                            out = max(50, (len(content) + len(thinking) + len(calls_str)) // 4)
                        turns.append(_turn("Antigravity", dt.strftime("%Y-%m-%d"), step.get("model") or model,
                                           project, conv, inp, 0, cr, out, len(thinking) // 4,
                                           len(calls) if isinstance(calls, list) else 0))
            except OSError:
                continue
    return turns


def fmt_tokens(n: int) -> str:
    return f"{n / 1e6:.2f}M" if n >= 1e6 else f"{n / 1e3:.1f}k" if n >= 1e3 else str(n)


def build_report(turns: List[Dict[str, Any]], start: str, end: str) -> Tuple[str, Dict[str, Any]]:
    total = len(turns)
    cost = sum(t["cost_usd"] or 0.0 for t in turns)
    light = [t for t in turns if not t["is_heavy"]]
    light_cost = sum(t["cost_usd"] or 0.0 for t in light)
    unpriced = sorted({t["model"] for t in turns if t["cost_usd"] is None})
    light_pct = len(light) / total * 100 if total else 0.0
    light_cost_pct = light_cost / cost * 100 if cost else 0.0

    by_model: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"provider": "", "turns": 0, "heavy": 0, "sessions": set(),
                                                              "ctx": 0, "out": 0, "tools": 0, "cost": 0.0, "priced": False})
    by_project: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"turns": 0, "tokens": 0, "cost": 0.0})
    for t in turns:
        m = by_model[t["model"]]
        m["provider"] = t["provider"]
        m["turns"] += 1
        m["heavy"] += t["is_heavy"]
        m["sessions"].add(t["session_id"])
        m["ctx"] += t["input_tokens"] + t["cache_write_tokens"] + t["cache_read_tokens"]
        m["out"] += t["output_tokens"]
        m["tools"] += t["tool_calls"]
        m["cost"] += t["cost_usd"] or 0.0
        m["priced"] |= t["cost_usd"] is not None
        p = by_project[t["project"]]
        p["turns"] += 1
        p["tokens"] += t["input_tokens"] + t["cache_write_tokens"] + t["cache_read_tokens"] + t["output_tokens"]
        p["cost"] += t["cost_usd"] or 0.0

    period = start if start == end else f"{start} to {end}"
    lines = [
        f"# AI usage and cost — {period}",
        f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}*", "",
        "## 1. Summary",
        f"- **Turns:** {total}",
        f"- **API-equivalent value (estimate):** US$ {cost:.2f}",
        f"- **Complexity profile:** {100 - light_pct:.0f}% heavy turns vs. {light_pct:.0f}% light turns "
        f"(the light ones are {light_cost_pct:.1f}% of the value, US$ {light_cost:.2f})",
    ]
    if unpriced:
        lines.append("- **Unpriced models** (tokens counted, cost left out; add them to `pricing_overrides`): "
                     + ", ".join(f"`{m}`" for m in unpriced))
    lines += [
        "",
        "## 2. By model",
        "| Tool | Model | Sessions | Turns (heavy/light) | Context + cache | Output | Tool calls | API value |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for name, s in sorted(by_model.items(), key=lambda x: x[1]["cost"], reverse=True):
        lines.append(f"| {s['provider']} | `{name}` | {len(s['sessions'])} | {s['turns']} ({s['heavy']}/{s['turns'] - s['heavy']}) | "
                     f"{fmt_tokens(s['ctx'])} | {fmt_tokens(s['out'])} | {s['tools']} | "
                     + (f"US$ {s['cost']:.2f} |" if s["priced"] else "unpriced |"))
    lines += ["", "## 3. By project", "| Project | Turns | Tokens (in+cache+out) | API value |", "| :--- | :---: | :---: | :---: |"]
    for name, p in sorted(by_project.items(), key=lambda x: x[1]["cost"], reverse=True)[:10]:
        lines.append(f"| `{name}` | {p['turns']} | {fmt_tokens(p['tokens'])} | US$ {p['cost']:.2f} |")
    if light_cost_pct < 20:
        verdict = (f"Offloading does not pay off yet: {light_pct:.0f}% of turns are light, but thanks to prompt caching they are "
                   f"only {light_cost_pct:.1f}% of the value. The spend comes from heavy engineering turns.")
    else:
        verdict = (f"There is room to offload: about {light_cost_pct:.1f}% of the value (US$ {light_cost:.2f}, {len(light)} turns) "
                   "came from short, mechanical turns that the light tier or a local model could handle.")
    lines += ["", "## 4. Offload diagnosis", f"- {verdict}", ""]
    summary = {"period": period, "total_turns": total, "total_cost_usd": round(cost, 2), "heavy_turns": total - len(light),
               "light_turns": len(light), "light_pct_turns": round(light_pct, 1), "light_pct_cost": round(light_cost_pct, 1),
               "unpriced_models": unpriced}
    return "\n".join(lines), summary


def main() -> None:
    ap = argparse.ArgumentParser(description="AI usage and cost report from local agent transcripts.")
    ap.add_argument("--date", help="Last day of the period, YYYY-MM-DD (default: today).")
    ap.add_argument("--days", type=int, default=1, help="Number of days ending on --date.")
    ap.add_argument("--save", action="store_true", help="Save the report under <work_logs_dir>/ai-usage/.")
    ap.add_argument("--json", action="store_true", help="Print the summary as JSON.")
    a = ap.parse_args()
    end_dt = datetime.strptime(a.date, "%Y-%m-%d") if a.date else datetime.now()
    start = (end_dt - timedelta(days=max(1, a.days) - 1)).strftime("%Y-%m-%d")
    end = end_dt.strftime("%Y-%m-%d")
    report, summary = build_report(collect_claude_turns(start, end) + collect_antigravity_turns(start, end), start, end)
    if a.save:
        out_dir = os.path.join(path_setting("work_logs_dir"), "ai-usage")
        os.makedirs(out_dir, exist_ok=True)
        out = os.path.join(out_dir, f"{end}.md" if a.days == 1 else f"{start}_{end}.md")
        with open(out, "w", encoding="utf-8") as fp:
            fp.write(report)
        summary["saved_to"] = out
    print(json.dumps(summary, indent=2) if a.json else report)


if __name__ == "__main__":
    main()
