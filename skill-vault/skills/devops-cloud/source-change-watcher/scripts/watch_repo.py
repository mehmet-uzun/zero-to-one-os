#!/usr/bin/env python3
"""Watch a code-hosting API for new issues, pulls, releases or commits.

Preset for GitHub-shaped REST APIs (GitHub, and hosts that mirror its response shapes).

  watch_repo.py --name proj-issues --repo owner/name --scope issues
  watch_repo.py --name proj-rel --repo owner/name --scope releases --api-base https://api.github.com

Token: only from the environment (REPO_HOST_TOKEN, then GITHUB_TOKEN, then GH_TOKEN), sent
as a Bearer header, and only to the https --api-base. Without a token the host's
anonymous rate limit applies (60 requests per hour on github.com). Exit 2 on errors.
--search QUERY uses the /search/issues endpoint instead of --repo/--scope.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _watermark import FetchError, Watermark, fetch, format_items_as_markdown  # noqa: E402

SCOPES = ("issues", "pulls", "releases", "commits")


def flatten_commit(item):
    commit = item.get("commit") or {}
    msg = (commit.get("message") or "").strip().splitlines()
    author = (item.get("author") or {}).get("login") or (commit.get("author") or {}).get("name", "")
    title = msg[0] if msg else ""
    return {"id": item.get("sha", ""), "title": f"{title}  ({author})" if author else title,
            "url": item.get("html_url"), "body": "\n".join(msg[1:]).strip()}


def flatten_other(item):
    return {"id": str(item.get("id", "")), "title": item.get("title") or item.get("name") or "",
            "url": item.get("html_url") or item.get("url"), "body": (item.get("body") or "").strip()}


def main() -> int:
    p = argparse.ArgumentParser(description="Watch issues, pulls, releases or commits.")
    p.add_argument("--name", required=True)
    p.add_argument("--repo", default="", help="owner/name")
    p.add_argument("--scope", default="issues", choices=SCOPES)
    p.add_argument("--search", default="", help="issue search query (instead of --repo)")
    p.add_argument("--api-base", default="https://api.github.com")
    p.add_argument("--per-page", type=int, default=30)
    p.add_argument("--max", type=int, default=20)
    p.add_argument("--with-body", action="store_true")
    p.add_argument("--timeout", type=float, default=30.0)
    a = p.parse_args()
    if not a.repo and not a.search:
        print("watch_repo: one of --repo or --search is required", file=sys.stderr)
        return 2
    if a.repo and not re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+", a.repo):
        print(f"watch_repo: --repo must be owner/name (got {a.repo!r})", file=sys.stderr)
        return 2
    base = a.api_base.rstrip("/")
    token = os.environ.get("REPO_HOST_TOKEN") or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token and not base.startswith("https://"):
        print("watch_repo: refusing to send a token to a non-https --api-base", file=sys.stderr)
        return 2
    if a.search:
        url = f"{base}/search/issues?q={urllib.parse.quote(a.search)}&per_page={a.per_page}"
        flatten, path = flatten_other, "items"
    elif a.scope == "commits":
        url, flatten, path = f"{base}/repos/{a.repo}/commits?per_page={a.per_page}", flatten_commit, ""
    else:
        url = f"{base}/repos/{a.repo}/{a.scope}?per_page={a.per_page}"
        if a.scope in ("issues", "pulls"):
            url += "&state=all"
        flatten, path = flatten_other, ""
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        data = json.loads(fetch(url, timeout=a.timeout, headers=headers).decode("utf-8"))
    except FetchError as e:
        print(f"watch_repo: {e}", file=sys.stderr)
        return 2
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        print(f"watch_repo: response is not valid JSON: {e}", file=sys.stderr)
        return 2
    if path:
        data = data.get(path) if isinstance(data, dict) else None
    if not isinstance(data, list):
        print(f"watch_repo: expected a list of items, got {type(data).__name__}", file=sys.stderr)
        return 2
    items = [i for i in (flatten(x) for x in data if isinstance(x, dict)) if i.get("id")]
    try:
        wm = Watermark.load(a.name)
    except ValueError as e:
        print(f"watch_repo: {e}", file=sys.stderr)
        return 2
    new_items = wm.filter_new(items, id_key="id")
    wm.save()
    if a.max > 0:
        new_items = new_items[: a.max]
    out = format_items_as_markdown(new_items, body_key="body" if a.with_body else None)
    if out:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
