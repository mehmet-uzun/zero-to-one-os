#!/usr/bin/env bash
# Scope an AI-slop sweep to the branch diff. Read-only: prints the merge base, the changed
# files with line counts and a size verdict; changes nothing.
# Usage: diff-scope.sh [base-ref]      (default: origin/HEAD, origin/main, origin/master, main, master)
# Exit: 0 ok, 2 not a git repo or no base found, 3 nothing changed.
set -u
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "not a git repository: run the sweep on the files you name, no branch scope is possible" >&2
  exit 2
fi
base="${1:-}"
if [ -z "$base" ]; then
  for cand in origin/HEAD origin/main origin/master main master; do
    if git rev-parse --verify --quiet "$cand" >/dev/null; then base="$cand"; break; fi
  done
fi
if [ -z "$base" ] || ! git rev-parse --verify --quiet "$base" >/dev/null; then
  echo "no base ref found: pass one, for example: diff-scope.sh origin/main" >&2
  exit 2
fi
mb="$(git merge-base "$base" HEAD 2>/dev/null)" || { echo "no merge base between $base and HEAD" >&2; exit 2; }
echo "base:       $base"
echo "merge base: $mb"
echo "branch:     $(git rev-parse --abbrev-ref HEAD)"
# Committed branch changes plus uncommitted work (tracked files), against the merge base.
stat="$(git diff --numstat "$mb" -- 2>/dev/null)"
if [ -z "$stat" ]; then
  echo "nothing changed against the merge base: nothing to sweep"
  exit 3
fi
echo
echo "added  removed  file"
printf '%s\n' "$stat" | awk -F'\t' '{printf "%-6s %-7s %s\n", $1, $2, $3}'
total="$(printf '%s\n' "$stat" | awk -F'\t' '{ if ($1 != "-") a+=$1; if ($2 != "-") d+=$2 } END { print a+d }')"
files="$(printf '%s\n' "$stat" | wc -l | tr -d ' ')"
echo
echo "files: $files   changed lines (added + removed): $total"
untracked="$(git ls-files --others --exclude-standard | wc -l | tr -d ' ')"
[ "$untracked" -gt 0 ] && echo "note: $untracked untracked file(s) are not in this diff; add or name them if they belong to the sweep"
if [ "$total" -gt 2000 ]; then
  echo "verdict: LARGE (> 2000 changed lines): narrow by directory or commit before sweeping"
else
  echo "verdict: ok to sweep"
fi
