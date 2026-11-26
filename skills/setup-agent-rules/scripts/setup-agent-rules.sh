#!/usr/bin/env bash
# ==============================================================================
# setup-agent-rules.sh
# Unifies agent memory and rules across Orca, Codex, Claude Code, Antigravity, and OpenCode.
#
# Usage:
#   setup-agent-rules.sh [target-dir] [options]
#
# Options:
#   --gitignore      Add AGENTS.md and CLAUDE.md to .gitignore instead of .git/info/exclude
#   --versioned      Do not exclude AGENTS.md and CLAUDE.md from git (commit them)
#   --force          Overwrite CLAUDE.md if it already has content
#   --dry-run        Print actions without modifying files
#   --help           Show this help message
# ==============================================================================

set -euo pipefail

TARGET_DIR="${PWD}"
EXCLUDE_MODE="local" # "local" (.git/info/exclude), "gitignore" (.gitignore), or "versioned"
FORCE=false
DRY_RUN=false

# Parse arguments
while [[ $# -gt 0 ]]; do
  case "$1" in
    --gitignore)
      EXCLUDE_MODE="gitignore"
      shift
      ;;
    --versioned)
      EXCLUDE_MODE="versioned"
      shift
      ;;
    --force)
      FORCE=true
      shift
      ;;
    --dry-run)
      DRY_RUN=true
      shift
      ;;
    -h|--help)
      echo "Usage: $(basename "$0") [target-dir] [options]"
      echo ""
      echo "Options:"
      echo "  --gitignore    Add files to .gitignore instead of .git/info/exclude"
      echo "  --versioned    Keep files versioned in git (do not exclude)"
      echo "  --force        Overwrite files without prompt"
      echo "  --dry-run      Show planned actions without modifying files"
      echo "  -h, --help     Show this message"
      exit 0
      ;;
    -*)
      echo "Error: Unknown option $1" >&2
      exit 1
      ;;
    *)
      TARGET_DIR="$1"
      shift
      ;;
  esac
done

TARGET_DIR="$(cd "${TARGET_DIR}" && pwd)"

echo "=== Setup Agent Rules ==="
echo "Target directory: ${TARGET_DIR}"
echo "Git exclude mode: ${EXCLUDE_MODE}"
echo ""

AGENTS_FILE="${TARGET_DIR}/AGENTS.md"
CLAUDE_ROOT_FILE="${TARGET_DIR}/CLAUDE.md"
CLAUDE_DIR_FILE="${TARGET_DIR}/.claude/CLAUDE.md"

# 1. Ensure AGENTS.md exists
if [[ -f "${AGENTS_FILE}" ]]; then
  echo "- Found existing AGENTS.md (keeping as source of truth)"
else
  # Check legacy instruction sources
  SOURCE_CANDIDATE=""
  if [[ -f "${CLAUDE_ROOT_FILE}" && "$(cat "${CLAUDE_ROOT_FILE}" | tr -d '[:space:]')" != "@AGENTS.md" ]]; then
    SOURCE_CANDIDATE="${CLAUDE_ROOT_FILE}"
  elif [[ -f "${CLAUDE_DIR_FILE}" && "$(cat "${CLAUDE_DIR_FILE}" | tr -d '[:space:]')" != "@AGENTS.md" ]]; then
    SOURCE_CANDIDATE="${CLAUDE_DIR_FILE}"
  elif [[ -f "${TARGET_DIR}/.agents/rules/repo-rules.md" ]]; then
    SOURCE_CANDIDATE="${TARGET_DIR}/.agents/rules/repo-rules.md"
  elif [[ -f "${TARGET_DIR}/.github/copilot-instructions.md" ]]; then
    SOURCE_CANDIDATE="${TARGET_DIR}/.github/copilot-instructions.md"
  fi

  if [[ -n "${SOURCE_CANDIDATE}" ]]; then
    echo "- Seeding AGENTS.md from existing rules: ${SOURCE_CANDIDATE}"
    if [[ "${DRY_RUN}" = false ]]; then
      # Strip yaml frontmatter if copying from repo-rules.md
      awk 'BEGIN{skip=0} /^---$/{if(NR==1){skip=1; next} else if(skip==1){skip=0; next}} skip==0{print}' "${SOURCE_CANDIDATE}" > "${AGENTS_FILE}"
    fi
  else
    echo "- Creating standard template for AGENTS.md"
    PROJECT_NAME="$(basename "${TARGET_DIR}")"
    TODAY="$(date +%d/%m/%Y)"
    if [[ "${DRY_RUN}" = false ]]; then
      cat <<EOF > "${AGENTS_FILE}"
