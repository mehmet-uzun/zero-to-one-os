#!/usr/bin/env python3
"""statusline-cost-meter: one-line status line for Claude Code.

Segments: context used percent, session cost, 5h and 7d plan limits (when the
harness reports them), monthly budget percent from the local spend ledger, git
branch; optional prompt cache countdown and context forecast. Reads the status JSON on stdin and local files
only: no network, no subprocess. Always exits 0; on any error it prints a
minimal line instead of failing.

Usage (as the statusLine command):
  python3 /abs/path/statusline-cost-meter.py [options] < status.json

Options:
  --dir DIR        spend data dir holding config.json and ledger.jsonl
                   (default: $SPEND_DIR, else ~/.claude/spend)
  --cap USD        monthly cap override (default: monthly_cap_usd in config.json)
  --plain          no ANSI colors (also when NO_COLOR is set)
  --bridge         write {"ts", "cost_usd"} to <tmp>/harness-cost-<session_id>.json
                   so a spend logger hook can record the harness cost
  --show-model     prefix the model display name
  --hide LIST      comma-separated segments to leave out: ctx, cost, limits, budget, git
                   (cache and forecast are opt-in and shown only with their flags)
  --cache          prompt cache countdown from the transcript's last request
  --cache-ttl T    auto (default), 5m or 1h; see references/limits-and-cache.md
  --forecast       rough turns left until context reaches --compact-at percent
  --compact-at N   forecast target percent (default 90)
  --cache-dir DIR  incremental ledger cache (default: ~/.cache/statusline-cost-meter)
  --now ISO        evaluate the month at this time (tests)
  --explain        print the computed numbers as JSON on stderr
"""
import calendar
import hashlib
import json
import math
import os
import re
import sys
import tempfile
import time

MAX_STDIN = 1 << 20          # 1 MiB of status JSON is plenty
MAX_SCAN = 4 << 20           # ledger bytes parsed per render; big ledgers catch up over renders
CACHE_VERSION = 1
VOID_STATUSES = {"void", "refunded"}
TS_KEYS = ("ts", "timestamp", "captured_at", "capturedAt", "ended_at", "endedAt")
DEFAULT_THRESHOLDS = {"info": 0.5, "warning": 0.75, "critical": 0.9, "hard_stop": 1.0}
ISO_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})"
    r"(?:[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.(\d+))?)?)?"
    r"\s*(Z|[+-]\d{2}:?\d{2})?$"
)
SID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
TAIL_BYTES = 262144          # transcript bytes read from the end for the cache segment
CTRL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]+")

COLORS = {"green": "\033[32m", "yellow": "\033[33m", "red": "\033[31m", "bold_red": "\033[1;31m", "dim": "\033[2m"}
RESET = "\033[0m"


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def parse_args(argv):
    opts = {"dir": None, "cap": None, "plain": False, "bridge": False, "show-model": False,
            "hide": "", "cache-dir": None, "now": None, "explain": False,
            "cache": False, "cache-ttl": "auto", "forecast": False, "compact-at": "90"}
    flags = {"plain", "bridge", "show-model", "explain", "cache", "forecast"}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            body = a[2:]
            if "=" in body:
                k, v = body.split("=", 1)
                if k in opts and k not in flags:
                    opts[k] = v
            elif body in flags:
                opts[body] = True
            elif body in opts and i + 1 < len(argv):
                opts[body] = argv[i + 1]
                i += 1
        i += 1
    opts["hide"] = {x.strip().lower() for x in str(opts["hide"] or "").split(",") if x.strip()}
    return opts


def num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    if isinstance(v, str) and v.strip():
        try:
            n = float(v)
        except ValueError:
            return None
        return n if math.isfinite(n) else None
    return None


def nonneg(v):
    n = num(v)
    return n if n is not None and n >= 0 else None


def first_present(o, *keys):
    """JavaScript `a ?? b ?? c`: the first value that is present and not null."""
    for k in keys:
        if o.get(k) is not None:
            return o.get(k)
    return None


