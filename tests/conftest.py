import importlib.util
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session", autouse=True)
def isolated_config(tmp_path_factory):
    """Point every script at a throwaway config and state dir, never the user's."""
    base = tmp_path_factory.mktemp("toolkit")
    cfg = {
        "author_emails": ["dev@example.com"],
        "repos": [],
        "work_logs_dir": str(base / "logs"),
        "state_dir": str(base / "state"),
        "protected_branches": ["main", "master"],
        "staging_branch": "staging",
        "blocked_command_patterns": [r"vercel\b.*--prod\b"],
    }
    path = base / "config.json"
    path.write_text(json.dumps(cfg))
    os.environ["AGENTIC_TOOLKIT_CONFIG"] = str(path)
    return cfg


def load_script(relpath: str):
    path = ROOT / relpath
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def load():
    return load_script
