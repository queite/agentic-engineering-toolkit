"""Configuration shared by every script in the toolkit.

Resolution order: $AGENTIC_TOOLKIT_CONFIG, then <toolkit>/config.json. Missing keys
fall back to DEFAULTS so scripts still run (with empty repo lists) before setup.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent

DEFAULTS: Dict[str, Any] = {
    "output_language": "English",
    "author_emails": [],
    "repos": [],
    "ignored_repos": [],
    "infra_paths": [],
    "work_logs_dir": "~/work-logs",
    "worktrees_dir": "~/dev/.worktrees",
    "state_dir": "~/.local/state/agentic-toolkit",
    "protected_branches": ["main", "master"],
    "staging_branch": "staging",
    "daily_close_time": "17:45",
    "orca_cli": "",
    "models": {"frontier": "", "main": "", "light": ""},
    "price_table_url": "https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json",
    "pricing_overrides": {},
    "blocked_command_patterns": [],
}

_cache: Dict[str, Any] = {}


def config_file() -> Path:
    env = os.environ.get("AGENTIC_TOOLKIT_CONFIG")
    return Path(env).expanduser() if env else ROOT / "config.json"


def load_config() -> Dict[str, Any]:
    path = config_file()
    key = str(path)
    if key in _cache:
        return _cache[key]
    cfg = dict(DEFAULTS)
    if path.is_file():
        with open(path, encoding="utf-8") as f:
            cfg.update(json.load(f))
    _cache[key] = cfg
    return cfg


def expand(path: str) -> str:
    return os.path.abspath(os.path.expanduser(os.path.expandvars(path))) if path else ""


def path_setting(key: str) -> str:
    return expand(load_config()[key])


def repo_paths() -> List[str]:
    """Configured repositories; entries may be globs (e.g. ~/dev/company/*)."""
    import glob

    found: List[str] = []
    for entry in load_config()["repos"]:
        for match in sorted(glob.glob(expand(entry))) or [expand(entry)]:
            if os.path.isdir(match) and match not in found:
                found.append(match)
    return found


def state_dir(*parts: str) -> str:
    path = os.path.join(path_setting("state_dir"), *parts)
    os.makedirs(path, exist_ok=True)
    return path
