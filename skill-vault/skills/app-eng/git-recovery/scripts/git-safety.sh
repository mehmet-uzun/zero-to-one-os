#!/usr/bin/env bash
# git-safety.sh: inspect, back up and compare git state around a recovery.
#
#   git-safety.sh state [N]            read-only summary: branch, HEAD, upstream, operation
#                                      in progress, changed and untracked files, stashes, last N commits
#   git-safety.sh backup [label]       backup branch at HEAD plus a stash-like snapshot of tracked
#                                      changes under refs/backup/ (working tree is not touched)
#   git-safety.sh compare BEFORE [AFTER]
#                                      read-only: commits only on each side, patch-equal marks,
#                                      tree diff stat, range-diff when both sides have commits
#   git-safety.sh find-lost [N]        read-only: last N HEAD reflog entries and unreachable
#                                      commits (lost work, dropped stashes), newest first
#
# Only `backup` writes, and it only creates new refs. Exit codes: 0 ok, 1 usage or git error.
set -euo pipefail

die() { printf 'error: %s\n' "$*" >&2; exit 1; }
usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"; exit "${1:-1}"; }

has_head() { git rev-parse --verify -q HEAD >/dev/null; }

current_branch() { git symbolic-ref --short -q HEAD || echo "(detached)"; }

operation_in_progress() {
  local ops="" p
  for p in rebase-merge rebase-apply; do
    [ -e "$(git rev-parse --git-path "$p")" ] && ops="$ops rebase"
  done
  [ -e "$(git rev-parse --git-path MERGE_HEAD)" ] && ops="$ops merge"
  [ -e "$(git rev-parse --git-path CHERRY_PICK_HEAD)" ] && ops="$ops cherry-pick"
  [ -e "$(git rev-parse --git-path REVERT_HEAD)" ] && ops="$ops revert"
  [ -e "$(git rev-parse --git-path BISECT_LOG)" ] && ops="$ops bisect"
  [ -d "$(git rev-parse --git-path sequencer)" ] && ops="$ops sequence(cherry-pick/revert)"
  printf '%s' "${ops# }"
}

cmd_state() {
  local n="${1:-15}" branch upstream counts tracked untracked stashes op
  branch=$(current_branch)
  echo "branch:     $branch"
  if has_head; then
    echo "HEAD:       $(git rev-parse --short HEAD) $(git log -1 --format=%s)"
  else
    echo "HEAD:       (no commits yet)"
  fi
  if upstream=$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null); then
    counts=$(git rev-list --left-right --count "$upstream...HEAD")
    echo "upstream:   $upstream (behind ${counts%%[[:space:]]*}, ahead ${counts##*[[:space:]]})"
  else
    echo "upstream:   (none)"
  fi
  op=$(operation_in_progress)
  echo "in progress: ${op:-none}"
  tracked=$(git status --porcelain=v1 | grep -vc '^??' || true)
  untracked=$(git status --porcelain=v1 | grep -c '^??' || true)
  echo "changed tracked files: $tracked   untracked files: $untracked"
  stashes=$(git stash list | wc -l | tr -d ' ')
  echo "stashes:    $stashes"
  if has_head; then
    echo "last $n commits:"
    git log --oneline --decorate -n "$n" | sed 's/^/  /'
  fi
}

