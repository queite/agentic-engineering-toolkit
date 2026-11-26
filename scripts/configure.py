#!/usr/bin/env python3
"""Fills the {{PLACEHOLDERS}} in skills and agents with the values from config.json.

Run it once on your fork after creating config.json. It edits the files in place;
to change a value later, restore the files (`git checkout -- skills agents`) and run
it again. `--check` lists the placeholders still unfilled and exits 1 if any remain.

Usage:
    python3 scripts/configure.py [--check]
"""

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from toolkit_config import ROOT, config_file, load_config, path_setting  # noqa: E402

PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")


def values() -> dict:
    cfg = load_config()
    models = cfg.get("models", {})
    return {
        "OUTPUT_LANGUAGE": cfg["output_language"],
        "FRONTIER_MODEL": models.get("frontier", ""),
        "MAIN_MODEL": models.get("main", ""),
        "LIGHT_MODEL": models.get("light", ""),
        "TOOLKIT_DIR": str(ROOT),
        "WORK_LOGS_DIR": path_setting("work_logs_dir"),
        "WORKTREES_DIR": path_setting("worktrees_dir"),
    }


def files():
    for folder in ("skills", "agents"):
        yield from sorted((ROOT / folder).rglob("*.md"))


def main() -> int:
    if "--check" in sys.argv:
        left = {(str(p.relative_to(ROOT)), m) for p in files() for m in PLACEHOLDER.findall(p.read_text(encoding="utf-8"))}
        for path, name in sorted(left):
            print(f"{path}: {{{{{name}}}}}")
        return 1 if left else 0
    if not config_file().is_file():
        print(f"Missing {config_file()}. Copy config.example.json to config.json and edit it first.", file=sys.stderr)
        return 1
    vals = values()
    missing = [k for k, v in vals.items() if not v or v.startswith("<")]
    if missing:
        print(f"Fill these settings in config.json first: {', '.join(missing)}", file=sys.stderr)
        return 1
    changed = 0
    for path in files():
        text = path.read_text(encoding="utf-8")
        new = PLACEHOLDER.sub(lambda m: vals.get(m.group(1), m.group(0)), text)
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed += 1
    print(f"Filled placeholders in {changed} file(s).")
    return 0


if __name__ == "__main__":
    os.chdir(ROOT)
    sys.exit(main())
