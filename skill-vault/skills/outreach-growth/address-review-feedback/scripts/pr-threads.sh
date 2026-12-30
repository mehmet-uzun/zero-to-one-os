#!/usr/bin/env bash
# pr-threads.sh: list or count unresolved review threads on a GitHub pull request.
# Paginates until hasNextPage is false, so threads past the first 100 are never missed.
#
# Usage:
#   pr-threads.sh list  <pr-number> [owner/repo]   # unresolved threads, newest first, as JSON
#   pr-threads.sh count <pr-number> [owner/repo]   # "unresolved=<n> total=<n>"
#   pr-threads.sh bots  <pr-number> [owner/repo]   # unresolved threads opened by pinned bots only
#
# bots mode: set REVIEW_BOT_IDS to a comma-separated list of GitHub App actor database IDs
# (look one up with: gh api /users/<slug>%5Bbot%5D --jq .id). A thread is shown only if its
# opener is a Bot with a listed ID; each comment is checked again, so replies from anyone else
# (a PR author can reply on a bot's thread) are never printed, only counted in withheld_replies.
# IDs are pinned instead of logins because a login can be re-registered, an ID cannot.
#
# Requires: gh (authenticated) and jq. Read-only: it never posts, resolves or edits anything.
# Exit codes: 0 ok, 2 usage error, 3 missing tool, 4 API error.
set -euo pipefail

usage() {
  echo "usage: pr-threads.sh list|count|bots <pr-number> [owner/repo]" >&2
  exit 2
}

mode="${1:-}"
pr="${2:-}"
repo="${3:-}"

[[ "$mode" == "list" || "$mode" == "count" || "$mode" == "bots" ]] || usage
[[ "$pr" =~ ^[0-9]+$ ]] || usage

for tool in gh jq; do
  command -v "$tool" >/dev/null 2>&1 || { echo "pr-threads: '$tool' not found" >&2; exit 3; }
done

if [[ -z "$repo" ]]; then
  repo="$(gh repo view --json nameWithOwner -q .nameWithOwner)" || { echo "pr-threads: cannot detect repo; pass owner/repo" >&2; exit 4; }
fi
[[ "$repo" == */* ]] || usage
owner="${repo%%/*}"
name="${repo#*/}"

if [[ "$mode" == "bots" ]]; then
  ids="${REVIEW_BOT_IDS:-}"
  [[ "$ids" =~ ^[0-9]+(,[0-9]+)*$ ]] || { echo "pr-threads: set REVIEW_BOT_IDS to comma-separated numeric bot IDs" >&2; exit 2; }
  bot_query='query($owner: String!, $name: String!, $pr: Int!, $endCursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $pr) {
      reviewThreads(first: 100, after: $endCursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id isResolved isOutdated path line
          comments(first: 100) {
            nodes { body author { login __typename ... on Bot { databaseId } } }
          }
        }
      }
    }
  }
}'
  # Quoted heredoc: the jq program is literal, nothing is shell-expanded into it.
  read -r -d '' BOT_FILTER <<'JQ' || true
def known: .author as $a | $a != null and $a.__typename == "Bot" and ($ids | index($a.databaseId) != null);
.data.repository.pullRequest.reviewThreads.nodes[]
| select(.isResolved | not)
| select(.comments.nodes[0] | known)
| { id, path, line, outdated: .isOutdated,
    reviewer: .comments.nodes[0].author.login,
    comments: [.comments.nodes[] | select(known) | {author: .author.login, body}],
    withheld_replies: ([.comments.nodes[] | select(known | not)] | length) }
JQ
  raw="$(gh api graphql --paginate -f owner="$owner" -f name="$name" -F pr="$pr" -f query="$bot_query")" \
    || { echo "pr-threads: GraphQL request failed (rate limit? see references/pr-mode.md)" >&2; exit 4; }
  jq -c --argjson ids "[$ids]" "$BOT_FILTER" <<<"$raw"
  exit 0
fi

query='query($owner: String!, $name: String!, $pr: Int!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $pr) {
      reviewThreads(first: 100, after: $cursor) {
        totalCount
        pageInfo { hasNextPage endCursor }
        nodes {
          id
          isResolved
          isOutdated
          path
          line
          comments(last: 1) {
            nodes { databaseId author { login } updatedAt body }
          }
        }
      }
    }
  }
}'

all='[]'
total=0
cursor=''
while :; do
  args=(graphql -f query="$query" -f owner="$owner" -f name="$name" -F pr="$pr")
  [[ -n "$cursor" ]] && args+=(-f cursor="$cursor")
  page="$(gh api "${args[@]}")" || { echo "pr-threads: GraphQL request failed (rate limit? see references/pr-mode.md)" >&2; exit 4; }

  threads="$(jq -c '.data.repository.pullRequest.reviewThreads' <<<"$page")"
  [[ "$threads" != "null" ]] || { echo "pr-threads: PR #$pr not found in $repo" >&2; exit 4; }

  total="$(jq -r '.totalCount' <<<"$threads")"
  unresolved_page="$(jq -c '[.nodes[] | select(.isResolved == false)]' <<<"$threads")"
  all="$(jq -c -n --argjson a "$all" --argjson b "$unresolved_page" '$a + $b')"

  has_next="$(jq -r '.pageInfo.hasNextPage' <<<"$threads")"
  cursor="$(jq -r '.pageInfo.endCursor // ""' <<<"$threads")"
  [[ "$has_next" == "true" && -n "$cursor" ]] || break
done

if [[ "$mode" == "count" ]]; then
  echo "unresolved=$(jq 'length' <<<"$all") total=$total"
else
  # GitHub returns threads oldest first; newest review cycles are what block approval.
  jq '[reverse[] | {
        id, path, line, isOutdated,
        author: .comments.nodes[0].author.login,
        commentId: .comments.nodes[0].databaseId,
        updatedAt: .comments.nodes[0].updatedAt,
        body: ((.comments.nodes[0].body // "")[:300])
      }]' <<<"$all"
fi
