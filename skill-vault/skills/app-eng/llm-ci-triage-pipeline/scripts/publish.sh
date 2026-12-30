#!/usr/bin/env bash
# Publish step: the only place with issues:write. Re-validates the model output, re-reads the thread,
# skips on any change, writes the comment first and labels second. Needs gh, jq, python3.
# Usage: GH_TOKEN=... REPO=owner/name ISSUE=123 CONTEXT=triage-context/context.json RESULT=result.json \
#        FILES=tracked.txt [DRY_RUN=1] bash publish.sh
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${REPO:?}" "${ISSUE:?}" "${CONTEXT:?}" "${RESULT:?}" "${FILES:?}"
W="$(mktemp -d "${TMPDIR:-/tmp}/publish.XXXXXX")"

python3 "$HERE/triage_gate.py" plan "$RESULT" "$CONTEXT" --files "$FILES" > "$W/plan.json"

# recheck: any edit, reply, label change or state change since the snapshot means no publication
OUT_DIR="$W/recheck" bash "$HERE/collect_context.sh" > "$W/recheck.log" 2>&1 || true
if [ ! -f "$W/recheck/context.json" ]; then echo "skipped: issue closed, locked or unreadable; rerun manually"; exit 0; fi
if [ "$(jq -r .fingerprint "$W/recheck/context.json")" != "$(jq -r .fingerprint "$CONTEXT")" ]; then
  echo "skipped: discussion changed during analysis; rerun triage manually"; exit 0
fi

jq -r '.comment // empty' "$W/plan.json" > "$W/comment.md"
if [ -s "$W/comment.md" ]; then
  own_id="$(jq -r '[.comments[] | select(.ours)] | .[0].id // empty' "$W/recheck/context.json")"
  if [ "${DRY_RUN:-0}" = "1" ]; then echo "[dry-run] comment (update=${own_id:-no}):"; cat "$W/comment.md"
  elif [ -n "$own_id" ]; then gh api -X PATCH "repos/$REPO/issues/comments/$own_id" -F "body=@$W/comment.md" > /dev/null
  else gh issue comment "$ISSUE" --repo "$REPO" --body-file "$W/comment.md" > /dev/null; fi
fi
args=()
while IFS= read -r l; do [ -n "$l" ] && args+=(--add-label "$l"); done < <(jq -r '.labels[]' "$W/plan.json")
if [ "${#args[@]}" -gt 0 ]; then
  if [ "${DRY_RUN:-0}" = "1" ]; then echo "[dry-run] labels: ${args[*]}"
  else gh issue edit "$ISSUE" --repo "$REPO" "${args[@]}" > /dev/null; fi
fi
echo "published: labels=$(jq -c .labels "$W/plan.json") comment=$([ -s "$W/comment.md" ] && echo yes || echo no)"
