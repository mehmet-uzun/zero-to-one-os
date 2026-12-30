#!/usr/bin/env python3
"""duplicate-search-guard: stop an agent from re-sending a web search that already returned results.

Problem: after context compaction a research agent has lost the earlier result and tends to re-issue
the identical query instead of pivoting. Measured on a deep-research benchmark, losing runs averaged
about 37 duplicate searches and 58-122 turns where a healthy run needs about 22 (source: a
frontier-agent observer that rolls such turns back). Claude Code cannot pop a turn, so this hook
denies the duplicate call and tells the model to change the query or use what it already has.

Events (one script, dispatched on hook_event_name)
  PreToolUse   a tracked search whose request key was already recorded: deny with a reason.
  PostToolUse  record the request key, but only when the search returned usable content, so a failed
               or empty search can be retried freely.

Rules taken from the source and kept
  - Dedup unit is the whole request: a batch of queries is one unit, so [a, b] and [a, c] differ and a
    model refining a batch step by step is never blocked. Only the result-count arguments (num,
    limit, max_results, count, num_results, size, page_size) are ignored; paging arguments are part of the key.
  - Only searches are tracked. Page fetches are often legitimate retries and are not matched.
  - Valve: after MAX consecutive denies (default 3, env DUPLICATE_SEARCH_GUARD_MAX, 2 to 10) the next
    duplicate is let through; the streak resets only on a call that is not a duplicate.
  - Failed or empty results are never recorded.

Not taken: the source never pops a turn that carries a terminal tool. A PreToolUse deny affects only the
one call, so the other calls of the turn (including a final answer) are unaffected.

Safety: stdin JSON only; no network; no subprocess and no shell, so model-supplied text is only hashed,
never executed or interpolated; fail-open (any error means exit 0 with no output); state is a small JSON
file in the temp directory, keyed by session id, holding only hashes of requests.
Disable: MASTER_DUPLICATE_SEARCH_GUARD_OFF=1.

Self test: python3 duplicate-search-guard.py --self-test
"""
import hashlib
import json
import os
import re
import sys
import tempfile
import time

MAX_STDIN = 1_000_000
MAX_KEYS = 500
STATE_TTL_SECONDS = 3 * 24 * 3600
TOOL_RE = re.compile(r"^WebSearch$|^mcp__.*(firecrawl|searxng|exa|tavily|brave|perplexity).*search.*$")
COUNT_KEYS = frozenset({"num", "num_results", "limit", "max_results", "count", "size", "page_size", "maxresults"})
FAILED_PREFIXES = ("[error]", "error:", "error ", "no results found", "no search results", "no results", "search failed")


def off():
    return os.environ.get("MASTER_DUPLICATE_SEARCH_GUARD_OFF", "").strip().lower() in ("1", "true", "yes", "on")


def max_denies():
    try:
        return min(10, max(2, int(os.environ.get("DUPLICATE_SEARCH_GUARD_MAX", "3"))))
    except ValueError:
        return 3


def coerce(value):
    """A JSON-list string and a real list are the same logical batch."""
    if isinstance(value, str):
        s = value.strip()
        if s.startswith(("[", "{")):
            try:
                parsed = json.loads(s)
                return [parsed] if isinstance(parsed, dict) else parsed
            except ValueError:
                return value
    return value


def norm(value):
    value = coerce(value)
    if isinstance(value, str):
        return " ".join(value.lower().split())
    if isinstance(value, list):
        return [norm(v) for v in value]
    if isinstance(value, dict):
        return {str(k): norm(v) for k, v in sorted(value.items())}
    return value


def request_key(tool_name, tool_input):
    """Stable hash of the whole request (minus result-count arguments), or None without a query."""
    if not isinstance(tool_input, dict):
        return None
    if not any(tool_input.get(n) for n in ("query", "q", "queries", "search_query", "searchQuery")):
        return None
    rest = {str(k): norm(v) for k, v in tool_input.items()
            if str(k).lower() not in COUNT_KEYS and v is not None}
    blob = json.dumps([tool_name, rest], sort_keys=True, default=str)
    return hashlib.sha1(blob.encode("utf-8", "replace")).hexdigest()


def flatten(value, depth=0):
    if depth > 6:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "\n".join(flatten(v, depth + 1) for v in value)
    if isinstance(value, dict):
        # Result shapes differ per tool (WebSearch nests title/url dicts under results[].content), so take
        # every string leaf except request echo and timing metadata.
        return "\n".join(flatten(v, depth + 1) for k, v in value.items()
                         if str(k).lower() not in ("query", "queries", "durationseconds", "duration_ms", "tool_use_id"))
    return ""


def failed(response):
    if isinstance(response, dict) and (response.get("is_error") or response.get("isError") or response.get("error")):
        return True
    text = flatten(response).strip().lower()
    if not text:
        return True
    return text.startswith(FAILED_PREFIXES)


