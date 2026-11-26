#!/usr/bin/env python3
"""Blocks shell commands an agent must never run on its own.

Claude Code calls it as a PreToolUse hook with the tool call as JSON on stdin; exit
code 2 blocks the call and stderr is shown to the agent. Other runtimes can call
`command-guard.py --check "<command>"` from their own pre-execution hook.

Always blocked: pushing to a protected branch, force pushes (except
--force-with-lease), skipping git hooks with --no-verify, and the human override
variable of the git pre-push guard. Production deploys are project-specific, so they
come from `blocked_command_patterns` in config.json.
"""

import json
import os
import re
import sys
from typing import List, Optional

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from toolkit_config import load_config  # noqa: E402


def built_in_rules(protected: List[str]) -> List[tuple]:
    branches = "|".join(re.escape(b) for b in protected) or r"(?!)"
    target = rf"(?:\s|:|refs/heads/)(?:{branches})(?=\s|$|;|&|\|)"
    return [
        (rf"\bgit\s+push\b[^;&|]*{target}", "pushing to a protected branch is done by a human after review"),
        (r"\bgit\s+push\b[^;&|]*\s(--force(?!-with-lease)\b|-f\b)", "force push rewrites shared history; use --force-with-lease on your own branch"),
        (r"\bgit\s+(push|commit)\b[^;&|]*\s--no-verify\b", "--no-verify skips the repository's guard hooks"),
        (r"\bALLOW_PROTECTED_PUSH=", "the protected-push override is reserved for humans"),
    ]


def violation(command: str, cfg: Optional[dict] = None) -> Optional[str]:
    cfg = cfg or load_config()
    rules = built_in_rules(cfg.get("protected_branches", []))
    rules += [(p, "matches a blocked command pattern in config.json (production or destructive operation)")
              for p in cfg.get("blocked_command_patterns", [])]
    for pattern, reason in rules:
        if re.search(pattern, command):
            return reason
    return None


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--check":
        command = sys.argv[2]
    else:
        try:
            payload = json.load(sys.stdin)
        except json.JSONDecodeError:
            return 0
        command = (payload.get("tool_input") or {}).get("command") or ""
    reason = violation(command)
    if reason:
        print(f"Blocked by command-guard: {reason}. Ask the user to run it if it is really needed.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
