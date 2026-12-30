#!/usr/bin/env python3
"""session_tools.py: deterministic helpers for the agent-session-retro workflow.

Subcommands (stdlib only, no network, no model calls):
  collect     harvest local Claude Code sessions, redact secrets, write condensed
              transcripts (dir 0700, files 0600) and an inventory with all counts
  aggregate   validate analyst labels, clusters and suggestions, compute the
              efficiency mean; exit 4 on any validation failure (a hard stop)
  mark-mined  record processed session ids in a mined index so they are not rescanned
  selftest    run on synthetic data, including a planted fake secret

Exit codes: 0 ok, 2 ok with warnings, 3 bad input, 4 validation failure.
Sessions are only read, never modified.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_MSG = 1500
MAX_TOOL = 500
HEAD, TAIL, MAX_ENTRIES = 100, 40, 160
MIN_REASON = 20

REDACTIONS = [
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:.|\n)*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)")),
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b|\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("anthropic-key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{16,}\b")),
    ("openai-key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("stripe-key", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{16,}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}\b")),
    ("bearer-token", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._+/=-]{16,}")),
    ("connection-string", re.compile(r"(?i)\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqps?)://[^\s'\"]+:[^\s'\"@]+@[^\s'\"]+")),
    ("url-credential", re.compile(r"(?i)([?&](?:token|key|secret|access_token|api_key|apikey|sig)=)[^&\s'\"]+")),
    ("env-secret", re.compile(r"(?i)\b([A-Z0-9_]*(?:API_?KEY|SECRET|TOKEN|PASSWORD|PASSWD|CREDENTIAL)S?)(\s*[=:]\s*)['\"]?[^\s'\"]{8,}")),
]


def redact(text, counter=None):
    if not text:
        return text
    for label, pat in REDACTIONS:
        def sub(m, _l=label):
            if "[REDACTED:" in m.group(0):
                return m.group(0)
            if counter is not None:
                counter[_l] = counter.get(_l, 0) + 1
            g = m.groups()
            if g and g[0] is not None:
                return g[0] + (g[1] if len(g) > 1 and g[1] else "") + "[REDACTED:%s]" % _l
            return "[REDACTED:%s]" % _l
        text = pat.sub(sub, text)
    return text


def trunc(t, n):
    t = t.strip()
    return t if len(t) <= n else t[:n] + " ...[truncated %d chars]" % (len(t) - n)


def block_text(c):
    if isinstance(c, str):
        return c
    out = []
    if isinstance(c, list):
        for b in c:
            if isinstance(b, dict):
                t = b.get("text") or b.get("content") or ""
                if isinstance(t, str) and t:
                    out.append(t)
            elif isinstance(b, str):
                out.append(b)
    return "\n".join(out)


def injected(text):
    h = text.lstrip()[:80]
    return h.startswith("<") and any(k in h for k in (
        "system-reminder", "environment_context", "command-message", "local-command", "user-prompt-submit-hook"))


CMD_RE = re.compile(r"<command-name>/?([\w:-]+)</command-name>")
CORRECTION_RE = re.compile(
    r"(?i)\b(no[,.! ]|wrong|not like that|instead|stop|again\?|i already said|yanl[ıi]ş|hay[ıi]r|olmad[ıi]|tekrar)")


def parse_session(path, include_subagents):
    try:
        raw = open(path, "rb").read(MAX_FILE_BYTES).decode("utf-8", errors="replace")
    except OSError:
        return None
    meta, entries, seen_calls, seen_msgs = {}, [], {}, set()
    st = dict(user_turns=0, assistant_turns=0, tool_calls=0, repeated_tool_calls=0, error_outputs=0,
              input_tokens=0, output_tokens=0, cache_read_tokens=0, cache_creation_tokens=0,
              compactions=0, corrections=0)
    skills, tool_names = [], {}
    first = last = None
    side = False
    for line in raw.splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        ts = o.get("timestamp")
        if ts:
            first = first or ts
            last = ts
        if o.get("isSidechain"):
            side = True
            if not include_subagents:
                return None
        if not meta and o.get("sessionId"):
            sid = o["sessionId"] + ("-" + o["agentId"] if o.get("agentId") else "")
            meta = {"id": sid, "cwd": o.get("cwd"), "started_at": ts}
        if o.get("isCompactSummary") or (o.get("type") == "system" and o.get("subtype") == "compact_boundary"):
            st["compactions"] += 1
        rt, msg = o.get("type"), o.get("message")
        if rt not in ("user", "assistant") or not isinstance(msg, dict):
            continue
        role = msg.get("role") or rt
        content = msg.get("content")
        blocks = content if isinstance(content, list) else [{"type": "text", "text": content}]
        human = False
        if role == "assistant":
            mid = msg.get("id") or o.get("uuid")
            if mid and mid not in seen_msgs:
                seen_msgs.add(mid)
                st["assistant_turns"] += 1
                u = msg.get("usage") or {}
                st["input_tokens"] += int(u.get("input_tokens") or 0)
                st["output_tokens"] += int(u.get("output_tokens") or 0)
                st["cache_read_tokens"] += int(u.get("cache_read_input_tokens") or 0)
                st["cache_creation_tokens"] += int(u.get("cache_creation_input_tokens") or 0)
        for b in blocks:
            if not isinstance(b, dict):
                continue
            bt = b.get("type")
            if bt == "text":
                t = b.get("text")
                if not isinstance(t, str) or not t:
                    continue
                for c in CMD_RE.findall(t):
                    skills.append(c)
                if injected(t):
                    continue
                if role == "user":
                    human = True
                    if CORRECTION_RE.search(t[:300]):
                        st["corrections"] += 1
                    entries.append(("user", trunc(t, MAX_MSG)))
                else:
                    entries.append(("assistant", trunc(t, MAX_MSG)))
            elif bt == "tool_use":
                st["tool_calls"] += 1
                name = str(b.get("name") or "unknown")
                tool_names[name] = tool_names.get(name, 0) + 1
                args = b.get("input") or {}
                at = args if isinstance(args, str) else json.dumps(args, ensure_ascii=False, sort_keys=True)
                key = hashlib.sha1((name + at).encode()).hexdigest()
                seen_calls[key] = seen_calls.get(key, 0) + 1
                if seen_calls[key] > 1:
                    st["repeated_tool_calls"] += 1
                if name == "Skill" and isinstance(args, dict):
                    skills.append(str(args.get("skill") or ""))
                entries.append(("tool:" + name, trunc(at, MAX_TOOL)))
            elif bt == "tool_result":
                r = block_text(b.get("content"))
                low = r[:2000].lower()
                if b.get("is_error") or "traceback" in low or "command not found" in low:
                    st["error_outputs"] += 1
                entries.append(("output", trunc(r, MAX_TOOL)))
        if role == "user" and human:
            st["user_turns"] += 1
    if not meta:
        meta = {"id": Path(path).stem, "cwd": None, "started_at": first}
    meta["subagent"] = side
    st["first_ts"], st["last_ts"] = first, last
    try:
        a = datetime.fromisoformat(first.replace("Z", "+00:00"))
        b = datetime.fromisoformat(last.replace("Z", "+00:00"))
        st["wall_seconds"] = int((b - a).total_seconds())
    except Exception:
        st["wall_seconds"] = None
    st["tool_names"] = tool_names
    return meta, st, entries, skills


def render(meta, st, skills, entries, counter):
    L = ["# Session %s" % meta["id"], "- cwd: %s" % meta.get("cwd"), "- started: %s" % meta.get("started_at"),
         "- skills invoked: %s" % (", ".join(sorted(set(skills))) or "(none)"),
         "- stats: %d user turns, %d assistant turns, %d tool calls (%d repeated), %d error outputs, %d compactions" % (
             st["user_turns"], st["assistant_turns"], st["tool_calls"], st["repeated_tool_calls"],
             st["error_outputs"], st["compactions"]),
         "", "## Condensed transcript (entry numbers are the evidence line references)", ""]
    shown = entries
    if len(entries) > MAX_ENTRIES:
        omitted = len(entries) - HEAD - TAIL
        shown = entries[:HEAD] + [("note", "[... %d entries omitted ...]" % omitted)] + entries[-TAIL:]
    for i, (r, t) in enumerate(shown, 1):
        L.append("[%d][%s] %s" % (i, r, redact(t, counter)))
        L.append("")
    return "\n".join(L)


def in_repo(cwd, repo):
    if not cwd:
        return False
    try:
        return Path(cwd).resolve().is_relative_to(repo)
    except (OSError, ValueError):
        return False


def secure_dir(p):
    p.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(p, 0o700)
    except OSError:
        pass


def secure_write(p, text):
    Path(p).write_text(text)
    try:
        os.chmod(p, 0o600)
    except OSError:
        pass


def cmd_collect(a):
    home = Path(a.claude_home).expanduser()
    proj = home / "projects"
    if not proj.is_dir():
        print("error: no session history at %s" % proj, file=sys.stderr)
        return 3
    repo = Path(a.repo).expanduser().resolve() if a.repo else None
    out = Path(a.out).expanduser() if a.out else Path(tempfile.mkdtemp(prefix="session-retro-"))
    secure_dir(out)
    secure_dir(out / "transcripts")
    mined = set()
    if a.index and Path(a.index).expanduser().exists():
        try:
            mined = set(json.load(open(Path(a.index).expanduser())).get("mined", []))
        except ValueError:
            pass
    cutoff = datetime.now(timezone.utc) - timedelta(days=a.days)
    files = []
    pats = ["*/*.jsonl"] + (["*/*/subagents/*.jsonl"] if a.include_subagents else [])
    for pat in pats:
        for f in proj.glob(pat):
            try:
                mt = datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc)
            except OSError:
                continue
            if mt >= cutoff or a.session:
                files.append((mt, f))
    files.sort(key=lambda t: (t[0], str(t[1])), reverse=True)
    wanted = set(a.session or [])
    sessions, counter, scanned, skill_usage = [], {}, 0, {}
    for mt, f in files:
        scanned += 1
        p = parse_session(f, a.include_subagents)
        if not p:
            continue
        meta, st, entries, skills = p
        if wanted and not any(w in meta["id"] or w in str(f) for w in wanted):
            continue
        if repo and not in_repo(meta.get("cwd"), repo):
            continue
        if meta["id"] in mined and not wanted:
            continue
        if st["assistant_turns"] < 1 or st["tool_calls"] < 1:
            continue
        for s in set(skills):
            skill_usage[s] = skill_usage.get(s, 0) + 1
        sessions.append(dict(meta=meta, stats=st, skills=sorted(set(skills)), file=str(f),
                             modified_at=mt.isoformat(), _e=entries))
        if len(sessions) >= a.max_sessions:
            break
    for s in sessions:
        t = out / "transcripts" / ("%s.md" % s["meta"]["id"])
        secure_write(t, render(s["meta"], s["stats"], s["skills"], s.pop("_e"), counter))
        s["transcript"] = str(t)
    inv = dict(generated_at=datetime.now(timezone.utc).isoformat(), window_days=a.days,
               repo=str(repo) if repo else None, scanned=scanned, sampled=len(sessions),
               skill_usage=skill_usage, redactions=counter, sessions=sessions)
    secure_write(out / "inventory.json", json.dumps(inv, indent=1))
    print(json.dumps(dict(out=str(out), inventory=str(out / "inventory.json"), scanned=scanned,
                          sampled=len(sessions), redactions=sum(counter.values()))))
    return 0


EFF = {"highly_efficient": 1.0, "mostly_efficient": 0.8, "mostly_inefficient": 0.4, "highly_inefficient": 0.2}
CLUSTERS = {"verifier-miss", "avoidable-rework", "stale-context", "instruction-miss", "late-escalation",
            "human-correction", "tool-misuse", "scope-creep"}


def cmd_aggregate(a):
    try:
        inv = json.load(open(a.inventory))
        labels = json.load(open(a.labels))
        sugg = json.load(open(a.suggestions)) if a.suggestions else []
        cl = json.load(open(a.clusters)) if a.clusters else []
    except (OSError, ValueError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 3
    sampled = {s["meta"]["id"] for s in inv["sessions"]}
    errs, warns, scored = [], [], {}
    for r in labels:
        sid = r.get("session_id")
        if sid not in sampled:
            errs.append("score for unsampled session %r" % sid)
            continue
        if r.get("label") not in EFF:
            errs.append("%s: label %r not in rubric table %s" % (sid, r.get("label"), sorted(EFF)))
            continue
        if len(str(r.get("reason", "")).strip()) < MIN_REASON:
            errs.append("%s: reason shorter than %d chars" % (sid, MIN_REASON))
            continue
        scored[sid] = EFF[r["label"]]
    for sid in sorted(sampled - set(scored)):
        warns.append("sampled session %s has no valid score" % sid)
    clusters = {}
    for c in cl:
        if c.get("kind") not in CLUSTERS:
            errs.append("cluster kind %r not in taxonomy" % c.get("kind"))
            continue
        ev = [e for e in c.get("evidence", []) if e.get("session_id") in scored and e.get("quote")]
        if len({e["session_id"] + str(e.get("line")) for e in ev}) < 2:
            warns.append("cluster %s dropped: fewer than 2 evidence items from scored sessions" % c.get("kind"))
            continue
        clusters[c["kind"]] = ev
    kept = []
    for i, s in enumerate(sugg):
        ids = [x for x in s.get("session_ids", []) if x in scored]
        if not ids:
            errs.append("suggestion %d cites no scored session" % i)
        elif not s.get("diff") and not s.get("proposal"):
            errs.append("suggestion %d has neither diff nor proposal" % i)
        else:
            kept.append(s)
    if errs:
        print(json.dumps(dict(status="invalid", errors=errs)), file=sys.stderr)
        return 4
    mean = round(sum(scored.values()) / len(scored), 3) if scored else None
    rep = dict(status="ok", efficiency_mean=mean, scored=len(scored), sampled=len(sampled),
               clusters={k: len(v) for k, v in clusters.items()}, suggestions=kept, warnings=warns,
               note="zero suggestions is a valid success")
    if a.out:
        secure_write(a.out, json.dumps(rep, indent=1))
    print(json.dumps(rep))
    return 2 if warns else 0


def cmd_mark(a):
    p = Path(a.index).expanduser()
    cur = {"mined": []}
    if p.exists():
        try:
            cur = json.load(open(p))
        except ValueError:
            pass
    cur["mined"] = sorted(set(cur.get("mined", [])) | set(a.ids))
    secure_dir(p.parent)
    secure_write(p, json.dumps(cur, indent=1))
    print("mined index: %d sessions" % len(cur["mined"]))
    return 0


def cmd_selftest(_):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        pr = d / "home" / "projects" / "x"
        pr.mkdir(parents=True)
        (d / "repo").mkdir()
        cwd = str(d / "repo")
        rows = [
            {"type": "user", "sessionId": "s1", "cwd": cwd, "timestamp": "2026-01-01T10:00:00Z",
             "message": {"role": "user", "content": "fix the parser"}},
            {"type": "assistant", "sessionId": "s1", "cwd": cwd, "timestamp": "2026-01-01T10:01:00Z",
             "message": {"id": "m1", "role": "assistant", "usage": {"input_tokens": 5, "output_tokens": 7},
                         "content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "a.py"}},
                                     {"type": "tool_use", "name": "Read", "input": {"file_path": "a.py"}}]}},
            {"type": "user", "sessionId": "s1", "cwd": cwd, "timestamp": "2026-01-01T10:02:00Z",
             "message": {"role": "user", "content": [
                 {"type": "tool_result", "content": "export OPENAI_API_KEY=sk-abcdefghijklmnopqrstuv1234 Traceback"}]}},
        ]
        (pr / "s1.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
        out = d / "out"
        ns = argparse.Namespace(claude_home=str(d / "home"), repo=str(d / "repo"), days=3650, max_sessions=5,
                                include_subagents=False, out=str(out), index=None, session=None)
        assert cmd_collect(ns) == 0
        inv = json.load(open(out / "inventory.json"))
        assert inv["sampled"] == 1 and inv["sessions"][0]["stats"]["repeated_tool_calls"] == 1, inv
        tp = out / "transcripts" / "s1.md"
        txt = tp.read_text()
        assert "sk-abcdefghij" not in txt and "[REDACTED:" in txt
        assert (tp.stat().st_mode & 0o777) == 0o600
        good = d / "l.json"
        good.write_text(json.dumps([{"session_id": "s1", "label": "mostly_inefficient",
                                     "reason": "two identical reads then an error output"}]))
        ns2 = argparse.Namespace(inventory=str(out / "inventory.json"), labels=str(good), suggestions=None,
                                 clusters=None, out=None)
        assert cmd_aggregate(ns2) == 0
        bad = d / "b.json"
        bad.write_text(json.dumps([{"session_id": "ghost", "label": "highly_efficient", "reason": "x" * 30}]))
        ns2.labels = str(bad)
        assert cmd_aggregate(ns2) == 4
    print("selftest ok")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("collect")
    c.add_argument("--claude-home", default=os.environ.get("CLAUDE_CONFIG_DIR", "~/.claude"))
    c.add_argument("--repo", help="only sessions whose cwd is inside this path")
    c.add_argument("--days", type=int, default=14)
    c.add_argument("--max-sessions", type=int, default=12)
    c.add_argument("--include-subagents", action="store_true")
    c.add_argument("--session", action="append", help="session id or path fragment (repeatable); bypasses the mined index")
    c.add_argument("--index", help="mined index JSON; listed sessions are skipped")
    c.add_argument("--out")
    g = sp.add_parser("aggregate")
    g.add_argument("--inventory", required=True)
    g.add_argument("--labels", required=True)
    g.add_argument("--suggestions")
    g.add_argument("--clusters")
    g.add_argument("--out")
    m = sp.add_parser("mark-mined")
    m.add_argument("--index", required=True)
    m.add_argument("ids", nargs="+")
    sp.add_parser("selftest")
    a = p.parse_args(argv)
    return {"collect": cmd_collect, "aggregate": cmd_aggregate, "mark-mined": cmd_mark,
            "selftest": cmd_selftest}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
