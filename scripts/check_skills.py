#!/usr/bin/env python3
"""Static checks for skills and agents, run in CI and before every process-improver commit.

- frontmatter with `name` and `description`; a skill's name matches its folder
- no duplicate names across skills and agents
- relative Markdown links resolve
- SKILL.md stays under the size budget (detail belongs in references/)
- no emojis, no absolute home paths, only known {{PLACEHOLDERS}}
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_MAX_BYTES = 12_000
KNOWN_PLACEHOLDERS = {"OUTPUT_LANGUAGE", "FRONTIER_MODEL", "MAIN_MODEL", "LIGHT_MODEL",
                      "TOOLKIT_DIR", "WORK_LOGS_DIR", "WORKTREES_DIR"}
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]")
HOME_PATH = re.compile(r"/home/[a-z]|/Users/[A-Za-z]")
LINK = re.compile(r"\]\(([^)\s]+)\)")
PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")


def frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            key, _, value = line.partition(":")
            out[key.strip()] = value.strip()
    return out


def check() -> list:
    errors, names = [], {}
    defs = [(p, p.parent.name) for p in sorted((ROOT / "skills").glob("*/SKILL.md"))]
    defs += [(p, None) for p in sorted((ROOT / "agents").glob("*.md"))]
    for path, folder in defs:
        rel = path.relative_to(ROOT)
        fm = frontmatter(path.read_text(encoding="utf-8"))
        if not fm.get("name") or not fm.get("description"):
            errors.append(f"{rel}: frontmatter needs name and description")
            continue
        if folder and fm["name"] != folder:
            errors.append(f"{rel}: name '{fm['name']}' does not match folder '{folder}'")
        if fm["name"] in names:
            errors.append(f"{rel}: duplicate name '{fm['name']}' (also in {names[fm['name']]})")
        names[fm["name"]] = rel
        if folder and path.stat().st_size > SKILL_MAX_BYTES:
            errors.append(f"{rel}: {path.stat().st_size} bytes, over the {SKILL_MAX_BYTES} budget; move detail to references/")

    texts = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix in {".md", ".py", ".sh", ".json", ".yml"}
             and ".git" not in p.parts and "results" not in p.parts]
    for path in texts:
        rel = path.relative_to(ROOT)
        text = path.read_text(encoding="utf-8")
        if EMOJI.search(text):
            errors.append(f"{rel}: contains emoji")
        if HOME_PATH.search(text) and path.name != "check_skills.py":
            errors.append(f"{rel}: absolute home path")
        if path.suffix != ".md":
            continue
        for name in set(PLACEHOLDER.findall(text)) - KNOWN_PLACEHOLDERS:
            errors.append(f"{rel}: unknown placeholder {{{{{name}}}}}")
        for target in LINK.findall(text):
            if re.match(r"^(https?:|mailto:|#|file:)", target) or "{{" in target or "<" in target:
                continue
            if not (path.parent / target.split("#")[0]).exists():
                errors.append(f"{rel}: broken link {target}")
    return errors


if __name__ == "__main__":
    problems = check()
    for p in problems:
        print(p)
    print(f"{len(problems)} problem(s)" if problems else "All skill checks passed.")
    sys.exit(1 if problems else 0)
