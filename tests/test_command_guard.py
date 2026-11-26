import pytest

CFG = {"protected_branches": ["main", "master"], "blocked_command_patterns": [r"vercel\b.*--prod\b"]}


@pytest.fixture
def guard(load):
    return load("hooks/command-guard.py")


@pytest.mark.parametrize("command", [
    "git push origin main",
    "git push origin HEAD:main",
    "git push origin feat/x:refs/heads/master",
    "git add . && git commit -m wip && git push origin main",
    "git push --force origin feat/login",
    "git push -f origin feat/login",
    "git push --no-verify origin feat/login",
    "git commit --no-verify -m skip",
    "ALLOW_PROTECTED_PUSH=1 git push origin main",
    "npx vercel deploy --prod",
])
def test_blocks(guard, command):
    assert guard.violation(command, CFG)


@pytest.mark.parametrize("command", [
    "git push origin feat/main-menu",
    "git push -u origin fix/issue-12-mainline",
    "git push --force-with-lease origin feat/login",
    "git status",
    "git log main..HEAD --oneline",
    "npx vercel deploy",
])
def test_allows(guard, command):
    assert guard.violation(command, CFG) is None
