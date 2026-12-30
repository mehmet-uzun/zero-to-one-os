#!/usr/bin/env python3
"""audit_log.py - three-count audit and failure counter for a trend pulse run.

Stdlib only, no network. Keeps one JSON session file per run and tracks:

  sent      every query or request issued, per platform
  received  every item returned (after the window filter), per platform
  cited     every unique URL used in the final synthesis
  failures  consecutive failures across all platforms; 3 means stop

It also imports a user-supplied social-platform export (JSON) without any
network call: rows are normalized, filtered to the window and deduplicated by
post id. The audit stores the file name and its SHA-256, never the full path.

Session files live in $TREND_PULSE_DIR or ./.trend-pulse/sessions.

Usage:
  python3 audit_log.py start  --session S --topic "Acme CLI"
  python3 audit_log.py sent   --session S --platform forum --query "acme cli"
  python3 audit_log.py received --session S --platform forum --count 18
  python3 audit_log.py fail   --session S --platform news --error "HTTP 429 after retry"
  python3 audit_log.py cited  --session S --platform web --url https://example.com/post
  python3 audit_log.py import --session S --input export.json --platform social \\
          --since 2026-04-15T00:00:00Z --until 2026-05-15T00:00:00Z
  python3 audit_log.py status --session S [--json]
  python3 audit_log.py close  --session S
  python3 audit_log.py --selftest
"""

import argparse
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

STOP_AFTER = 3
LIST_KEYS = ("records", "items", "results", "posts", "tweets", "data")


def sessions_dir():
    return Path(os.environ.get("TREND_PULSE_DIR") or ".trend-pulse/sessions")


def now():
    return datetime.now(timezone.utc).isoformat()


def path_for(name):
    if not name or "/" in name or name.startswith("."):
        raise ValueError("session name must be a plain file name")
    return sessions_dir() / f"{name}.json"


def load(name):
    p = path_for(name)
    if not p.exists():
        raise FileNotFoundError(f"session not found: {name}")
    return json.loads(p.read_text(encoding="utf-8"))


def save(name, data):
    p = path_for(name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def norm_url(url):
    parts = urlsplit(url.strip())
    host = parts.netloc.lower()
    host = host[4:] if host.startswith("www.") else host
    query = "&".join(q for q in parts.query.split("&") if q and not q.lower().startswith("utm_"))
    return urlunsplit((parts.scheme.lower() or "https", host, parts.path.rstrip("/") or "/", query, ""))


def parse_time(value):
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, timezone.utc)
    text = str(value)
    text = text[:-1] + "+00:00" if text.endswith("Z") else text
    t = datetime.fromisoformat(text)
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)


def first(d, names):
    for n in names:
        if isinstance(d, dict) and d.get(n) not in (None, ""):
            return d[n]
    return None


def num(value):
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return 0


def rows_of(payload):
    if isinstance(payload, list):
        return [r for r in payload if isinstance(r, dict)]
    if isinstance(payload, dict):
        for k in LIST_KEYS:
            if isinstance(payload.get(k), list):
                return [r for r in payload[k] if isinstance(r, dict)]
        if first(payload, ("id", "id_str", "post_id")) is not None:
            return [payload]
    raise ValueError("export must be a JSON array or an object with one of: " + ", ".join(LIST_KEYS))


