#!/usr/bin/env bash
# Find which test file creates an unwanted file, directory or other on-disk state.
# Runs the given test command once per matching test file, in sorted order, and
# stops at the first file after which the watched path exists.
#
# Usage:
#   find-polluter.sh <path-to-watch> <test-file-glob> <test-command> [args...]
#
#   <path-to-watch>   file or directory that should NOT appear (e.g. .git, tmp/cache.db)
#   <test-file-glob>  find-style path glob, relative to the current directory
#                     (e.g. 'src/**/*.test.ts', 'tests/**/test_*.py')
#   <test-command>    the project's own command for running ONE test file.
#                     A literal {} argument is replaced by the test file path;
#                     without {}, the path is appended as the last argument.
#
# Examples:
#   find-polluter.sh .git 'src/**/*.test.ts' npx vitest run {}
#   find-polluter.sh tmp/leftover.db 'tests/**/test_*.py' python3 -m pytest -q {}
#   find-polluter.sh build/stale 'spec/**/*_spec.rb' bundle exec rspec
#
# Exit codes: 0 no polluter found, 1 polluter found, 2 usage or precondition error.
# The script never deletes anything; it only runs the test command and checks the path.

set -uo pipefail

if [ $# -lt 3 ]; then
  sed -n '2,22p' "$0" | sed 's/^# \{0,1\}//'
  exit 2
fi

WATCH="$1"
PATTERN="${2#./}"
shift 2
CMD=("$@")

if [ -e "$WATCH" ]; then
  echo "Precondition failed: '$WATCH' already exists before any test ran."
  echo "Move it out of the way (inspect it first), then rerun."
  exit 2
fi

# find -path cannot match '**/' against zero directory levels, so also try the
# pattern with '**/' collapsed to cover files directly under the base directory.
COLLAPSED="${PATTERN//\*\*\//}"
TEST_FILES=()
while IFS= read -r f; do
  [ -n "$f" ] && TEST_FILES+=("$f")
done < <(find . -type f \( -path "./$PATTERN" -o -path "./$COLLAPSED" \) -not -path '*/node_modules/*' -not -path '*/.git/*' | sort -u)

TOTAL=${#TEST_FILES[@]}
echo "Watching for: $WATCH"
echo "Test glob:    $PATTERN ($TOTAL files)"
echo "Command:      ${CMD[*]}"
echo ""

if [ "$TOTAL" -eq 0 ]; then
  echo "No test files matched. Check the glob (it is matched relative to $(pwd))."
  exit 2
fi

COUNT=0
for TEST_FILE in "${TEST_FILES[@]}"; do
  COUNT=$((COUNT + 1))
  RUN=()
  REPLACED=0
  for arg in "${CMD[@]}"; do
    if [ "$arg" = "{}" ]; then
      RUN+=("$TEST_FILE")
      REPLACED=1
    else
      RUN+=("$arg")
    fi
  done
  [ "$REPLACED" -eq 0 ] && RUN+=("$TEST_FILE")

  echo "[$COUNT/$TOTAL] ${RUN[*]}"
  "${RUN[@]}" > /dev/null 2>&1 || true

  if [ -e "$WATCH" ]; then
    echo ""
    echo "FOUND POLLUTER"
    echo "  Test file: $TEST_FILE"
    echo "  Created:   $WATCH"
    ls -ld "$WATCH"
    echo ""
    echo "Next: run only this file (${RUN[*]}) and read its setup and teardown."
    exit 1
  fi
done

echo ""
echo "No polluter found: '$WATCH' did not appear after any single test file."
echo "If it only appears in a full run, the cause is an interaction between files (order or shared state)."
exit 0
