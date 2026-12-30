#!/usr/bin/env python3
"""Snapshot or watch an open GitHub pull request for the pr-shepherd method.

Reads PR state, checks on the current head SHA (check runs and legacy commit
statuses, as reported by `gh pr checks`), failed workflow runs and jobs, and
published review feedback from trusted authors. Emits one JSON snapshot
(`--once`), a JSONL stream (`--watch`), or reruns failed jobs within a per-SHA
budget (`--retry-failed-now`).

Requires: python3 3.9+, GitHub CLI `gh` authenticated for the repository.
Network access goes only through `gh`. Nothing is written except the state file.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlparse

FAILED_RUN_CONCLUSIONS = {
    "failure",
    "timed_out",
    "cancelled",
    "action_required",
    "startup_failure",
    "stale",
}
PENDING_CHECK_STATES = {
    "QUEUED",
    "IN_PROGRESS",
    "PENDING",
    "WAITING",
    "REQUESTED",
}
TRUSTED_AUTHOR_ASSOCIATIONS = {
    "OWNER",
    "MEMBER",
    "COLLABORATOR",
}
MERGE_BLOCKING_REVIEW_DECISIONS = {
    "REVIEW_REQUIRED",
    "CHANGES_REQUESTED",
}
MERGE_CONFLICT_OR_BLOCKING_STATES = {
    "BLOCKED",
    "DIRTY",
    "DRAFT",
    "UNKNOWN",
}
STOP_ACTIONS = {
    "stop_pr_closed",
    "stop_exhausted_retries",
    "stop_not_converging",
}
MAX_CONSECUTIVE_ERRORS = 3


class GhCommandError(RuntimeError):
    pass


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Normalize PR, CI and review state for pr-shepherd and optionally "
            "rerun failed jobs within a per-SHA budget."
        )
    )
    parser.add_argument("--pr", default="auto", help="auto, PR number, or PR URL")
    parser.add_argument("--repo", help="Optional OWNER/REPO override (use the canonical repo)")
    parser.add_argument("--poll-seconds", type=int, default=60, help="Watch poll interval")
    parser.add_argument(
        "--max-flaky-retries",
        type=int,
        default=1,
        help="Max code-free rerun cycles per head SHA (default 1)",
    )
    parser.add_argument(
        "--max-fix-rounds",
        type=int,
        default=3,
        help="New head SHAs allowed while checks keep failing before stop_not_converging",
    )
    parser.add_argument(
        "--missing-checks-seconds",
        type=int,
        default=120,
        help="Seconds after a new head with no checks before investigate_missing_checks",
    )
    parser.add_argument(
        "--cooldown-minutes",
        type=int,
        default=0,
        help=(
            "Minimum minutes after a fix push before the next fix round starts (cooldown_wait); "
            "use for scheduled or recurring runs, 0 disables (default)"
        ),
    )
    parser.add_argument(
        "--trusted-bot",
        action="append",
        default=[],
        help="Exact bot login whose review feedback is surfaced (repeatable)",
    )
    parser.add_argument("--state-file", help="Path to the state JSON file (use a session scratch dir)")
    parser.add_argument("--once", action="store_true", help="Emit one snapshot and exit")
    parser.add_argument("--watch", action="store_true", help="Emit JSONL snapshots until a stop condition")
    parser.add_argument(
        "--max-minutes",
        type=int,
        default=60,
        help="Watch deadline in minutes; 0 means no deadline (default 60)",
    )
    parser.add_argument(
        "--heartbeat-polls",
        type=int,
        default=10,
        help="In watch mode, re-emit an unchanged snapshot every N polls",
    )
    parser.add_argument(
        "--exit-when-ready",
        action="store_true",
        help="In watch mode, stop when the PR reaches ready_to_merge",
    )
    parser.add_argument(
        "--retry-failed-now",
        action="store_true",
        help="Rerun failed jobs for the current head when the budget allows",
    )
    args = parser.parse_args(argv)

    if args.poll_seconds <= 0:
        parser.error("--poll-seconds must be > 0")
    if args.max_flaky_retries < 0:
        parser.error("--max-flaky-retries must be >= 0")
    if args.max_fix_rounds < 0:
        parser.error("--max-fix-rounds must be >= 0")
    if args.max_minutes < 0:
        parser.error("--max-minutes must be >= 0")
    if args.cooldown_minutes < 0:
        parser.error("--cooldown-minutes must be >= 0")
    if args.heartbeat_polls <= 0:
        parser.error("--heartbeat-polls must be > 0")
    if args.watch and args.retry_failed_now:
        parser.error("--watch cannot be combined with --retry-failed-now")
    if not args.once and not args.watch and not args.retry_failed_now:
        args.once = True
    return args


def _format_gh_error(cmd, err):
    """err is a CalledProcessError or a CompletedProcess."""
    stdout = (getattr(err, "stdout", "") or "").strip()
    stderr = (getattr(err, "stderr", "") or "").strip()
    parts = [f"GitHub CLI command failed: {' '.join(cmd)}"]
    if stdout:
        parts.append(f"stdout: {stdout[:2000]}")
    if stderr:
        parts.append(f"stderr: {stderr[:2000]}")
    return "\n".join(parts)


def gh_text(args, repo=None):
    cmd = ["gh"]
    # `gh api` does not accept -R/--repo on every gh version; API calls in this
    # script use explicit repos/{owner}/{repo}/... endpoints instead.
    if repo and (not args or args[0] != "api"):
        cmd.extend(["-R", repo])
    cmd.extend(args)
    try:
        proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
    except FileNotFoundError as err:
        raise GhCommandError("`gh` command not found") from err
    except subprocess.CalledProcessError as err:
        raise GhCommandError(_format_gh_error(cmd, err)) from err
    return proc.stdout


def gh_json(args, repo=None):
    raw = gh_text(args, repo=repo).strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError as err:
        raise GhCommandError(f"Failed to parse JSON from gh output for {' '.join(args)}") from err


def parse_pr_spec(pr_spec):
    if pr_spec == "auto":
        return {"mode": "auto", "value": None}
    if re.fullmatch(r"\d+", pr_spec):
        return {"mode": "number", "value": pr_spec}
    parsed = urlparse(pr_spec)
    if parsed.scheme and parsed.netloc and "/pull/" in parsed.path:
        return {"mode": "url", "value": pr_spec}
    raise ValueError("--pr must be 'auto', a PR number, or a PR URL")


def pr_view_fields():
    return (
        "number,url,state,mergedAt,closedAt,headRefName,headRefOid,baseRefName,"
        "headRepository,headRepositoryOwner,mergeable,mergeStateStatus,reviewDecision,isDraft"
    )


def checks_fields():
    return "name,state,bucket,link,workflow,event,startedAt,completedAt"


def extract_repo_from_pr_view(data):
    head_repo = data.get("headRepository")
    head_owner = data.get("headRepositoryOwner")
    owner = None
    name = None
    if isinstance(head_owner, dict):
        owner = head_owner.get("login") or head_owner.get("name")
    elif isinstance(head_owner, str):
        owner = head_owner
    if isinstance(head_repo, dict):
        name = head_repo.get("name")
        repo_owner = head_repo.get("owner")
        if not owner and isinstance(repo_owner, dict):
            owner = repo_owner.get("login") or repo_owner.get("name")
    elif isinstance(head_repo, str):
        name = head_repo
    if owner and name:
        return f"{owner}/{name}"
    return None


def extract_repo_from_pr_url(pr_url):
    parsed = urlparse(pr_url)
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) >= 4 and parts[2] == "pull":
        return f"{parts[0]}/{parts[1]}"
    return None


def resolve_pr(pr_spec, repo_override=None):
    parsed = parse_pr_spec(pr_spec)
    cmd = ["pr", "view"]
    if parsed["value"] is not None:
        cmd.append(parsed["value"])
    cmd.extend(["--json", pr_view_fields()])
    data = gh_json(cmd, repo=repo_override)
    if not isinstance(data, dict):
        raise GhCommandError("Unexpected PR payload from `gh pr view`")

    pr_url = str(data.get("url") or "")
    # The base repository (from the PR URL) owns checks and reviews; the head
    # repository can be a fork.
    repo = repo_override or extract_repo_from_pr_url(pr_url) or extract_repo_from_pr_view(data)
    if not repo:
        raise GhCommandError("Unable to determine OWNER/REPO for the PR")

    state = str(data.get("state") or "")
    merged = bool(data.get("mergedAt")) or state.upper() == "MERGED"
    closed = bool(data.get("closedAt")) or state.upper() == "CLOSED"

    return {
        "number": int(data["number"]),
        "url": pr_url,
        "repo": repo,
        "head_sha": str(data.get("headRefOid") or ""),
        "head_branch": str(data.get("headRefName") or ""),
        "base_branch": str(data.get("baseRefName") or ""),
        "state": state,
        "merged": merged,
        "closed": closed,
        "is_draft": bool(data.get("isDraft")),
        "mergeable": str(data.get("mergeable") or ""),
        "merge_state_status": str(data.get("mergeStateStatus") or ""),
        "review_decision": str(data.get("reviewDecision") or ""),
    }


def empty_state():
    return {
        "pr": {},
        "started_at": None,
        "last_seen_head_sha": None,
        "heads_seen": [],
        "head_first_seen": {},
        "failed_heads": [],
        "retries_by_sha": {},
        "seen_issue_comment_ids": [],
        "seen_review_comment_ids": [],
        "seen_review_ids": [],
        "last_snapshot_at": None,
    }


def load_state(path):
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as err:
            raise RuntimeError(f"State file is not valid JSON: {path}") from err
        if not isinstance(data, dict):
            raise RuntimeError(f"State file must contain an object: {path}")
        merged = empty_state()
        merged.update(data)
        return merged
    return empty_state()


def save_state(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(state, indent=2, sort_keys=True) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=f"{path.name}.", suffix=".tmp", dir=path.parent)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            tmp_file.write(payload)
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise


def default_state_file_for(pr):
    base_dir = os.environ.get("PR_WATCH_STATE_DIR") or tempfile.gettempdir()
    repo_slug = pr["repo"].replace("/", "-")
    return Path(base_dir) / f"pr-watch-{repo_slug}-pr{pr['number']}.json"


def get_pr_checks(pr_number, repo):
    """`gh pr checks` exits 1 on failing and 8 on pending checks but still prints
    the JSON payload, so the exit code alone is not an error signal."""
    cmd = ["gh"]
    if repo:
        cmd.extend(["-R", repo])
    cmd.extend(["pr", "checks", str(pr_number), "--json", checks_fields()])
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError as err:
        raise GhCommandError("`gh` command not found") from err
    raw = (proc.stdout or "").strip()
    if raw:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as err:
            raise GhCommandError("Failed to parse JSON from `gh pr checks`") from err
        if not isinstance(data, list):
            raise GhCommandError("Unexpected payload from `gh pr checks`")
        return data
    if "no checks reported" in (proc.stderr or "").lower():
        return []
    if proc.returncode != 0:
        raise GhCommandError(_format_gh_error(cmd, proc))
    return []


def is_pending_check(check):
    bucket = str(check.get("bucket") or "").lower()
    state = str(check.get("state") or "").upper()
    return bucket == "pending" or state in PENDING_CHECK_STATES


def summarize_checks(checks):
    pending_count = 0
    failed_count = 0
    passed_count = 0
    failed_names = []
    for check in checks:
        bucket = str(check.get("bucket") or "").lower()
        if is_pending_check(check):
            pending_count += 1
        elif bucket in ("fail", "cancel"):
            failed_count += 1
            failed_names.append(str(check.get("name") or ""))
        elif bucket in ("pass", "skipping"):
            passed_count += 1
    return {
        "total": len(checks),
        "pending_count": pending_count,
        "failed_count": failed_count,
        "passed_count": passed_count,
        "failed_names": sorted(n for n in failed_names if n),
        "all_terminal": pending_count == 0,
    }


def get_workflow_runs_for_sha(repo, head_sha):
    data = gh_json(
        [
            "api",
            f"repos/{repo}/actions/runs",
            "-X",
            "GET",
            "-f",
            f"head_sha={head_sha}",
            "-f",
            "per_page=100",
        ],
        repo=repo,
    )
    if not isinstance(data, dict):
        raise GhCommandError("Unexpected payload from actions runs API")
    runs = data.get("workflow_runs") or []
    if not isinstance(runs, list):
        raise GhCommandError("Expected `workflow_runs` to be a list")
    return runs


def failed_runs_from_workflow_runs(runs, head_sha):
    failed_runs = []
    for run in runs:
        if not isinstance(run, dict):
            continue
        if str(run.get("head_sha") or "") != head_sha:
            continue
        conclusion = str(run.get("conclusion") or "")
        if conclusion not in FAILED_RUN_CONCLUSIONS:
            continue
        failed_runs.append(
            {
                "run_id": run.get("id"),
                "workflow_name": run.get("name") or run.get("display_title") or "",
                "status": str(run.get("status") or ""),
                "conclusion": conclusion,
                "html_url": str(run.get("html_url") or ""),
            }
        )
    failed_runs.sort(key=lambda item: (str(item.get("workflow_name") or ""), str(item.get("run_id") or "")))
    return failed_runs


def get_jobs_for_run(repo, run_id):
    data = gh_json(["api", f"repos/{repo}/actions/runs/{run_id}/jobs", "-X", "GET", "-f", "per_page=100"], repo=repo)
    if not isinstance(data, dict):
        raise GhCommandError("Unexpected payload from actions run jobs API")
    jobs = data.get("jobs") or []
    if not isinstance(jobs, list):
        raise GhCommandError("Expected `jobs` to be a list")
    return jobs


def failed_jobs_from_workflow_runs(repo, runs, head_sha):
    """Failed jobs, including those inside runs that are still in progress."""
    failed_jobs = []
    for run in runs:
        if not isinstance(run, dict):
            continue
        if str(run.get("head_sha") or "") != head_sha:
            continue
        run_id = run.get("id")
        if run_id in (None, ""):
            continue
        run_status = str(run.get("status") or "")
        run_conclusion = str(run.get("conclusion") or "")
        if run_status.lower() == "completed" and run_conclusion not in FAILED_RUN_CONCLUSIONS:
            continue
        for job in get_jobs_for_run(repo, run_id):
            if not isinstance(job, dict):
                continue
            conclusion = str(job.get("conclusion") or "")
            if conclusion not in FAILED_RUN_CONCLUSIONS:
                continue
            job_id = job.get("id")
            logs_endpoint = None
            if job_id not in (None, ""):
                logs_endpoint = f"repos/{repo}/actions/jobs/{job_id}/logs"
            failed_jobs.append(
                {
                    "run_id": run_id,
                    "workflow_name": run.get("name") or run.get("display_title") or "",
                    "run_status": run_status,
                    "run_conclusion": run_conclusion,
                    "job_id": job_id,
                    "job_name": str(job.get("name") or ""),
                    "status": str(job.get("status") or ""),
                    "conclusion": conclusion,
                    "html_url": str(job.get("html_url") or ""),
                    "logs_endpoint": logs_endpoint,
                }
            )
    failed_jobs.sort(
        key=lambda item: (
            str(item.get("workflow_name") or ""),
            str(item.get("job_name") or ""),
            str(item.get("job_id") or ""),
        )
    )
    return failed_jobs


def get_authenticated_login():
    data = gh_json(["api", "user"])
    if not isinstance(data, dict) or not data.get("login"):
        raise GhCommandError("Unable to determine authenticated GitHub login from `gh api user`")
    return str(data["login"])


def comment_endpoints(repo, pr_number):
    return {
        "issue_comment": f"repos/{repo}/issues/{pr_number}/comments",
        "review_comment": f"repos/{repo}/pulls/{pr_number}/comments",
        "review": f"repos/{repo}/pulls/{pr_number}/reviews",
    }


def gh_api_list_paginated(endpoint, repo=None, per_page=100):
    items = []
    page = 1
    while True:
        sep = "&" if "?" in endpoint else "?"
        payload = gh_json(["api", f"{endpoint}{sep}per_page={per_page}&page={page}"], repo=repo)
        if payload is None:
            break
        if not isinstance(payload, list):
            raise GhCommandError(f"Unexpected paginated payload from gh api {endpoint}")
        items.extend(payload)
        if len(payload) < per_page:
            break
        page += 1
    return items


def extract_login(user_obj):
    if isinstance(user_obj, dict):
        return str(user_obj.get("login") or "")
    return ""


def _normalize(item, kind, created_key="created_at", path=None, line=None):
    return {
        "kind": kind,
        "id": str(item.get("id") or ""),
        "author": extract_login(item.get("user")),
        "author_association": str(item.get("author_association") or ""),
        "created_at": str(item.get(created_key) or item.get("created_at") or ""),
        "body": str(item.get("body") or ""),
        "path": path,
        "line": line,
        "url": str(item.get("html_url") or ""),
    }


def normalize_issue_comments(items):
    return [_normalize(item, "issue_comment") for item in items if isinstance(item, dict)]


def normalize_review_comments(items, review_states):
    out = []
    for item in items:
        if not isinstance(item, dict):
            continue
        review_id = str(item.get("pull_request_review_id") or "")
        if review_states.get(review_id) == "PENDING":
            continue
        line = item.get("line")
        if line is None:
            line = item.get("original_line")
        out.append(_normalize(item, "review_comment", path=item.get("path"), line=line))
    return out


def normalize_reviews(items):
    out = []
    for item in items:
        if not isinstance(item, dict):
            continue
        if str(item.get("state") or "").upper() == "PENDING":
            continue
        out.append(_normalize(item, "review", created_key="submitted_at"))
    return out


def is_bot_login(login):
    return bool(login) and login.endswith("[bot]")


def is_trusted_author(item, authenticated_login, trusted_bots):
    author = str(item.get("author") or "")
    if not author:
        return False
    if is_bot_login(author):
        return author.lower() in {b.lower() for b in trusted_bots}
    if authenticated_login and author == authenticated_login:
        return True
    association = str(item.get("author_association") or "").upper()
    return association in TRUSTED_AUTHOR_ASSOCIATIONS


def fetch_new_review_items(pr, state, authenticated_login=None, trusted_bots=()):
    """Published, trusted, not-yet-seen review feedback. Mutates the seen-id sets in state."""
    endpoints = comment_endpoints(pr["repo"], pr["number"])
    issue_payload = gh_api_list_paginated(endpoints["issue_comment"], repo=pr["repo"])
    review_comment_payload = gh_api_list_paginated(endpoints["review_comment"], repo=pr["repo"])
    review_payload = gh_api_list_paginated(endpoints["review"], repo=pr["repo"])

    review_states = {
        str(item.get("id")): str(item.get("state") or "").upper()
        for item in review_payload
        if isinstance(item, dict) and item.get("id") not in (None, "")
    }
    pending_review_ids = {rid for rid, rstate in review_states.items() if rstate == "PENDING"}
    pending_review_comment_ids = {
        str(item.get("id"))
        for item in review_comment_payload
        if isinstance(item, dict)
        and item.get("id") not in (None, "")
        and str(item.get("pull_request_review_id") or "") in pending_review_ids
    }
    all_items = (
        normalize_issue_comments(issue_payload)
        + normalize_review_comments(review_comment_payload, review_states)
        + normalize_reviews(review_payload)
    )

    seen = {
        "issue_comment": {str(x) for x in state.get("seen_issue_comment_ids") or []},
        "review_comment": {str(x) for x in state.get("seen_review_comment_ids") or []},
        "review": {str(x) for x in state.get("seen_review_ids") or []},
    }
    # Pending (unsubmitted) feedback must stay eligible to surface once published.
    seen["review_comment"].difference_update(pending_review_comment_ids)
    seen["review"].difference_update(pending_review_ids)

    new_items = []
    for item in all_items:
        item_id = item.get("id")
        if not item_id:
            continue
        if not is_trusted_author(item, authenticated_login, trusted_bots):
            continue
        kind = item["kind"]
        if item_id in seen[kind]:
            continue
        new_items.append(item)
        seen[kind].add(item_id)

    new_items.sort(key=lambda i: (i.get("created_at") or "", i.get("kind") or "", i.get("id") or ""))
    state["seen_issue_comment_ids"] = sorted(seen["issue_comment"])
    state["seen_review_comment_ids"] = sorted(seen["review_comment"])
    state["seen_review_ids"] = sorted(seen["review"])
    return new_items


def current_retry_count(state, head_sha):
    retries = state.get("retries_by_sha") or {}
    try:
        return int(retries.get(head_sha, 0))
    except (TypeError, ValueError):
        return 0


def set_retry_count(state, head_sha, count):
    retries = state.get("retries_by_sha")
    if not isinstance(retries, dict):
        retries = {}
    retries[head_sha] = int(count)
    state["retries_by_sha"] = retries


def record_head(state, head_sha, now):
    """Remember the head and return its age in seconds (since first seen)."""
    heads = state.get("heads_seen")
    if not isinstance(heads, list):
        heads = []
    if head_sha and head_sha not in heads:
        heads.append(head_sha)
    state["heads_seen"] = heads
    first_seen = state.get("head_first_seen")
    if not isinstance(first_seen, dict):
        first_seen = {}
    if head_sha and head_sha not in first_seen:
        first_seen[head_sha] = int(now)
    state["head_first_seen"] = first_seen
    return now - first_seen.get(head_sha, now)


def head_outcome(checks_summary, failed_jobs):
    """'failed' as soon as any check or job failed, 'green' when every check passed, else 'pending'."""
    if checks_summary.get("failed_count", 0) > 0 or failed_jobs:
        return "failed"
    if checks_summary.get("total", 0) > 0 and checks_summary.get("all_terminal"):
        return "green"
    return "pending"


def update_rounds(state, head_sha, outcome):
    """Track consecutive heads whose checks failed; a green head resets the count.

    Returns the number of fix rounds already spent: failing heads that came before
    the current head without the PR turning green in between.
    """
    failed = state.get("failed_heads")
    if not isinstance(failed, list):
        failed = []
    if outcome == "green":
        failed = []
    elif outcome == "failed" and head_sha and head_sha not in failed:
        failed.append(head_sha)
    state["failed_heads"] = failed
    return len(failed) - 1 if head_sha in failed else len(failed)


def unique_actions(actions):
    out = []
    for action in actions:
        if action not in out:
            out.append(action)
    return out


def is_pr_ready_to_merge(pr, checks_summary, new_review_items):
    if pr["closed"] or pr["merged"]:
        return False
    if not checks_summary["all_terminal"]:
        return False
    if checks_summary["failed_count"] > 0 or checks_summary["pending_count"] > 0:
        return False
    if new_review_items:
        return False
    if str(pr.get("mergeable") or "") != "MERGEABLE":
        return False
    if str(pr.get("merge_state_status") or "") in MERGE_CONFLICT_OR_BLOCKING_STATES:
        return False
    if str(pr.get("review_decision") or "") in MERGE_BLOCKING_REVIEW_DECISIONS:
        return False
    return True


def recommend_actions(
    pr,
    checks_summary,
    failed_runs,
    failed_jobs,
    new_review_items,
    retries_used,
    max_retries,
    fix_rounds=0,
    max_fix_rounds=3,
    head_age_seconds=0,
    missing_checks_seconds=120,
    cooldown_remaining_seconds=0,
):
    actions = []
    if pr["closed"] or pr["merged"]:
        if new_review_items:
            actions.append("process_review_comment")
        actions.append("stop_pr_closed")
        return unique_actions(actions)

    # A head with no checks at all is never "ready": right after a push the
    # checks have simply not been created yet.
    no_checks = checks_summary.get("total", 0) == 0 and not failed_runs and not failed_jobs
    if not no_checks and is_pr_ready_to_merge(pr, checks_summary, new_review_items):
        return ["ready_to_merge"]

    # Review feedback first: a fix commit retriggers CI anyway.
    if new_review_items:
        actions.append("process_review_comment")

    if str(pr.get("mergeable") or "") == "CONFLICTING" or str(pr.get("merge_state_status") or "") == "DIRTY":
        actions.append("resolve_merge_conflict")

    if no_checks and head_age_seconds >= missing_checks_seconds:
        actions.append("investigate_missing_checks")

    has_failed_checks = checks_summary["failed_count"] > 0 or bool(failed_jobs)
    if has_failed_checks:
        if fix_rounds >= max_fix_rounds > 0 and checks_summary["all_terminal"]:
            actions.append("stop_not_converging")
        elif fix_rounds > 0 and cooldown_remaining_seconds > 0:
            # A fix round was pushed recently; let CI and reviewers react first.
            actions.append("cooldown_wait")
        elif checks_summary["all_terminal"] and retries_used >= max_retries:
            actions.append("diagnose_ci_failure")
            actions.append("stop_exhausted_retries")
        else:
            actions.append("diagnose_ci_failure")
            if checks_summary["all_terminal"] and failed_runs and retries_used < max_retries:
                actions.append("retry_failed_checks")

    if not actions:
        actions.append("idle")
    return unique_actions(actions)


def collect_snapshot(args):
    pr = resolve_pr(args.pr, repo_override=args.repo)
    state_path = Path(args.state_file) if args.state_file else default_state_file_for(pr)
    state = load_state(state_path)
    now = int(time.time())
    if not state.get("started_at"):
        state["started_at"] = now

    authenticated_login = get_authenticated_login()
    new_review_items = fetch_new_review_items(
        pr,
        state,
        authenticated_login=authenticated_login,
        trusted_bots=getattr(args, "trusted_bot", []) or [],
    )
    checks = get_pr_checks(pr["number"], repo=pr["repo"])
    checks_summary = summarize_checks(checks)
    workflow_runs = get_workflow_runs_for_sha(pr["repo"], pr["head_sha"])
    failed_runs = failed_runs_from_workflow_runs(workflow_runs, pr["head_sha"])
    failed_jobs = failed_jobs_from_workflow_runs(pr["repo"], workflow_runs, pr["head_sha"])

    head_age = record_head(state, pr["head_sha"], now)
    fix_rounds = update_rounds(state, pr["head_sha"], head_outcome(checks_summary, failed_jobs))
    cooldown_seconds = int(getattr(args, "cooldown_minutes", 0) or 0) * 60
    cooldown_remaining = max(cooldown_seconds - head_age, 0) if fix_rounds > 0 else 0
    retries_used = current_retry_count(state, pr["head_sha"])
    actions = recommend_actions(
        pr,
        checks_summary,
        failed_runs,
        failed_jobs,
        new_review_items,
        retries_used,
        args.max_flaky_retries,
        fix_rounds=fix_rounds,
        max_fix_rounds=getattr(args, "max_fix_rounds", 3),
        head_age_seconds=head_age,
        missing_checks_seconds=getattr(args, "missing_checks_seconds", 120),
        cooldown_remaining_seconds=cooldown_remaining,
    )

    state["pr"] = {"repo": pr["repo"], "number": pr["number"]}
    state["last_seen_head_sha"] = pr["head_sha"]
    state["last_snapshot_at"] = now
    save_state(state_path, state)

    snapshot = {
        "pr": pr,
        "checks": checks_summary,
        "failed_runs": failed_runs,
        "failed_jobs": failed_jobs,
        "new_review_items": new_review_items,
        "actions": actions,
        "retry_state": {
            "current_sha_retries_used": retries_used,
            "max_flaky_retries": args.max_flaky_retries,
            "fix_rounds": fix_rounds,
            "max_fix_rounds": getattr(args, "max_fix_rounds", 3),
            "cooldown_remaining_seconds": cooldown_remaining,
        },
    }
    return snapshot, state_path


def retry_failed_now(args):
    snapshot, state_path = collect_snapshot(args)
    pr = snapshot["pr"]
    checks_summary = snapshot["checks"]
    failed_runs = snapshot["failed_runs"]
    retries_used = snapshot["retry_state"]["current_sha_retries_used"]
    max_retries = snapshot["retry_state"]["max_flaky_retries"]

    result = {
        "snapshot": snapshot,
        "state_file": str(state_path),
        "rerun_attempted": False,
        "rerun_count": 0,
        "rerun_run_ids": [],
        "reason": None,
    }
    if pr["closed"] or pr["merged"]:
        result["reason"] = "pr_closed"
        return result
    if checks_summary["failed_count"] <= 0:
        result["reason"] = "no_failed_pr_checks"
        return result
    if not failed_runs:
        result["reason"] = "no_failed_runs"
        return result
    if not checks_summary["all_terminal"]:
        result["reason"] = "checks_still_pending"
        return result
    if retries_used >= max_retries:
        result["reason"] = "retry_budget_exhausted"
        return result

    for run in failed_runs:
        run_id = run.get("run_id")
        if run_id in (None, ""):
            continue
        gh_text(["run", "rerun", str(run_id), "--failed"], repo=pr["repo"])
        result["rerun_run_ids"].append(run_id)

    if result["rerun_run_ids"]:
        state = load_state(state_path)
        set_retry_count(state, pr["head_sha"], current_retry_count(state, pr["head_sha"]) + 1)
        state["last_snapshot_at"] = int(time.time())
        save_state(state_path, state)
        result["rerun_attempted"] = True
        result["rerun_count"] = len(result["rerun_run_ids"])
        result["reason"] = "rerun_triggered"
    else:
        result["reason"] = "failed_runs_missing_ids"
    return result


def print_json(obj):
    sys.stdout.write(json.dumps(obj, sort_keys=True) + "\n")
    sys.stdout.flush()


def print_event(event, payload):
    print_json({"event": event, "payload": payload})


def snapshot_change_key(snapshot):
    pr = snapshot.get("pr") or {}
    checks = snapshot.get("checks") or {}
    review_items = snapshot.get("new_review_items") or []
    return (
        str(pr.get("head_sha") or ""),
        str(pr.get("state") or ""),
        str(pr.get("mergeable") or ""),
        str(pr.get("merge_state_status") or ""),
        str(pr.get("review_decision") or ""),
        int(checks.get("passed_count") or 0),
        int(checks.get("failed_count") or 0),
        int(checks.get("pending_count") or 0),
        tuple((str(i.get("kind") or ""), str(i.get("id") or "")) for i in review_items if isinstance(i, dict)),
        tuple(snapshot.get("actions") or []),
    )


def run_watch(args, clock=time.time, sleep=time.sleep):
    deadline = None
    if getattr(args, "max_minutes", 0):
        deadline = clock() + args.max_minutes * 60
    last_key = None
    unchanged_polls = 0
    errors = 0
    while True:
        try:
            snapshot, state_path = collect_snapshot(args)
            errors = 0
        except GhCommandError as err:
            errors += 1
            print_event("error", {"message": str(err), "consecutive": errors})
            if errors >= MAX_CONSECUTIVE_ERRORS:
                print_event("stop", {"reason": "repeated_gh_errors"})
                return 1
            sleep(args.poll_seconds)
            continue

        key = snapshot_change_key(snapshot)
        actions = set(snapshot.get("actions") or [])
        changed = key != last_key
        unchanged_polls = 0 if changed else unchanged_polls + 1
        stop_now = bool(actions & STOP_ACTIONS) or (
            getattr(args, "exit_when_ready", False) and "ready_to_merge" in actions
        )
        if changed or stop_now or unchanged_polls % args.heartbeat_polls == 0:
            print_event(
                "snapshot" if changed else "heartbeat",
                {"snapshot": snapshot, "state_file": str(state_path), "next_poll_seconds": args.poll_seconds},
            )
        last_key = key
        if stop_now:
            print_event("stop", {"actions": snapshot.get("actions"), "pr": snapshot.get("pr")})
            return 0
        if deadline is not None and clock() >= deadline:
            print_event("stop", {"reason": "watch_deadline", "actions": snapshot.get("actions")})
            return 0
        sleep(args.poll_seconds)


def main(argv=None):
    args = parse_args(argv)
    try:
        if args.retry_failed_now:
            print_json(retry_failed_now(args))
            return 0
        if args.watch:
            return run_watch(args)
        snapshot, state_path = collect_snapshot(args)
        snapshot["state_file"] = str(state_path)
        print_json(snapshot)
        return 0
    except (GhCommandError, RuntimeError, ValueError) as err:
        sys.stderr.write(f"pr_watch.py error: {err}\n")
        return 1
    except KeyboardInterrupt:
        sys.stderr.write("pr_watch.py interrupted\n")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
