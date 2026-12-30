# GitHub CLI and API notes

Commands the method and `scripts/pr_watch.py` use. Add `--repo OWNER/REPO` to every `gh` subcommand (not `gh api`) when an `upstream` remote exists, so the canonical repository is targeted instead of a fork.

## PR metadata and checks

```bash
gh pr view <n> --json number,url,state,mergedAt,closedAt,headRefName,headRefOid,baseRefName,mergeable,mergeStateStatus,reviewDecision,isDraft
gh pr checks <n> --json name,state,bucket,link,workflow,event,startedAt,completedAt
gh pr checks <n> --required --json name,state,bucket,link   # required checks only
```

`gh pr checks` exits 1 when a check failed and 8 when checks are pending, while still printing JSON. Parse the JSON; treat auth, network or schema errors as "unknown", never as "no checks".

Compact rollup that includes both check runs and legacy status contexts:

```bash
gh api graphql -F owner=OWNER -F repo=REPO -F pr=N -f query='
query($owner:String!, $repo:String!, $pr:Int!) {
  repository(owner:$owner, name:$repo) {
    pullRequest(number:$pr) {
      headRefOid
      statusCheckRollup { contexts(first:100) { nodes {
        __typename
        ... on CheckRun { name status conclusion detailsUrl }
        ... on StatusContext { context state targetUrl description }
      } } }
    }
  }
}'
```

## Workflow runs, jobs and logs

```bash
gh api repos/OWNER/REPO/actions/runs -X GET -f head_sha=<sha> -f per_page=100
gh api repos/OWNER/REPO/actions/runs/<run-id>/jobs -X GET -f per_page=100
gh api repos/OWNER/REPO/actions/jobs/<job-id>/logs > "$SCRATCH/job-<job-id>.log"
gh run view <run-id> --log-failed        # only after the whole run finished
gh run rerun <run-id> --failed           # failed jobs and their dependencies only
```

Prefer the per-job log endpoint: `--log-failed` may return nothing until the entire run completes. Save logs in the session scratch directory, not in the repository.

## Review feedback

```bash
gh api "repos/OWNER/REPO/issues/<n>/comments?per_page=100"   # conversation comments
gh api "repos/OWNER/REPO/pulls/<n>/comments?per_page=100"    # inline comments
gh api "repos/OWNER/REPO/pulls/<n>/reviews?per_page=100"     # review submissions
```

An inline comment's `pull_request_review_id` points to its review; ignore reviews in state `PENDING` (and their comments) until submitted.

## Merge

```bash
gh repo view OWNER/REPO --json mergeCommitAllowed,rebaseMergeAllowed,squashMergeAllowed,defaultBranchRef
HEAD_SHA=$(gh pr view <n> --json headRefOid --jq .headRefOid)
gh pr merge <n> --squash --match-head-commit "$HEAD_SHA"     # or --merge / --rebase, as allowed
gh pr view <n> --json state,mergedAt,mergeCommit             # proof: state == MERGED
```

`--match-head-commit` makes the merge fail if someone pushed after your review. If the base branch uses a merge queue, the PR is queued instead of merged; keep watching until `state` is `MERGED`.

## Fallback without the gh CLI

Only when `gh` is unavailable and the user has a token in the environment (`GITHUB_TOKEN`). Never read tokens from credential files, shell profiles or `.env` files. Check runs and legacy statuses live on separate endpoints:

```bash
SHA=<head sha>
API=https://api.github.com/repos/OWNER/REPO/commits/$SHA
H_AUTH="Authorization: Bearer $GITHUB_TOKEN"; H_ACCEPT="Accept: application/vnd.github+json"
curl -s -H "$H_AUTH" -H "$H_ACCEPT" "$API/check-runs?per_page=100" -o "$SCRATCH/check-runs.json"
curl -s -H "$H_AUTH" -H "$H_ACCEPT" "$API/status" -o "$SCRATCH/status.json"
python3 - "$SCRATCH" <<'PY'
import json, sys, pathlib
d = pathlib.Path(sys.argv[1])
for c in json.loads((d / "check-runs.json").read_text())["check_runs"]:
    print("check ", c["name"], c["status"], c.get("conclusion"))
s = json.loads((d / "status.json").read_text())
print("combined status:", s["state"])
for x in s["statuses"]:
    print("status", x["context"], x["state"])
PY
```

Other forges (GitLab, Bitbucket, Gitea): use their CLI or API with the same model, head SHA, pipeline or check status, published review notes.
