#!/usr/bin/env python3
"""Find and read local coding-agent session transcripts (Claude Code, Codex, generic JSONL).

Read-only, standard library only, no network, no subprocess. Output is JSON on stdout.
Previews are passed through a secret redactor before printing.

  find_sessions.py list [filters]
  find_sessions.py find QUERY [--query Q ...] [filters]
  find_sessions.py read ID [--events N]
  find_sessions.py selftest
"""
import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

MAX_FILES = 2000
SECRET_RES = [
    re.compile(r"(?i)\b(sk|pk|rk)-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{16,}"),
    re.compile(r"(?i)\b(api[_-]?key|secret|token|passw(?:or)?d)\b\s*[:=]\s*\S{6,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def redact(s):
    for rx in SECRET_RES:
        s = rx.sub("[REDACTED]", s)
    return s


def preview(s, n=300):
    s = redact(" ".join(str(s).split()))
    return s if len(s) <= n else s[:n] + "..."


def content_text(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        out = []
        for it in c:
            if isinstance(it, dict) and it.get("type") in (None, "text", "input_text", "output_text"):
                t = it.get("text")
                if isinstance(t, str):
                    out.append(t)
        return "\n".join(out)
    return ""


def iter_jsonl(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict):
                    yield d
    except OSError:
        return


def parse_event(d):
    """Return (role, text) for a transcript line, or (None, '')."""
    p = d.get("payload") if isinstance(d.get("payload"), dict) else None
    if p is not None and p.get("type") == "message" and p.get("role") in ("user", "assistant"):
        return p["role"], content_text(p.get("content"))
    m = d.get("message") if isinstance(d.get("message"), dict) else None
    if m is not None and m.get("role") in ("user", "assistant"):
        return m["role"], content_text(m.get("content"))
    if d.get("type") in ("user", "assistant") and "content" in d:
        return d["type"], content_text(d.get("content"))
    return None, ""


def is_real_prompt(t):
    t = t.strip()
    return bool(t) and not t.startswith("<")


def mtime(p):
    try:
        return p.stat().st_mtime
    except OSError:
        return 0.0


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds")


def summarize(platform, path, fallback_id, parent=None, agent=None):
    sid, cwd, model, created, updated = fallback_id, None, None, None, None
    users, deep = [], []
    for d in iter_jsonl(path):
        ts = d.get("timestamp")
        if isinstance(ts, str):
            created = created or ts
            updated = ts
        p = d.get("payload") if isinstance(d.get("payload"), dict) else {}
        if d.get("type") == "session_meta":
            sid = p.get("id") or sid
            cwd = cwd or p.get("cwd")
            src = p.get("source")
            if isinstance(src, dict) and isinstance(src.get("subagent"), dict):
                sp = src["subagent"].get("thread_spawn") or {}
                parent = parent or sp.get("parent_thread_id")
                agent = agent or "/".join(x for x in (sp.get("agent_nickname"), sp.get("agent_role")) if x) or None
        cwd = cwd or d.get("cwd")
        mm = d.get("message") if isinstance(d.get("message"), dict) else {}
        model = model or mm.get("model") or p.get("model")
        role, text = parse_event(d)
        if role == "user" and is_real_prompt(text):
            users.append(text)
        if text:
            deep.append(text)
    return {
        "platform": platform, "id": sid, "path": str(path), "cwd": cwd, "model": model,
        "created_at": created or iso(mtime(path)), "updated_at": updated or iso(mtime(path)),
        "first_user_message": users[0] if users else "", "last_user_message": users[-1] if users else "",
        "parent_id": parent, "agent": agent, "_users": users, "_deep": deep,
    }


def claude_files(roots):
    mains, subs = [], []
    for r in roots:
        mains += list((r / "projects").glob("*/*.jsonl"))
        mains += list((r / "transcripts").glob("*.jsonl"))
        subs += list((r / "projects").glob("*/*/subagents/**/agent-*.jsonl"))
    return mains, subs


def collect(platforms, extra_roots, include_sub):
    home = Path.home()
    out = []
    if "claude" in platforms:
        roots = [home / ".claude"] + extra_roots
        mains, subs = claude_files(roots)
        for p in sorted(set(mains), key=mtime, reverse=True)[:MAX_FILES]:
            out.append(summarize("claude", p, p.stem))
        if include_sub:
            for p in sorted(set(subs), key=mtime, reverse=True)[:MAX_FILES]:
                parts = p.parts
                parent = parts[parts.index("subagents") - 1] if "subagents" in parts else None
                meta = {}
                try:
                    meta = json.loads(p.with_name(p.stem + ".meta.json").read_text())
                except (OSError, ValueError):
                    pass
                s = summarize("claude", p, p.stem.replace("agent-", "", 1), parent=parent, agent=meta.get("agentType"))
                if meta.get("description"):
                    s["first_user_message"] = str(meta["description"]) + " | " + s["first_user_message"]
                out.append(s)
    if "codex" in platforms:
        ch = os.environ.get("CODEX_HOME")
        roots = ([Path(ch).expanduser()] if ch else []) + [home / ".codex"] + extra_roots
        files = []
        for r in roots:
            files += list((r / "sessions").rglob("rollout-*.jsonl")) + list((r / "archived_sessions").glob("rollout-*.jsonl"))
        for p in sorted(set(files), key=mtime, reverse=True)[:MAX_FILES]:
            s = summarize("codex", p, p.stem.split("rollout-")[-1])
            if s["parent_id"] and not include_sub:
                continue
            out.append(s)
    if "generic" in platforms:
        for r in extra_roots:
            for p in sorted(r.rglob("*.jsonl"), key=mtime, reverse=True)[:MAX_FILES]:
                out.append(summarize("generic", p, p.stem))
    seen, uniq = set(), []
    for s in out:
        k = (s["platform"], s["id"], s["path"])
        if k not in seen:
            seen.add(k)
            uniq.append(s)
    return uniq


def parse_when(v, end=False):
    if not v:
        return None
    now = datetime.now(timezone.utc)
    if v == "today":
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    if v == "yesterday":
        return now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
    m = re.fullmatch(r"(\d+)d", v)
    if m:
        return now - timedelta(days=int(m.group(1)))
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
        try:
            d = datetime.strptime(v, fmt).replace(tzinfo=timezone.utc)
            return d + timedelta(days=1) if end and fmt == "%Y-%m-%d" else d
        except ValueError:
            pass
    raise SystemExit("bad date: %s (use YYYY-MM-DD, YYYY-MM, YYYY, today, yesterday, 7d)" % v)


def ts_of(s):
    v = s["updated_at"]
    try:
        d = datetime.fromisoformat(v.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.fromtimestamp(mtime(Path(s["path"])), timezone.utc)


def match(s, queries, deep):
    reasons = []
    for q in queries:
        ql = q.lower()
        hit = None
        for t in s["_users"]:
            i = t.lower().find(ql)
            if i >= 0:
                hit = ("user_message", t, i)
                break
        if hit is None and deep:
            for t in s["_deep"]:
                i = t.lower().find(ql)
                if i >= 0:
                    hit = ("transcript", t, i)
                    break
        if hit:
            f, t, i = hit
            reasons.append({"query": q, "field": f, "snippet": preview(t[max(0, i - 60): i + 140], 200)})
    return reasons


def public(s, reasons=None):
    r = {k: v for k, v in s.items() if not k.startswith("_")}
    r["first_user_message"] = preview(r["first_user_message"])
    r["last_user_message"] = preview(r["last_user_message"])
    r["detail_hint"] = "find_sessions.py read %s" % r["id"]
    if reasons is not None:
        r["match_reasons"] = reasons
    return r


def filtered(args, queries=()):
    plats = set(args.platform) or {"claude", "codex"}
    roots = [Path(x).expanduser() for x in args.root]
    if roots and not args.platform:
        plats.add("generic")
    sessions = collect(plats, roots, args.include_subagents)
    lo, hi = parse_when(args.__dict__.get("from")), parse_when(args.to, end=True)
    res = []
    for s in sessions:
        if lo and ts_of(s) < lo or hi and ts_of(s) > hi:
            continue
        if args.cwd and args.cwd.lower() not in (s["cwd"] or "").lower():
            continue
        if args.model and args.model.lower() not in (s["model"] or "").lower():
            continue
        if queries:
            reasons = match(s, queries, args.deep)
            if not reasons:
                continue
            res.append((s, reasons))
        else:
            res.append((s, None))
    res.sort(key=lambda x: ts_of(x[0]), reverse=True)
    return res[: args.limit]


def cmd_list(args):
    print(json.dumps([public(s) for s, _ in filtered(args)], ensure_ascii=False, indent=1))


def cmd_find(args):
    queries = ([args.query_pos] if args.query_pos else []) + list(args.query)
    if not queries:
        raise SystemExit("find needs a query")
    print(json.dumps([public(s, r) for s, r in filtered(args, queries)], ensure_ascii=False, indent=1))


def cmd_read(args):
    args.platform, args.root, args.include_subagents = args.platform or [], args.root or [], True
    plats = set(args.platform) or {"claude", "codex"}
    allsess = collect(plats, [Path(x).expanduser() for x in args.root], True)
    hit = [s for s in allsess if s["id"] == args.id or s["id"].startswith(args.id)]
    if not hit:
        raise SystemExit("no session with id %s" % args.id)
    s = hit[0]
    events = []
    for d in iter_jsonl(Path(s["path"])):
        role, text = parse_event(d)
        if role and text.strip():
            events.append({"role": role, "text": preview(text, 400)})
    children = [public(c) for c in allsess if c["parent_id"] == s["id"]]
    out = public(s)
    out.update({"prompts": [preview(t, 300) for t in s["_users"]][:50], "events": events[: args.events],
                "events_total": len(events), "subagents": children})
    print(json.dumps(out, ensure_ascii=False, indent=1))


def selftest():
    tmp = Path(tempfile.mkdtemp())
    pr = tmp / "projects" / "proj"
    (pr / "S1" / "subagents").mkdir(parents=True)
    key = "sk-" + "a1b2c3d4e5f6g7h8i9j0"
    lines = [
        {"type": "user", "sessionId": "S1", "cwd": "/w/acme", "timestamp": "2026-01-02T10:00:00Z",
         "message": {"role": "user", "content": "fix the login timeout, key " + key}},
        {"type": "assistant", "message": {"role": "assistant", "model": "m1", "content": [{"type": "text", "text": "ran npm test"}]}},
    ]
    (pr / "S1.jsonl").write_text("\n".join(json.dumps(x) for x in lines))
    sub = [{"type": "user", "isSidechain": True, "timestamp": "2026-01-02T10:05:00Z",
            "message": {"role": "user", "content": "investigate proxy idle timeout"}}]
    (pr / "S1" / "subagents" / "agent-abc.jsonl").write_text(json.dumps(sub[0]))
    (pr / "S1" / "subagents" / "agent-abc.meta.json").write_text(json.dumps({"agentType": "explorer", "description": "proxy study"}))
    sessions = collect({"claude"}, [tmp], True)
    ids = {s["id"]: s for s in sessions}
    assert "S1" in ids and "abc" in ids and ids["abc"]["parent_id"] == "S1", ids.keys()
    assert match(ids["S1"], ["login"], False) and not match(ids["S1"], ["proxy"], False)
    assert match(ids["S1"], ["npm test"], True)
    assert "[REDACTED]" in preview(ids["S1"]["first_user_message"]) and key not in preview(ids["S1"]["first_user_message"])
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--platform", action="append", default=[], choices=["claude", "codex", "generic"])
        p.add_argument("--root", action="append", default=[], help="extra root directory (repeatable)")
        p.add_argument("--from", dest="from")
        p.add_argument("--to")
        p.add_argument("--cwd")
        p.add_argument("--model")
        p.add_argument("--limit", type=int, default=20)
        p.add_argument("--include-subagents", action="store_true")
        p.add_argument("--deep", action="store_true", help="also search assistant and tool text")
    p = sub.add_parser("list"); common(p); p.set_defaults(fn=cmd_list)
    p = sub.add_parser("find"); common(p)
    p.add_argument("query_pos", nargs="?")
    p.add_argument("--query", action="append", default=[])
    p.set_defaults(fn=cmd_find)
    p = sub.add_parser("read")
    p.add_argument("id")
    p.add_argument("--platform", action="append", default=[], choices=["claude", "codex", "generic"])
    p.add_argument("--root", action="append", default=[])
    p.add_argument("--events", type=int, default=40)
    p.set_defaults(fn=cmd_read)
    sub.add_parser("selftest").set_defaults(fn=lambda a: selftest())
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)