# Project Guidelines - ${PROJECT_NAME}

## General principles
- All code and comments in **English**.
- Principles: DRY, KISS, YAGNI, single responsibility, decoupling.
- When in doubt, ask — do not assume or guess.

## Environment and execution
- The AI environment is **local only**: remote deploys are done by a human.
- Always validate user input and keep things secure by default.
- Never expose secrets or sensitive data in tracked files.

## Tests and quality
- Add or update tests whenever business rules change.
- Prefer resilient tests that check behavior and expected outputs.

---
**Documentation updated on: ${TODAY}**
EOF
    fi
  fi
fi

# 2. Setup root CLAUDE.md
if [[ -f "${CLAUDE_ROOT_FILE}" ]]; then
  CURRENT_CONTENT="$(cat "${CLAUDE_ROOT_FILE}" | tr -d '[:space:]')"
  if [[ "${CURRENT_CONTENT}" == "@AGENTS.md" ]]; then
    echo "- Root CLAUDE.md already points to @AGENTS.md"
  else
    echo "- Updating root CLAUDE.md to reference @AGENTS.md"
    if [[ "${DRY_RUN}" = false ]]; then
      echo "@AGENTS.md" > "${CLAUDE_ROOT_FILE}"
    fi
  fi
else
  echo "- Creating root CLAUDE.md referencing @AGENTS.md"
  if [[ "${DRY_RUN}" = false ]]; then
    echo "@AGENTS.md" > "${CLAUDE_ROOT_FILE}"
  fi
fi

# 3. Setup .claude/CLAUDE.md if .claude directory exists
if [[ -d "${TARGET_DIR}/.claude" ]]; then
  if [[ -f "${CLAUDE_DIR_FILE}" ]]; then
    CURRENT_CONTENT="$(cat "${CLAUDE_DIR_FILE}" | tr -d '[:space:]')"
    if [[ "${CURRENT_CONTENT}" == "@AGENTS.md" ]]; then
      echo "- .claude/CLAUDE.md already points to @AGENTS.md"
    else
      echo "- Updating .claude/CLAUDE.md to reference @AGENTS.md"
      if [[ "${DRY_RUN}" = false ]]; then
        echo "@AGENTS.md" > "${CLAUDE_DIR_FILE}"
      fi
    fi
  else
    echo "- Creating .claude/CLAUDE.md referencing @AGENTS.md"
    if [[ "${DRY_RUN}" = false ]]; then
      echo "@AGENTS.md" > "${CLAUDE_DIR_FILE}"
    fi
  fi
fi

# 4. Handle Git exclusion
if [[ -d "${TARGET_DIR}/.git" ]]; then
  case "${EXCLUDE_MODE}" in
    local)
      EXCLUDE_FILE="${TARGET_DIR}/.git/info/exclude"
      mkdir -p "$(dirname "${EXCLUDE_FILE}")"
      touch "${EXCLUDE_FILE}"

      for pattern in "AGENTS.md" "CLAUDE.md"; do
        if grep -qxF "${pattern}" "${EXCLUDE_FILE}"; then
          echo "- ${pattern} is already in .git/info/exclude"
        else
          echo "- Adding ${pattern} to .git/info/exclude (local only, not versioned)"
          if [[ "${DRY_RUN}" = false ]]; then
            echo "${pattern}" >> "${EXCLUDE_FILE}"
          fi
        fi
      done
      ;;

    gitignore)
      GITIGNORE_FILE="${TARGET_DIR}/.gitignore"
      touch "${GITIGNORE_FILE}"

      for pattern in "AGENTS.md" "CLAUDE.md"; do
        if grep -qxF "${pattern}" "${GITIGNORE_FILE}"; then
          echo "- ${pattern} is already in .gitignore"
        else
          echo "- Adding ${pattern} to .gitignore (repository-wide ignore)"
          if [[ "${DRY_RUN}" = false ]]; then
            echo "${pattern}" >> "${GITIGNORE_FILE}"
          fi
        fi
      done
      ;;

    versioned)
      echo "- Kept AGENTS.md and CLAUDE.md versioned in git (no exclusions added)"
      ;;
  esac
else
  echo "- Target is not a git repository root. Skipping git ignore configuration."
fi

echo ""
echo "=== Setup finished ==="
echo "Orca, Codex, Claude Code, Antigravity and OpenCode now share AGENTS.md as the single source."
