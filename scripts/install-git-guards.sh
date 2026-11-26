#!/usr/bin/env bash
# Installs a git pre-push hook that rejects pushes to protected branches.
# It works for every agent runtime (and for humans), because git runs it, not the agent.
# A human can override a single push with ALLOW_PROTECTED_PUSH=1 git push ...
#
# Usage: install-git-guards.sh <repo-path> [branch ...]   (default branches: main master)

set -euo pipefail

REPO="${1:?usage: install-git-guards.sh <repo-path> [branch ...]}"
shift || true
BRANCHES="${*:-main master}"

HOOKS_DIR="$(git -C "${REPO}" rev-parse --git-path hooks)"
case "${HOOKS_DIR}" in /*) ;; *) HOOKS_DIR="${REPO}/${HOOKS_DIR}" ;; esac
HOOK="${HOOKS_DIR}/pre-push"

if [[ -e "${HOOK}" ]] && ! grep -q "agentic-toolkit-guard" "${HOOK}"; then
  echo "A pre-push hook already exists at ${HOOK}; not overwriting it." >&2
  echo "Add the protected-branch check to it by hand." >&2
  exit 1
fi

mkdir -p "${HOOKS_DIR}"
cat > "${HOOK}" <<EOF
#!/usr/bin/env bash
# agentic-toolkit-guard: reject pushes to protected branches.
PROTECTED="${BRANCHES}"
[[ "\${ALLOW_PROTECTED_PUSH:-}" == "1" ]] && exit 0
while read -r local_ref local_sha remote_ref remote_sha; do
  for branch in \${PROTECTED}; do
    if [[ "\${remote_ref}" == "refs/heads/\${branch}" ]]; then
      echo "Push to '\${branch}' rejected: protected branches change through a reviewed PR." >&2
      echo "If you are a human and this is intended: ALLOW_PROTECTED_PUSH=1 git push ..." >&2
      exit 1
    fi
  done
done
exit 0
EOF
chmod +x "${HOOK}"
echo "Installed ${HOOK} (protected: ${BRANCHES})"