cmd_backup() {
  local label="${1:-}" stamp branch name i=1 j=1 wip wipref
  has_head || die "no commits yet; nothing to back up"
  stamp=$(date +%Y%m%d-%H%M%S)
  branch=$(current_branch | tr '/ ()' '----' | sed 's/^-*//; s/-*$//')
  label=$(printf '%s' "$label" | tr -c 'A-Za-z0-9._-' '-' | sed 's/^-*//; s/-*$//')
  name="backup/${branch:-detached}-${label:-$stamp}"
  while git show-ref --verify -q "refs/heads/$name"; do
    i=$((i + 1)); name="backup/${branch:-detached}-${label:-$stamp}-$i"
  done
  git check-ref-format "refs/heads/$name" || die "invalid backup name: $name"
  git branch "$name" HEAD
  echo "backup branch: $name -> $(git rev-parse --short HEAD)"
  if [ -n "$(git status --porcelain=v1 --untracked-files=no)" ]; then
    wip=$(git stash create "backup before recovery $stamp")
    if [ -n "$wip" ]; then
      wipref="refs/backup/wip-$stamp"
      while git show-ref --verify -q "$wipref"; do
        j=$((j + 1)); wipref="refs/backup/wip-$stamp-$j"
      done
      git update-ref "$wipref" "$wip" ""   # empty old value: create only, never overwrite
      echo "tracked changes: $wipref -> $(git rev-parse --short "$wip")"
      echo "  restore them later with: git stash apply $wipref"
    fi
  fi
  if git status --porcelain=v1 | grep -q '^??'; then
    echo "warning: untracked files are NOT in the backup; copy them aside if they matter:"
    git status --porcelain=v1 | grep '^??' | sed 's/^?? /  /' | head -n 20 || true
  fi
  echo "undo a later step with: git reset --keep $name   (or inspect: git switch $name)"
  echo "delete the backup only after the user confirms: git branch -d $name"
}

cmd_compare() {
  [ $# -ge 1 ] || usage
  local before="$1" after="${2:-HEAD}" counts
  git rev-parse --verify -q "$before^{commit}" >/dev/null || die "unknown ref: $before"
  git rev-parse --verify -q "$after^{commit}" >/dev/null || die "unknown ref: $after"
  echo "before: $before = $(git rev-parse --short "$before")   after: $after = $(git rev-parse --short "$after")"
  if git merge-base "$before" "$after" >/dev/null 2>&1; then
    echo "merge-base: $(git rev-parse --short "$(git merge-base "$before" "$after")")"
  else
    echo "merge-base: none (unrelated histories)"
  fi
  counts=$(git rev-list --left-right --count "$before...$after")
  echo "only in before: ${counts%%[[:space:]]*}   only in after: ${counts##*[[:space:]]}"
  echo "commits (< only in before, > only in after, = same patch on both sides):"
  git log --oneline --left-right --cherry-mark "$before...$after" | sed 's/^/  /'
  echo "tree difference (before -> after):"
  if git diff --quiet "$before" "$after"; then
    echo "  none: trees are identical"
  else
    git diff --stat "$before" "$after" | sed 's/^/  /'
  fi
  if [ "${counts%%[[:space:]]*}" != 0 ] && [ "${counts##*[[:space:]]}" != 0 ]; then
    echo "range-diff (commit series before vs after):"
    git range-diff "$before...$after" 2>/dev/null | head -n 200 | sed 's/^/  /' || true
  fi
}

cmd_find_lost() {
  local n="${1:-30}" c
  if has_head; then
    echo "HEAD reflog (last $n):"
    git reflog -n "$n" --format='%h %gd %gs  (%cr)' | sed 's/^/  /'
  fi
  echo "unreachable commits (newest first; 'stash?' marks stash-like commits):"
  git fsck --unreachable --no-reflogs --no-progress 2>/dev/null \
    | awk '$2 == "commit" {print $3}' \
    | while read -r c; do
        git log -1 --format='%ct %h %ci %P|%s' "$c"
      done \
    | sort -rn | head -n "$n" \
    | while IFS='|' read -r meta subject; do
        set -- $meta
        tag=""
        if [ $# -ge 7 ] && printf '%s' "$subject" | grep -Eq '^(WIP on|On) '; then
          tag=" stash?"
        elif printf '%s' "$subject" | grep -Eq '^(index on|untracked files on) '; then
          tag=" stash-part"
        fi
        printf '  %s %s %s %s%s  %s\n' "$2" "$3" "$4" "$5" "$tag" "$subject"
      done || true
  echo "keep one with: git branch rescue/<name> <sha>   (stash: git stash apply <sha>)"
}

cmd="${1:-}"
[ -n "$cmd" ] || usage
shift
case "$cmd" in
  -h|--help|help) usage 0 ;;
esac
git rev-parse --git-dir >/dev/null 2>&1 || die "not inside a git repository"
case "$cmd" in
  state) cmd_state "$@" ;;
  backup) cmd_backup "$@" ;;
  compare) cmd_compare "$@" ;;
  find-lost) cmd_find_lost "$@" ;;
  *) die "unknown command: $cmd (use state, backup, compare or find-lost)" ;;
esac
