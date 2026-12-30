#!/usr/bin/env bash
# tree-fingerprint.sh: print a content fingerprint of the working tree (a git tree hash).
#
# Stages the whole working tree into a temporary index (tracked files plus
# untracked files that are not ignored) and prints `git write-tree` of it.
# Use it to tie a green test run to the exact content it ran on:
#   - committing identical content does not change the fingerprint;
#   - a new untracked source file or any edit does;
#   - rebase, amend or squash that keep the content do not.
# Compare two fingerprints with: git diff --stat <old-tree> <new-tree>
#
# The real index is never touched. Run standalone, blobs of untracked,
# non-ignored files are written to the object store as unreachable objects
# (like `git stash -u`) and are removed by git gc.
# With TREE_FP_OBJECT_DIR=<existing dir> new objects go to that private
# directory instead, with the repository's object store as an alternate: the
# fingerprint then works under a read-only .git (sandbox). The caller owns
# the directory's lifetime, because a later `git diff <tree> <tree>` needs it.
# Exit 1 outside a git repository, without commits, or when a write fails (one
# stderr line names the cause); a partial hash is never printed. Exit 130 on
# INT or TERM.
#
# Usage: bash tree-fingerprint.sh            (run from inside the work tree)
#        TREE_FP_OBJECT_DIR=/path/to/dir bash tree-fingerprint.sh
set -euo pipefail

TOP=$(git rev-parse --show-toplevel 2>/dev/null) || exit 1
git -C "$TOP" rev-parse --verify --quiet HEAD >/dev/null || exit 1
# Resolve the real index before GIT_INDEX_FILE is exported; afterwards
# --git-path index would point at the temporary file.
REAL_INDEX=$(git -C "$TOP" rev-parse --git-path index 2>/dev/null || true)
case "$REAL_INDEX" in
  ""|/*) ;;
  *) REAL_INDEX="$TOP/$REAL_INDEX" ;;
esac
# Same for the object store: resolve it before GIT_OBJECT_DIRECTORY is exported.
REAL_OBJECTS=$(git -C "$TOP" rev-parse --git-path objects 2>/dev/null || true)
case "$REAL_OBJECTS" in
  ""|/*) ;;
  *) REAL_OBJECTS="$TOP/$REAL_OBJECTS" ;;
esac
OBJ_DIR="${TREE_FP_OBJECT_DIR:-}"
if [ -n "$OBJ_DIR" ] && [ ! -d "$OBJ_DIR" ]; then
  echo "tree-fingerprint: private object directory $OBJ_DIR does not exist" >&2
  exit 1
fi
TMPIDX=$(mktemp "${TMPDIR:-/tmp}/tree-fingerprint-XXXXXX" 2>/dev/null) || {
  echo "tree-fingerprint: cannot create a temp index under ${TMPDIR:-/tmp}; set TMPDIR to a writable directory" >&2
  exit 1
}
trap 'rm -f "$TMPIDX"' EXIT
trap 'exit 130' INT TERM
export GIT_INDEX_FILE="$TMPIDX"
if [ -n "$OBJ_DIR" ]; then
  export GIT_OBJECT_DIRECTORY="$OBJ_DIR"
  export GIT_ALTERNATE_OBJECT_DIRECTORIES="$REAL_OBJECTS${GIT_ALTERNATE_OBJECT_DIRECTORIES:+:$GIT_ALTERNATE_OBJECT_DIRECTORIES}"
fi

# Seed from a copy of the real index so unchanged files keep their stat cache
# (much faster than re-hashing everything). Keep the original mtime: git's
# racy-index protection re-hashes entries not older than the index file, and a
# fresh mtime would hide a same-second, same-size edit. If the mtime cannot be
# kept, seed from HEAD instead, which re-hashes every file.
if [ -n "$REAL_INDEX" ] && [ -f "$REAL_INDEX" ] && cp "$REAL_INDEX" "$TMPIDX" 2>/dev/null \
   && touch -r "$REAL_INDEX" "$TMPIDX" 2>/dev/null; then
  :
else
  rm -f "$TMPIDX"
  git -C "$TOP" read-tree HEAD
fi
if ! ERR=$(git -C "$TOP" add -A 2>&1 >/dev/null); then
  echo "tree-fingerprint: cannot stage the working tree: $(printf '%s' "$ERR" | head -1)" >&2
  exit 1
fi
if ! TREE=$(git -C "$TOP" write-tree 2>&1) || ! printf '%s' "$TREE" | grep -Eqx '[0-9a-f]{40}|[0-9a-f]{64}'; then
  echo "tree-fingerprint: cannot write the tree: $(printf '%s' "$TREE" | head -1)" >&2
  exit 1
fi
printf '%s\n' "$TREE"