def normalize_export(payload, since=None, until=None):
    users = {}
    if isinstance(payload, dict) and isinstance(payload.get("includes"), dict):
        for u in payload["includes"].get("users", []) or []:
            if isinstance(u, dict) and u.get("id") is not None:
                users[str(u["id"])] = u
    lo, hi = parse_time(since), parse_time(until)
    if lo and hi and lo >= hi:
        raise ValueError("--since must be earlier than --until")
    kept, seen = [], set()
    stats = {"input": 0, "accepted": 0, "duplicates": 0, "outside_window": 0, "malformed": 0}
    for row in rows_of(payload):
        stats["input"] += 1
        pid = first(row, ("id", "id_str", "post_id", "tweet_id", "tweetId"))
        text = first(row, ("text", "full_text", "fullText", "body", "content"))
        if pid is None or not isinstance(text, str) or not text.strip():
            stats["malformed"] += 1
            continue
        pid = str(pid)
        if pid in seen:
            stats["duplicates"] += 1
            continue
        seen.add(pid)
        try:
            created = parse_time(first(row, ("created_at", "createdAt", "date", "timestamp")))
        except ValueError:
            created = None
        if lo or hi:
            if created is None:
                stats["malformed"] += 1
                continue
            if (lo and created < lo) or (hi and created >= hi):
                stats["outside_window"] += 1
                continue
        author = row.get("author") if isinstance(row.get("author"), dict) else {}
        author_id = first(row, ("author_id", "authorId")) or first(author, ("id", "id_str"))
        handle = (first(row, ("author_username", "username", "handle"))
                  or first(author, ("username", "screen_name", "handle"))
                  or first(users.get(str(author_id), {}), ("username",)))
        metrics = row.get("public_metrics") if isinstance(row.get("public_metrics"), dict) else row
        kept.append({
            "id": pid,
            "url": first(row, ("url", "permalink", "link")) or "",
            "text": text.strip(),
            "created_at": created.isoformat() if created else None,
            "author": str(handle).lstrip("@") if handle else None,
            "likes": num(first(metrics, ("like_count", "likeCount", "likes", "score"))),
            "reposts": num(first(metrics, ("repost_count", "retweet_count", "retweetCount", "shares"))),
            "replies": num(first(metrics, ("reply_count", "replyCount", "comments"))),
        })
    stats["accepted"] = len(kept)
    return kept, stats


def summary(data):
    by_sent, by_recv = {}, {}
    for q in data["sent"]:
        by_sent[q["platform"]] = by_sent.get(q["platform"], 0) + 1
    for r in data["received"]:
        by_recv[r["platform"]] = by_recv.get(r["platform"], 0) + r["count"]
    c = data["counts"]
    parts = ", ".join(f"{k} {v}" for k, v in sorted(by_sent.items()))
    line = (f"Audit: queries sent {c['sent']}" + (f" ({parts})" if parts else "") +
            f". Sources received {c['received']}. Sources cited {c['cited']}. "
            "Background statements are excluded from these counts.")
    return {"counts": c, "sent_by_platform": by_sent, "received_by_platform": by_recv,
            "consecutive_failures": data["consecutive_failures"],
            "stop": data["consecutive_failures"] >= STOP_AFTER,
            "failures": data["failures"], "imports": data["imports"], "audit_line": line}


def run(args):
    a = args.action
    if a == "start":
        if path_for(args.session).exists():
            raise FileExistsError(f"session exists: {args.session}")
        data = {"session": args.session, "topic": args.topic or "", "started": now(), "closed": None,
                "sent": [], "received": [], "cited": [], "failures": [], "imports": [], "imported": [],
                "consecutive_failures": 0, "counts": {"sent": 0, "received": 0, "cited": 0}}
        save(args.session, data)
        return summary(data)
    data = load(args.session)
    if a == "sent":
        data["sent"].append({"platform": args.platform, "query": args.query or "", "at": now()})
        data["counts"]["sent"] += 1
    elif a == "received":
        if args.count is None or args.count < 0:
            raise ValueError("--count must be zero or more")
        data["received"].append({"platform": args.platform, "count": args.count, "at": now()})
        data["counts"]["received"] += args.count
        data["consecutive_failures"] = 0
    elif a == "fail":
        data["failures"].append({"platform": args.platform, "error": args.error or "", "at": now()})
        data["consecutive_failures"] += 1
    elif a == "cited":
        u = norm_url(args.url or "")
        if u not in {c["url"] for c in data["cited"]}:
            data["cited"].append({"platform": args.platform, "url": u, "at": now()})
            data["counts"]["cited"] += 1
    elif a == "import":
        if not args.input:
            raise ValueError("--input is required for import")
        raw = Path(args.input).expanduser().read_bytes()
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"export is not valid JSON: {exc}")
        rows, stats = normalize_export(payload, args.since, args.until)
        known = {r["id"] for r in data["imported"]}
        new = [r for r in rows if r["id"] not in known]
        data["imported"].extend(new)
        stats["already_imported"] = len(rows) - len(new)
        data["imports"].append({"file": Path(args.input).name, "sha256": hashlib.sha256(raw).hexdigest(),
                                "platform": args.platform, **stats, "at": now()})
        data["received"].append({"platform": args.platform, "count": len(new), "at": now(), "kind": "import"})
        data["counts"]["received"] += len(new)
    elif a == "close":
        data["closed"] = data["closed"] or now()
    save(args.session, data)
    return summary(data)


