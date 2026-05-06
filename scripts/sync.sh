#!/usr/bin/env bash
set -euo pipefail

REMOTE="${REMOTE:-origin}"
BASE_BRANCH="${BASE_BRANCH:-main}"

usage() {
  cat <<USAGE
Usage:
  scripts/sync.sh status
  scripts/sync.sh pull
  scripts/sync.sh push
  scripts/sync.sh start-branch <branch-name>

Environment overrides:
  REMOTE=<remote>        default: origin
  BASE_BRANCH=<branch>   default: main
USAGE
}

repo_root() {
  git rev-parse --show-toplevel 2>/dev/null || {
    echo "Not inside a git repo" >&2
    exit 1
  }
}

require_clean_index() {
  if ! git diff --quiet || ! git diff --cached --quiet; then
    echo "Working tree has uncommitted changes. Commit/stash first." >&2
    exit 1
  fi
}

status_cmd() {
  git status -sb
  echo
  git remote -v
}

pull_cmd() {
  current_branch="$(git rev-parse --abbrev-ref HEAD)"
  if [[ "$current_branch" != "$BASE_BRANCH" ]]; then
    echo "Switch to '$BASE_BRANCH' before pulling shared baseline." >&2
    exit 1
  fi

  git fetch "$REMOTE" "$BASE_BRANCH"
  git pull --ff-only "$REMOTE" "$BASE_BRANCH"
}

push_cmd() {
  current_branch="$(git rev-parse --abbrev-ref HEAD)"
  git push -u "$REMOTE" "$current_branch"
}

start_branch_cmd() {
  local name="$1"
  if [[ -z "$name" ]]; then
    echo "Branch name is required" >&2
    usage
    exit 1
  fi

  require_clean_index

  git checkout "$BASE_BRANCH"
  git pull --ff-only "$REMOTE" "$BASE_BRANCH"
  git checkout -b "$name"
  echo "Created and switched to branch: $name"
}

main() {
  cd "$(repo_root)"

  cmd="${1:-}"
  case "$cmd" in
    status)
      status_cmd
      ;;
    pull)
      pull_cmd
      ;;
    push)
      push_cmd
      ;;
    start-branch)
      start_branch_cmd "${2:-}"
      ;;
    *)
      usage
      exit 1
      ;;
  esac
}

main "$@"
