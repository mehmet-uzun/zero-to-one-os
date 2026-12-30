#!/usr/bin/env bash
# Collect the trusted context snapshot for one issue BEFORE any model runs.
# Needs: gh (read-only token in GH_TOKEN), jq, python3. Writes triage-context/context.json.
# Usage: GH_TOKEN=... REPO=owner/name ISSUE=123 [ALLOWED_AREAS="area:api,area:ui"] bash collect_context.sh
# Issue text is only ever read as data (jq --arg / files), never expanded by the shell.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${REPO:?set REPO=owner/name}" "${ISSUE:?set ISSUE=<number>}"
[[ "$ISSUE" =~ ^[1-9][0-9]*$ ]] || { echo "ISSUE must be a positive integer" >&2; exit 2; }
[[ "$REPO" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || { echo "bad REPO" >&2; exit 2; }
OUT="${OUT_DIR:-triage-context}"; mkdir -p "$OUT"; W="$(mktemp -d "${TMPDIR:-/tmp}/triage.XXXXXX")"   # scratch files; the CI runner or the OS temp cleaner removes them

gh api "repos/$REPO/issues/$ISSUE" > "$W/issue.json"
if jq -e '.pull_request != null' "$W/issue.json" >/dev/null; then echo "pull requests are not triage targets" >&2; exit 3; fi
if jq -e '.state != "open" or .locked == true' "$W/issue.json" >/dev/null; then echo "closed or locked: nothing to do" >&2; exit 0; fi

pages=$(jq '[((.comments // 0) / 100 | ceil), 1] | max' "$W/issue.json")
first=$(( pages > 1 ? pages - 1 : 1 ))                      # last two pages only: bounded read
: > "$W/comments.ndjson"
for p in $(seq "$first" "$pages"); do
  gh api "repos/$REPO/issues/$ISSUE/comments?per_page=100&page=$p" | jq -c '.[]' >> "$W/comments.ndjson"
done
jq -s '.' "$W/comments.ndjson" > "$W/comments.json"
gh api "repos/$REPO/labels?per_page=100" | jq '[.[].name]' > "$W/labels.json"
gh api "repos/$REPO/issues?state=all&sort=updated&direction=desc&per_page=100" > "$W/recent.json"

areas_json=$(jq -cn --arg a "${ALLOWED_AREAS:-}" '$a | split(",") | map(select(length > 0))')
MARKER='<!-- ci-issue-triage:v1 -->'
jq -n --arg repo "$REPO" --arg sha "${GITHUB_SHA:-unknown}" --arg marker "$MARKER" --argjson areas "$areas_json" \
  --slurpfile issue "$W/issue.json" --slurpfile comments "$W/comments.json" \
  --slurpfile labels "$W/labels.json" --slurpfile recent "$W/recent.json" '
  def clip($n): if . == null then "" elif length > $n then .[0:$n] + "\n[truncated]" else . end;
  def compact: {number, title: (.title | clip(300)), body: (.body | clip(1500)), state, labels: [.labels[].name]};
  ($issue[0]) as $i | ($comments[0]) as $c
  | {
    repository: $repo, sha: $sha,
    issue: {number: $i.number, title: ($i.title | clip(300)), body: ($i.body | clip(16000)),
            state: $i.state, labels: [$i.labels[].name], author: $i.user.login, updated_at: $i.updated_at},
    comments: ($c | .[-50:] | map({id, author: .user.login, association: .author_association,
               bot: (.user.type == "Bot"),
               ours: (.user.login == "github-actions[bot]" and .user.type == "Bot" and (.body | startswith($marker))),
               body: (.body | clip(1000))})),
    maintainer_engaged: ($c | any(.user.type != "Bot" and (.author_association | IN("OWNER","MEMBER","COLLABORATOR")))),
    truncated: {comments: (($i.comments // 0) > 100 or ($c | length) > 50),
                timeline: false,
                body: (($i.body // "" | length) > 16000),
                comment_bodies: ($c | any((.body // "" | length) > 1000))},
    available_labels: $labels[0], allowed_areas: $areas,
    related_issues: ($recent[0] | map(select(.number != $i.number and (.pull_request == null))) | .[0:30] | map(compact)),
    related_prs:    ($recent[0] | map(select(.number != $i.number and (.pull_request != null))) | .[0:30] | map(compact))
  }' > "$OUT/context.json"

# fingerprint of the discussion state; the publish job recomputes it and skips on any difference
jq -n --slurpfile issue "$W/issue.json" --slurpfile comments "$W/comments.json" '
  {title: $issue[0].title, body: $issue[0].body, state: $issue[0].state, locked: $issue[0].locked,
   updated_at: $issue[0].updated_at, labels: ([$issue[0].labels[].name] | sort),
   comments: ($comments[0] | map([.id, .updated_at, .body]))}' > "$W/thread.json"
FP="$(python3 "$HERE/triage_gate.py" fingerprint "$W/thread.json")"
jq --arg fp "$FP" '. + {fingerprint: $fp}' "$OUT/context.json" > "$W/ctx2.json" && mv "$W/ctx2.json" "$OUT/context.json"
echo "wrote $OUT/context.json (fingerprint $FP)"