def parse_iso(s):
    """ISO 8601 to epoch seconds, following Date.parse: date-only is UTC,
    date-time without offset is local time. Returns None when unparseable."""
    if not isinstance(s, str):
        return None
    m = ISO_RE.match(s.strip())
    if not m:
        return None
    y, mo, d, hh, mi, ss, frac, tz = m.groups()
    try:
        parts = (int(y), int(mo), int(d), int(hh or 0), int(mi or 0), int(ss or 0))
        if not (1 <= parts[1] <= 12 and 1 <= parts[2] <= 31 and parts[3] <= 24 and parts[4] < 60 and parts[5] < 61):
            return None
        fraction = float("0." + frac) if frac else 0.0
        if hh is None or tz:
            base = calendar.timegm(parts + (0, 0, 0))
            if tz and tz != "Z":
                sign = 1 if tz[0] == "+" else -1
                digits = tz[1:].replace(":", "")
                base -= sign * (int(digits[:2]) * 3600 + int(digits[2:]) * 60)
            return base + fraction
        return time.mktime(parts + (0, 0, -1)) + fraction
    except (ValueError, OverflowError):
        return None


def parse_ts(o):
    for k in TS_KEYS:
        v = o.get(k)
        if v:
            t = parse_iso(v)
            if t is not None:
                return t
    return None


def month_bounds(now):
    lt = time.localtime(now)
    start = time.mktime((lt.tm_year, lt.tm_mon, 1, 0, 0, 0, 0, 0, -1))
    ny, nm = (lt.tm_year + 1, 1) if lt.tm_mon == 12 else (lt.tm_year, lt.tm_mon + 1)
    end = time.mktime((ny, nm, 1, 0, 0, 0, 0, 0, -1))
    return "%04d-%02d" % (lt.tm_year, lt.tm_mon), start, end


def usd(n):
    a = abs(n)
    return ("-$" if n < 0 else "$") + ("%.4f" % a if a < 1 else "%.2f" % a)


def cap_str(n):
    return "$%d" % n if float(n).is_integer() else "$%.2f" % n


def clean(s, max_len=40):
    flat = CTRL_RE.sub(" ", str(s)).strip()
    return flat if len(flat) <= max_len else flat[: max_len - 1] + "~"


