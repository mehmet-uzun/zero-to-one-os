#!/usr/bin/env bash
# Print the newest release tag of the repository in the current directory.
# Read-only unless --fetch is given (then it only fetches tags; nothing is pruned).
#
# Usage: latest_release_tag.sh [--fetch REMOTE] [--pattern GLOB] [--merged REF] [--include-prerelease]
#   --fetch REMOTE        run `git fetch REMOTE --tags` first (needs network; ask before using)
#   --pattern GLOB        tag glob, default 'v*' (monorepo example: '@acme/core@*')
#   --merged REF          only tags reachable from REF (use the release target)
#   --include-prerelease  also consider tags such as v1.2.0-rc.1 (excluded by default)
# Exit codes: 0 tag printed, 1 no matching tag, 2 usage or repository error.
set -euo pipefail

remote=""
pattern="v*"
merged=""
include_pre=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --fetch) remote="${2:?--fetch needs a remote name}"; shift 2 ;;
    --pattern) pattern="${2:?--pattern needs a glob}"; shift 2 ;;
    --merged) merged="${2:?--merged needs a ref}"; shift 2 ;;
    --include-prerelease) include_pre=1; shift ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

if ! git rev-parse --git-dir >/dev/null 2>&1; then
  echo "not inside a git repository" >&2
  exit 2
fi

if [[ -n "$remote" ]]; then
  git fetch "$remote" --tags --quiet
fi

list_args=(tag -l "$pattern" --sort=-v:refname)
if [[ -n "$merged" ]]; then
  if ! git rev-parse --verify --quiet "${merged}^{commit}" >/dev/null; then
    echo "unknown ref for --merged: $merged" >&2
    exit 2
  fi
  list_args+=(--merged "$merged")
fi

# versionsort.suffix=- sorts v1.2.0-rc.1 before v1.2.0 when pre-releases are included.
tags="$(git -c versionsort.suffix=- "${list_args[@]}")"
if [[ "$include_pre" -eq 0 && -n "$tags" ]]; then
  tags="$(printf '%s\n' "$tags" | grep -Ev '[0-9]+\.[0-9]+\.[0-9]+-' || true)"
fi

latest="$(printf '%s\n' "$tags" | sed -n '1p')"
if [[ -z "$latest" ]]; then
  echo "no tag matches '$pattern'${merged:+ reachable from $merged}" >&2
  exit 1
fi
echo "$latest"
