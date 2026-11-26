import subprocess

from conftest import ROOT


def _run_hook(hook, remote_ref, env=None):
    line = f"refs/heads/x 1111 {remote_ref} 0000\n"
    return subprocess.run(["bash", str(hook)], input=line, text=True, capture_output=True, env=env)


def test_pre_push_rejects_protected_branch(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["bash", str(ROOT / "scripts/install-git-guards.sh"), str(tmp_path), "main"], check=True, capture_output=True)
    hook = tmp_path / ".git" / "hooks" / "pre-push"
    assert _run_hook(hook, "refs/heads/main").returncode == 1
    assert _run_hook(hook, "refs/heads/feat/main-menu").returncode == 0
    assert _run_hook(hook, "refs/heads/main", env={"ALLOW_PROTECTED_PUSH": "1", "PATH": "/usr/bin:/bin"}).returncode == 0


def test_git_activity_author_parsing(load):
    ga = load("skills/daily-report/scripts/git-activity.py")
    assert ga.parse_authors(None) == ["dev@example.com"]
    assert ga.parse_authors(["a@x.com,b@x.com"]) == ["a@x.com", "b@x.com"]
    assert ga.parse_authors(["all"]) == []