def atomic_write(path, text, mode=0o600):
    d = os.path.dirname(path)
    tmp = os.path.join(d, ".%s.%d.tmp" % (os.path.basename(path), os.getpid()))
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ---------------------------------------------------------------------------
# context and git
# ---------------------------------------------------------------------------
def context_percent(data):
    cw = data.get("context_window")
    if not isinstance(cw, dict):
        return None
    pct = num(cw.get("used_percentage"))
    if pct is not None:
        return max(0.0, pct)
    size = num(cw.get("context_window_size"))
    cu = cw.get("current_usage")
    if size and size > 0 and isinstance(cu, dict):
        used = sum(nonneg(cu.get(k)) or 0 for k in
                   ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        if used > 0:
            return used * 100.0 / size
    return None  # null before the first response and right after /compact


def git_branch(start):
    """Branch from .git/HEAD without running git. Handles linked worktrees."""
    if not start:
        return None
    d = os.path.abspath(start)
    gitdir = None
    for _ in range(64):
        g = os.path.join(d, ".git")
        if os.path.isdir(g):
            gitdir = g
            break
        if os.path.isfile(g):
            with open(g, "r", encoding="utf-8", errors="replace") as f:
                line = f.read(4096).strip()
            if not line.startswith("gitdir:"):
                return None
            p = line[len("gitdir:"):].strip()
            gitdir = p if os.path.isabs(p) else os.path.normpath(os.path.join(d, p))
            break
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent
    if not gitdir:
        return None
    with open(os.path.join(gitdir, "HEAD"), "r", encoding="utf-8", errors="replace") as f:
        head = f.read(1024).strip()
    if head.startswith("ref:"):
        ref = head[4:].strip()
        return ref[len("refs/heads/"):] if ref.startswith("refs/heads/") else ref
    if re.fullmatch(r"[0-9a-f]{40,64}", head):
        return head[:7]  # detached HEAD
    return None


# ---------------------------------------------------------------------------
# budget: config and incremental ledger scan
# ---------------------------------------------------------------------------
def load_config(data_dir, cap_override):
    """Mirror of the spend tracker's config rules. Returns (cfg or None, error or None)."""
    raw = {}
    path = os.path.join(data_dir, "config.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            return None, "config"
    except FileNotFoundError:
        raw = None
    except (OSError, ValueError):
        return None, "config"
    if raw is None and cap_override is None:
        return None, None  # no budget configured: hide the segment
    raw = raw or {}
    cap = num(cap_override) if cap_override is not None else num(raw.get("monthly_cap_usd"))
    if cap is None or cap <= 0:
        return None, "config"
    t = dict(DEFAULT_THRESHOLDS)
    if isinstance(raw.get("thresholds"), dict):
        t.update(raw["thresholds"])
    for k in DEFAULT_THRESHOLDS:
        v = num(t.get(k))
        if v is None or v <= 0 or v > 2:
            return None, "config"
        t[k] = v
    if not (t["info"] < t["warning"] < t["critical"] <= t["hard_stop"]):
        return None, "config"
    return {"cap": cap, "thresholds": t, "include_llm_sessions": raw.get("include_llm_sessions") is True}, None


def tokens_total(o):
    src = o.get("tokens") if isinstance(o.get("tokens"), dict) else o

    def g(*ks):
        for k in ks:
            n = nonneg(src.get(k))
            if n is not None:
                return n
        return 0.0

    cw1h = g("cache_write_1h", "cache_creation_1h")
    cw5m = g("cache_write_5m", "cache_creation_5m")
    cw_all = g("cache_write", "cache_write_tokens", "cache_creation_input_tokens")
    return (g("input", "input_tokens") + g("output", "output_tokens") + (cw5m or max(0.0, cw_all - cw1h))
            + cw1h + g("cache_read", "cache_read_tokens", "cache_read_input_tokens"))


def kind_of(o):
    k = o.get("kind")
    if isinstance(k, str):
        return k
    if o.get("session_id") or o.get("sessionId"):
        return "session"
    if o.get("provider") or o.get("tool") or "amount_usd" in o:
        return "api"
    return None


def apply_row(state, o, lineno, month_start, month_end):
    """Fold one ledger row into the month state, with the spend tracker's semantics:
    session rows are cumulative (latest by ts wins, never summed), api rows add up,
    status rows void or refund an api row by id."""
    kind = kind_of(o)
    ts = parse_ts(o)
    if kind == "session":
        sid = str(o.get("session_id") or o.get("sessionId") or "")
        if not sid or ts is None or ts < month_start:
            return
        cost = nonneg(first_present(o, "cost_usd", "estimated_cost_usd", "total_cost_usd"))
        if cost == 0 and tokens_total(o) > 0:
            cost = None  # zero cost with tokens: needs a price table, so unavailable here
        prev = state["sessions"].get(sid)
        if prev is None or ts >= prev[0]:
            state["sessions"][sid] = [ts, cost]
    elif kind == "api":
        if ts is None or ts < month_start or ts >= month_end:
            return
        rid = str(o.get("id")) if o.get("id") else "line-%d" % lineno
        state["api"].append([rid, ts, nonneg(first_present(o, "amount_usd", "cost_usd"))])
    elif kind == "status":
        ref = str(o.get("ref") or "")
        if not ref or ts is None:
            return
        prev = state["status"].get(ref)
        if prev is None or ts >= prev[0]:
            state["status"][ref] = [ts, str(o.get("status") or "").lower()]


def scan_ledger(ledger, cache_path, month_key, month_start, month_end):
    """Incremental scan: the ledger is append-only, so only bytes after the cached
    offset are parsed. Returns (state, caught_up, changed); state is None when there
    is no ledger."""
    try:
        st = os.stat(ledger)
    except FileNotFoundError:
        return None, True, False
    state = None
    try:
        with open(cache_path, "r", encoding="utf-8") as f:
            c = json.load(f)
        well_formed = (isinstance(c.get("offset"), int) and isinstance(c.get("lines"), int)
                       and isinstance(c.get("sessions"), dict) and isinstance(c.get("api"), list)
                       and isinstance(c.get("status"), dict))
        if (well_formed and c.get("v") == CACHE_VERSION and c.get("ledger") == ledger and c.get("ino") == st.st_ino
                and c.get("dev") == st.st_dev and c.get("month") == month_key and 0 <= c["offset"] <= st.st_size):
            state = c
    except (OSError, ValueError, AttributeError, TypeError):
        state = None
    fresh = state is None
    if fresh:
        state = {"v": CACHE_VERSION, "ledger": ledger, "ino": st.st_ino, "dev": st.st_dev, "month": month_key,
                 "offset": 0, "lines": 0, "sessions": {}, "api": [], "status": {}}
    if state["offset"] == st.st_size:
        return state, True, fresh
    with open(ledger, "rb") as f:
        f.seek(state["offset"])
        chunk = f.read(MAX_SCAN)
    end = chunk.rfind(b"\n")
    if end < 0:
        if len(chunk) < MAX_SCAN:
            return state, True, fresh  # one unterminated row: wait for the writer to finish it
        state["offset"] += len(chunk)  # a single oversized line: skip it rather than stall
        return state, False, True
    body = chunk[: end + 1]
    lineno = state["lines"]
    for raw in body.split(b"\n")[:-1]:
        lineno += 1
        if not raw.strip():
            continue
        try:
            o = json.loads(raw.decode("utf-8", errors="replace"))
        except ValueError:
            continue
        if isinstance(o, dict):
            apply_row(state, o, lineno, month_start, month_end)
    state["offset"] += len(body)
    state["lines"] = lineno
    return state, state["offset"] >= st.st_size, True


def budget_numbers(state, cfg, month_end, session_id, live_cost):
    counted = 0.0
    lower_bound = False
    for rid, _ts, cost in state["api"]:
        stt = state["status"].get(rid)
        if stt and stt[1] in VOID_STATUSES:
            continue
        if cost is None:
            lower_bound = True
        else:
            counted += cost
    if cfg["include_llm_sessions"]:
        seen_live = False
        for sid, (ts, cost) in state["sessions"].items():
            if ts >= month_end:
                continue
            if session_id and sid == session_id and live_cost is not None:
                cost = max(cost or 0.0, live_cost)  # the ledger lags the live session
                seen_live = True
            if cost is None:
                lower_bound = True
            else:
                counted += cost
        if not seen_live and live_cost is not None:
            counted += live_cost
    util = counted / cfg["cap"]
    t = cfg["thresholds"]
    level = ("HARD_STOP" if util >= t["hard_stop"] else "CRITICAL" if util >= t["critical"]
             else "WARNING" if util >= t["warning"] else "INFO" if util >= t["info"] else "OK")
    return counted, util, level, lower_bound


# ---------------------------------------------------------------------------
# plan limits (5 hour and 7 day windows), cache countdown, context forecast
# ---------------------------------------------------------------------------
def fmt_reset(epoch, now):
    """Local reset time: HH:MM today, else 'Mon HH:MM'. Epoch seconds from the harness."""
    t = nonneg(epoch)
    if t is None:
        return None
    try:
        lt = time.localtime(t)
        same_day = time.strftime("%Y%m%d", lt) == time.strftime("%Y%m%d", time.localtime(now))
        return time.strftime("%H:%M" if same_day else "%a %H:%M", lt)
    except (OverflowError, OSError, ValueError):
        return None


def limit_segments(data, now, use_color):
    """5h and 7d usage from rate_limits. Absent for API keys, the free plan and before
    the first response: then nothing is shown (unknown is not 0%)."""
    rl = data.get("rate_limits")
    if not isinstance(rl, dict):
        return []
    segs = []
    for key, label in (("five_hour", "5h"), ("seven_day", "7d")):
        w = rl.get(key)
        pct = num(w.get("used_percentage")) if isinstance(w, dict) else None
        if pct is None:
            continue
        pct = max(0.0, pct)
        text = "%s %d%%" % (label, round(pct))
        reset = fmt_reset(w.get("resets_at"), now)
        if reset:
            text += " (resets %s)" % reset
        color = "red" if pct >= 80 else "yellow" if pct >= 50 else None
        segs.append(paint(text, color, use_color))
    return segs


def resolve_ttl(opt, data):
    """Returns (seconds, source). Order mirrors the Claude Code docs as of 2026-10; the
    status JSON field prompt_cache.ttl, when the harness provides it, wins over inference."""
    if opt in ("5m", "1h"):
        return (300 if opt == "5m" else 3600), "option"
    pc = data.get("prompt_cache")
    if isinstance(pc, dict) and pc.get("ttl") in ("5m", "1h"):
        return (300 if pc["ttl"] == "5m" else 3600), "status json"
    env = os.environ
    if str(env.get("FORCE_PROMPT_CACHING_5M", "")).lower() in ("1", "true"):
        return 300, "FORCE_PROMPT_CACHING_5M"
    if env.get("CLAUDE_CODE_PROMPT_CACHE_TTL") in ("5m", "1h"):
        v = env["CLAUDE_CODE_PROMPT_CACHE_TTL"]
        return (300 if v == "5m" else 3600), "CLAUDE_CODE_PROMPT_CACHE_TTL"
    if str(env.get("ENABLE_PROMPT_CACHING_1H", "")).lower() in ("1", "true"):
        return 3600, "ENABLE_PROMPT_CACHING_1H"
    rl = data.get("rate_limits")
    if isinstance(rl, dict) and any(isinstance(rl.get(k), dict) for k in ("five_hour", "seven_day")):
        full = any(isinstance(rl.get(k), dict) and (num(rl[k].get("used_percentage")) or 0) >= 100
                   for k in ("five_hour", "seven_day"))
        return (300, "plan exhausted") if full else (3600, "subscription")
    return 300, "default"


def last_request(transcript):
    """(epoch seconds, prompt tokens, cache read+write tokens) of the last assistant row
    in the transcript tail, or None. Reads at most TAIL_BYTES from the end; local file only."""
    if not isinstance(transcript, str) or not transcript:
        return None
    path = os.path.expanduser(transcript)
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - TAIL_BYTES))
        tail = f.read()
    for raw in reversed(tail.split(b"\n")):
        if b'"usage"' not in raw:
            continue
        try:
            o = json.loads(raw.decode("utf-8", errors="replace"))
        except ValueError:
            continue
        msg = o.get("message") if isinstance(o, dict) else None
        usage = msg.get("usage") if isinstance(msg, dict) else None
        ts = parse_iso(o.get("timestamp")) if isinstance(o, dict) else None
        if not isinstance(usage, dict) or ts is None or o.get("isSidechain") is True:
            continue
        rd = nonneg(usage.get("cache_read_input_tokens")) or 0.0
        wr = nonneg(usage.get("cache_creation_input_tokens")) or 0.0
        fresh = nonneg(usage.get("input_tokens")) or 0.0
        return ts, rd + wr + fresh, rd + wr
    return None


