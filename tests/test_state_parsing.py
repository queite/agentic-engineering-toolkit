import textwrap

import pytest

STATE = textwrap.dedent("""\
    # STATE — #42 Refund window on checkout
    Updated: 2026-11-20 10:00
    Issue: #42 (https://example.com/issues/42)
    Worktree: /tmp/wt/issue-42-refund
    Branch: fix/issue-42-refund (base: main)
    Size: M
    Status: GATE_1_PLAN
    PRs: none

    ## Summary
    - **Goal:** refunds allowed within 7 days
    - **Next step / Ask for the user:** approve P1-1 (idempotency on the refund webhook)

    ## Pending Decisions and Blockers
    - Approve the plan and pick audit findings
    - None of the P2 items are blocking (non-blocking)

    ## User-Declared Rules
    - `[Pending]` 2026-11-20 — no feature flags for copy changes
    - `[Consolidated]` 2026-11-19 — tests run against the local database

    ## Friction & Learnings
    - `[Pending]` 2026-11-20 — test runner — port 5432 busy in worktrees — document the alternate port
    - `[Pending]` none so far
    """)

TASKS = textwrap.dedent("""\
    - [x] Phase 1: pure refund rule
    - [ ] Phase 2: webhook

    ### Blockers
    - Sandbox keys expire after 24h; regenerate before integration tests
    - None
    """)


@pytest.fixture
def task_dir(tmp_path):
    folder = tmp_path / "repo" / ".local" / "tasks" / "issue-42-refund"
    folder.mkdir(parents=True)
    (folder / "STATE.md").write_text(STATE)
    (folder / "tasks.md").write_text(TASKS)
    return folder


def test_radar_parses_state(load, task_dir):
    radar = load("skills/fleet-orchestrator/scripts/fleet-radar.py")
    info = radar.parse_state_file(str(task_dir / "STATE.md"))
    assert info["issue_num"] == "42"
    assert info["status"] == "GATE_1_PLAN"
    assert info["size"] == "M"
    assert info["blockers"] == ["Approve the plan and pick audit findings"]
    assert info["waits"] == ["approve P1-1 (idempotency on the refund webhook)"]
    assert len(info["pending_rules"]) == 1
    assert info["tasks_progress"] == "1/2 phases"
    assert radar.classify(info, []) == "gate"


def test_radar_staging_wins_over_gate(load, task_dir):
    radar = load("skills/fleet-orchestrator/scripts/fleet-radar.py")
    info = radar.parse_state_file(str(task_dir / "STATE.md"))
    prs = [{"state": "MERGED", "baseRefName": "staging"}]
    assert radar.classify(info, prs) == "staging"


def test_sweep_collects_only_pending(load, task_dir):
    sweep = load("skills/process-improver/scripts/learnings-sweep.py")
    found = sweep.scan_state_file("repo", str(task_dir / "STATE.md"))
    texts = [f["text"] for f in found]
    assert len(found) == 2
    assert any("no feature flags" in t for t in texts)
    assert any("port 5432" in t for t in texts)
    blockers = sweep.scan_tasks_file("repo", str(task_dir / "tasks.md"))
    assert [b["text"] for b in blockers] == ["Sandbox keys expire after 24h; regenerate before integration tests"]


@pytest.mark.parametrize("item,ignored", [
    ("none", True),
    ("`[Pending]` none so far", True),
    ("No blockers yet.", True),
    ("[Consolidated] something learned", True),
    ("[No action] one-off flake", True),
    ("`[Pending]` npm ci fails without --legacy-peer-deps", False),
])
def test_sweep_ignores_placeholders(load, item, ignored):
    sweep = load("skills/process-improver/scripts/learnings-sweep.py")
    assert sweep.is_ignored_item(item) is ignored