def selftest():
    with tempfile.TemporaryDirectory() as d:
        os.environ["TREND_PULSE_DIR"] = d
        ns = argparse.Namespace
        base = dict(session="t1", topic="Acme", platform="forum", query="acme", count=None, url=None,
                    error=None, input=None, since=None, until=None)
        run(ns(action="start", **base))
        run(ns(action="sent", **base))
        run(ns(action="fail", **dict(base, platform="news")))
        run(ns(action="fail", **dict(base, platform="web")))
        s = run(ns(action="received", **dict(base, count=5)))
        assert s["consecutive_failures"] == 0 and s["counts"]["received"] == 5, s
        run(ns(action="cited", **dict(base, url="https://www.example.com/a/?utm_source=x")))
        s = run(ns(action="cited", **dict(base, url="https://example.com/a")))
        assert s["counts"]["cited"] == 1, s
        export = {"data": [
            {"id": "1", "text": "inside window", "created_at": "2026-05-10T00:00:00Z", "author_id": "9",
             "public_metrics": {"like_count": 3}},
            {"id": "1", "text": "inside window", "created_at": "2026-05-10T00:00:00Z"},
            {"id": "2", "text": "too old", "created_at": "2026-01-01T00:00:00Z"},
            {"id": "3", "text": ""}],
            "includes": {"users": [{"id": "9", "username": "example"}]}}
        f = Path(d) / "export.json"
        f.write_text(json.dumps(export), encoding="utf-8")
        s = run(ns(action="import", **dict(base, platform="social", input=str(f),
                                            since="2026-04-15T00:00:00Z", until="2026-05-15T00:00:00Z")))
        imp = s["imports"][0]
        assert (imp["accepted"], imp["duplicates"], imp["outside_window"], imp["malformed"]) == (1, 1, 1, 1), imp
        assert imp["file"] == "export.json" and len(imp["sha256"]) == 64, imp
        for p in ("news", "web", "forum"):
            s = run(ns(action="fail", **dict(base, platform=p)))
        assert s["stop"] is True, s
    return "selftest OK"


def main(argv):
    ap = argparse.ArgumentParser(description="Three-count audit and failure counter for a trend pulse run.")
    ap.add_argument("action", nargs="?", choices=["start", "sent", "received", "fail", "cited", "import", "status", "close"])
    ap.add_argument("--session")
    ap.add_argument("--topic")
    ap.add_argument("--platform", default="other", help="forum | news | web | feed | social | other")
    ap.add_argument("--query")
    ap.add_argument("--count", type=int)
    ap.add_argument("--url")
    ap.add_argument("--error")
    ap.add_argument("--input", help="(import) local JSON export")
    ap.add_argument("--since", help="(import) inclusive ISO time")
    ap.add_argument("--until", help="(import) exclusive ISO time")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        print(selftest())
        return 0
    if not args.action or not args.session:
        ap.print_help()
        return 2
    try:
        out = summary(load(args.session)) if args.action == "status" else run(args)
    except (FileNotFoundError, FileExistsError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        print(out["audit_line"])
        if out["stop"]:
            print(f"STOP: {out['consecutive_failures']} consecutive failures. Deliver what was collected.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