def cache_segment(data, opts, now, use_color, explain):
    """Countdown to the prompt cache lapsing. The transcript timestamp is when the reply
    was written, a little after the request started, so the countdown reads slightly long."""
    try:
        req = last_request(data.get("transcript_path"))
    except OSError:
        req = None
    if req is None:
        return paint("cache --", "dim", use_color)
    ts, prompt, cached = req
    if cached <= 0:
        return paint("cache --", "dim", use_color)
    ttl, source = resolve_ttl(opts["cache-ttl"], data)
    left = ts + ttl - now
    explain.update({"cache_ttl_s": ttl, "cache_ttl_source": source, "cache_left_s": round(left, 1),
                    "cache_prompt_tokens": prompt})
    if left > 0:
        text = "cache %d:%02d" % (int(left) // 60, int(left) % 60)
        return paint(text, "yellow" if left <= 60 else None, use_color)
    if prompt >= 100000:
        return paint("cache expired: /compact before the next turn", "red", use_color)
    return paint("cache expired", "dim", use_color)


def forecast_segment(session_id, pct, opts, cache_dir, use_color, explain):
    """Turns left until context reaches --compact-at, from the growth of the last samples.
    Needs at least 3 distinct samples with a rising trend; otherwise nothing is shown."""
    if pct is None or not session_id or not SID_RE.match(session_id):
        return None
    target = num(opts["compact-at"]) or 90.0
    path = os.path.join(cache_dir, "ctx-%s.json" % session_id)
    hist = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        hist = [x for x in raw if isinstance(x, (int, float)) and not isinstance(x, bool)] if isinstance(raw, list) else []
    except (OSError, ValueError):
        hist = []
    if not hist or abs(hist[-1] - pct) > 1e-9:
        if hist and pct < hist[-1] - 5:
            hist = []  # context shrank (/compact or /clear): start over
        hist = (hist + [pct])[-8:]
        try:
            os.makedirs(cache_dir, mode=0o700, exist_ok=True)
            atomic_write(path, json.dumps(hist))
        except OSError:
            pass
    deltas = [b - a for a, b in zip(hist, hist[1:]) if b > a]
    explain["forecast_samples"] = len(hist)
    if len(hist) < 3 or not deltas or pct >= target:
        return None
    rate = sum(deltas) / len(deltas)
    turns = int(math.ceil((target - pct) / rate))
    explain["forecast_turns"] = turns
    return paint("~%d turns to %d%%" % (turns, round(target)), "yellow" if turns <= 5 else "dim", use_color)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def paint(text, color, use_color):
    return COLORS[color] + text + RESET if use_color and color else text


def write_bridge(session_id, cost, now):
    if not session_id or not SID_RE.match(session_id) or cost is None:
        return
    path = os.path.join(tempfile.gettempdir(), "harness-cost-%s.json" % session_id)
    atomic_write(path, json.dumps({"ts": int(now), "cost_usd": round(cost, 6)}))


def render(data, opts, explain):
    use_color = not opts["plain"] and not os.environ.get("NO_COLOR")
    now = parse_iso(opts["now"]) if opts["now"] else None
    now = now if now is not None else time.time()
    segs = []

    if opts["show-model"]:
        model = data.get("model") if isinstance(data.get("model"), dict) else {}
        name = model.get("display_name") or model.get("id")
        if name:
            segs.append("[%s]" % clean(name, 24))

    hide = opts["hide"]
    pct = context_percent(data)
    explain["context_pct"] = pct
    if "ctx" in hide:
        pass
    elif pct is None:
        segs.append(paint("ctx --", "dim", use_color))
    else:
        color = "red" if pct >= 90 else "yellow" if pct >= 70 else "green"
        segs.append(paint("ctx %d%%" % round(pct), color, use_color))

    cache_dir = os.path.expanduser(opts["cache-dir"] or "~/.cache/statusline-cost-meter")
    if opts["forecast"] and "ctx" not in hide:
        try:
            fc = forecast_segment(data.get("session_id") if isinstance(data.get("session_id"), str) else None,
                                  pct, opts, cache_dir, use_color, explain)
        except Exception:
            fc = None
        if fc:
            segs.append(fc)

    cost_obj = data.get("cost") if isinstance(data.get("cost"), dict) else {}
    live_cost = nonneg(cost_obj.get("total_cost_usd"))
    explain["session_cost_usd"] = live_cost
    if live_cost is not None and "cost" not in hide:
        segs.append(usd(live_cost))
    session_id = data.get("session_id") if isinstance(data.get("session_id"), str) else None

    if "limits" not in hide:
        segs.extend(limit_segments(data, now, use_color))
    if opts["cache"]:
        try:
            segs.append(cache_segment(data, opts, now, use_color, explain))
        except Exception:
            pass

    if opts["bridge"]:
        try:
            write_bridge(session_id, live_cost, now)
            explain["bridge"] = "written" if session_id and live_cost is not None else "skipped"
        except OSError as e:
            explain["bridge"] = "error: %s" % e.__class__.__name__

    data_dir = os.path.expanduser(opts["dir"] or os.environ.get("SPEND_DIR") or "~/.claude/spend")
    cfg, cfg_err = (None, None) if "budget" in hide else load_config(data_dir, opts["cap"])
    explain["config"] = cfg if cfg else cfg_err
    if cfg_err:
        segs.append(paint("budget: config?", "yellow", use_color))
    elif cfg:
        month_key, m_start, m_end = month_bounds(now)
        ledger = os.path.abspath(os.path.join(data_dir, "ledger.jsonl"))
        cache_path = os.path.join(cache_dir, "cache-%s.json" % hashlib.sha1(ledger.encode()).hexdigest()[:16])
        state, caught_up, changed = scan_ledger(ledger, cache_path, month_key, m_start, m_end)
        explain.update({"month": month_key, "ledger": ledger, "caught_up": caught_up, "cache_written": False})
        if state is None:
            segs.append(paint("budget n/a", "dim", use_color))  # no ledger: spend is unknown, not zero
        else:
            if changed:
                try:
                    os.makedirs(cache_dir, mode=0o700, exist_ok=True)
                    atomic_write(cache_path, json.dumps(state, separators=(",", ":")))
                    explain["cache_written"] = True
                except OSError:
                    pass
            counted, util, level, lower = budget_numbers(state, cfg, m_end, session_id, live_cost)
            explain.update({"counted_usd": round(counted, 6), "utilization_pct": round(util * 100, 2),
                            "level": level, "lower_bound": lower})
            text = "budget %s%d%% of %s" % (">=" if lower else "", math.floor(util * 100), cap_str(cfg["cap"]))
            if not caught_up:
                text += " ..."
            color = {"HARD_STOP": "bold_red", "CRITICAL": "red", "WARNING": "yellow"}.get(level)
            if level == "HARD_STOP":
                text += " STOP"
            segs.append(paint(text, color, use_color))

    ws = data.get("workspace") if isinstance(data.get("workspace"), dict) else {}
    cwd = ws.get("current_dir") or data.get("cwd") or os.getcwd()
    try:
        branch = None if "git" in hide else git_branch(cwd)
    except OSError:
        branch = None
    if branch:
        segs.append("git:" + clean(branch))
    return " | ".join(segs)


def main():
    t0 = time.perf_counter()
    opts = parse_args(sys.argv[1:])
    explain = {}
    try:
        raw = sys.stdin.read(MAX_STDIN)
        data = json.loads(raw) if raw.strip() else {}
        if not isinstance(data, dict):
            data = {}
    except (ValueError, OSError):
        data = {}
    try:
        line = render(data, opts, explain)
    except Exception as e:  # never break the prompt
        explain["error"] = e.__class__.__name__
        line = "ctx --"
    sys.stdout.write(line.replace("\n", " ") + "\n")
    if opts["explain"]:
        explain["elapsed_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        sys.stderr.write(json.dumps(explain, indent=1, default=str) + "\n")


if __name__ == "__main__":
    main()