def state_file(session_id):
    sid = re.sub(r"[^A-Za-z0-9_.-]", "_", str(session_id or "nosession"))[:80]
    return os.path.join(tempfile.gettempdir(), "duplicate-search-guard-" + sid + ".json")


def load(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict) and isinstance(data.get("seen"), dict):
            data.setdefault("streak", 0)
            return data
    except (OSError, ValueError):
        pass
    return {"seen": {}, "streak": 0}


def save(path, data):
    seen = data["seen"]
    if len(seen) > MAX_KEYS:
        for k in sorted(seen, key=seen.get)[: len(seen) - MAX_KEYS]:
            del seen[k]
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".dsg.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def sweep_old(directory):
    """Best effort: drop this hook's state files older than the TTL."""
    now = time.time()
    try:
        for name in os.listdir(directory):
            if name.startswith("duplicate-search-guard-") and name.endswith(".json"):
                p = os.path.join(directory, name)
                if now - os.path.getmtime(p) > STATE_TTL_SECONDS:
                    os.unlink(p)
    except OSError:
        pass


def handle(payload):
    """Return the JSON-able decision dict, or None for silence."""
    if off() or not isinstance(payload, dict):
        return None
    tool = str(payload.get("tool_name") or "")
    if not TOOL_RE.match(tool):
        return None
    key = request_key(tool, payload.get("tool_input"))
    if key is None:
        return None
    path = state_file(payload.get("session_id"))
    data = load(path)
    event = payload.get("hook_event_name")

    if event == "PreToolUse":
        if key in data["seen"]:
            if data["streak"] < max_denies() - 1:
                data["streak"] += 1
                save(path, data)
                return {"hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": (
                        "This exact search already returned results earlier in this session (duplicate-search-guard, "
                        "block %d of %d). Use those results, your saved notes or findings files, or change the "
                        "request: different keywords, a narrower or broader scope, another source type, a domain "
                        "operator, or read one of the result pages directly. If the earlier result was lost to "
                        "context compaction and you truly need it again, the identical search is allowed after "
                        "%d consecutive blocks." % (data["streak"], max_denies() - 1, max_denies() - 1)),
                }}
            return None  # valve: budget spent, let the duplicate through; streak stays at the ceiling
        if data["streak"]:
            data["streak"] = 0
            save(path, data)
        return None

    if event == "PostToolUse":
        if failed(payload.get("tool_response")):
            return None  # a failed or empty search stays retryable
        data["seen"][key] = time.time()
        save(path, data)
        sweep_old(os.path.dirname(path))
    return None


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_STDIN).decode("utf-8", "replace")
        out = handle(json.loads(raw)) if raw.strip() else None
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception:
        pass  # fail-open
    sys.exit(0)


def self_test():
    os.environ["TMPDIR"] = tempfile.mkdtemp()
    tempfile.tempdir = os.environ["TMPDIR"]
    sid = "selftest"
    pre = lambda q, **kw: handle({"hook_event_name": "PreToolUse", "session_id": sid, "tool_name": "WebSearch", "tool_input": dict({"query": q}, **kw)})
    post = lambda q, resp, **kw: handle({"hook_event_name": "PostToolUse", "session_id": sid, "tool_name": "WebSearch", "tool_input": dict({"query": q}, **kw), "tool_response": resp})
    ok = []
    ok.append(("first search allowed", pre("a b") is None))
    post("a b", "1. Result one\n2. Result two")
    ok.append(("duplicate denied", (pre("  A   B ") or {}).get("hookSpecificOutput", {}).get("permissionDecision") == "deny"))
    ok.append(("different query allowed", pre("a c") is None))
    ok.append(("allowed call resets streak", load(state_file(sid))["streak"] == 0))
    post("fail q", "Error: rate limited")
    ok.append(("failed search not recorded", pre("fail q") is None))
    bpost = lambda qs: handle({"hook_event_name": "PostToolUse", "session_id": sid, "tool_name": "WebSearch", "tool_input": {"queries": qs}, "tool_response": "ok"})
    bpre = lambda qs: handle({"hook_event_name": "PreToolUse", "session_id": sid, "tool_name": "WebSearch", "tool_input": {"queries": qs}})
    bpost(["x", "y"])
    ok.append(("changed batch allowed", bpre(["x", "z"]) is None))
    ok.append(("same batch as JSON string denied", bpre('["x", "y"]') is not None))
    ok.append(("count arg ignored", (pre("a b", num_results=3) or {}).get("hookSpecificOutput") is not None))
    ok.append(("other tool silent", handle({"hook_event_name": "PreToolUse", "session_id": sid, "tool_name": "Bash", "tool_input": {"command": "ls"}}) is None))
    denies = sum(1 for _ in range(6) if pre("a b"))
    ok.append(("valve lets duplicate through after %d denies" % (max_denies() - 1), denies <= max_denies() - 1 and pre("a b") is None))
    bad = [n for n, v in ok if not v]
    for n, v in ok:
        print(("PASS " if v else "FAIL ") + n)
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(self_test())
    main()
