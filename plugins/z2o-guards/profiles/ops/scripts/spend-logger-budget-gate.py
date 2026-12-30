#!/usr/bin/env python3
"""spend-logger-budget-gate: write session cost to the spend ledger and gate paid calls.

Events (one script, three hook entries; see hooks/parts/spend-logger-budget-gate/hook.json):
  Stop (async)   Append ONE cumulative session snapshot to <dir>/ledger.jsonl: usage read from the
                 session transcript plus its subagent transcripts, de-duplicated per API response
                 (requestId, else message.id) and per entry uuid, split per model. Cost basis, best
                 first: harness (a fresh <tmp>/harness-cost-<session_id>.json written by a status
                 line bridge, at most 300 s old), table (a dated <dir>/prices.json), else unknown
                 (cost_usd null, never 0). A write failure never blocks session shutdown.
  PreToolUse     For a call listed in <dir>/gate.json (a paid tool or an expensive skill) run
                 `node spend.mjs check --json --plus <estimate>` and decide:
                   HARD_STOP (now or after this call)    -> deny, with the numbers
                   state unknown (no config, no ledger,
                     spend tool missing, any error)      -> ask
                   CRITICAL                              -> ask
                   WARNING                               -> allow, warning shown to user and model
                   expensive skill, any level            -> ask, with the estimate
                 Bash and WebFetch count as a paid call only when a URL (an argument of an HTTP
                 client command such as curl or wget, or the WebFetch url) names a host in
                 paid_hosts and matches none of free_patterns; a shell line is checked one
                 command at a time (split on &&, ||, ;, | and newlines). Mentions in grep, git
                 or echo lines do not count.
                 A Bash line is also a paid call when one of its commands (not a reader such as cat,
                 grep, ls, which, git or echo) matches a paid_commands pattern (gate.json) or a
                 profile budget.paid_cli_patterns[] entry and none of its free_args (--help and
                 --version are always free). An MCP call is paid when its server matches a profile
                 budget.paid_mcp_servers[] entry: every operation of a "paid" server except free_ops,
                 only paid_ops of a "free" one. The server is compared as _lower_snake_ (so "_acme_seo_"
                 matches mcp__acme-seo__x and mcp__AcmeSeo__x).
                 Anything not listed is ignored (unlisted means free). At HARD_STOP the decision is the
                 profile's budget.on_cap (deny by default, ask when the person chose it).
                 When the profile sets budget.legacy_file, that file ({monthly_cap_usd, alert_thresholds,
                 entries[{period, amount_usd}]}) is the budget source instead of spend.mjs: this month's
                 entries plus the Jev router USD of the month (engine.jsonl) plus the estimate give
                 HARD_STOP at budget.stop_pct (100), WARNING at alert_thresholds[0] (else budget.warn_pct,
                 80); a missing, broken or capless file, entries that are not a list of objects, a
                 this-month amount, cap or threshold that is not a finite number, or an unreadable Jev log
                 is state unknown (never counted as 0). Parsing is the profile reader's budget_month();
                 session-lifecycle-hooks.py reads the same sum through legacy_budget() here.
                 Every ask becomes deny in an unattended run (_am_mode.attended() False: nobody can
                 confirm) and in a subagent (agent_id set) unless MASTER_GUARD_SUBAGENT_ASK=ask.
                 Ask and deny decisions go to tamper-evident-audit-log.py beside this script when it is
                 installed (kind, provider, level; no content), best effort, so a deny feeds its circuit breaker.
  PostToolUse    A completed listed call with a known estimate appends one `api` row
                 (cost_basis estimated). Without an estimate nothing is written and the model is
                 reminded to record the real amount with `spend add`.

The hook never creates the ledger: `spend.mjs budget set --cap N --yes` initialises config and
ledger, so "unknown" can never be mistaken for "zero spent".

Files (directory: $SPEND_DIR, default ~/.claude/spend; shared with the spend-budget-tracker skill)
  config.json   cap and thresholds (tracker owns it)
  ledger.jsonl  append-only rows, schema in the tracker's references/ledger-schema.md
  prices.json   optional dated token prices (tracker format)
  gate.json     which calls are paid (this hook reads it; you write it):
    {"spend_tool": "/abs/path/spend.mjs",              (optional, else auto-located)
     "paid_tools": [{"tool": "^mcp__acme-images__generate", "provider": "acme-images",
                     "estimate_usd": 0.04, "units_field": "num_images", "unit_name": "images"}],
     "expensive_skills": [{"skill": "deep-research", "estimate_usd": 2.0}],
     "paid_hosts": {"api.acme-data.com": "acme-data"},
     "free_patterns": ["/v1/(?:locations|languages)(?:[?#]|$)"]}
    `tool` is a regex searched in the tool name; `skill` is a regex that must match the whole skill
    name. `estimate_usd` is per unit; units come from tool_input[units_field] (default 1).
    `paid_hosts` maps a host (it also covers its subdomains) to a provider name, or to an object like
    a paid_tools entry ({"provider", "estimate_usd"}). `free_patterns` are regexes searched in such a
    URL; a match marks a free reference endpoint. Neither has a default: without paid_hosts no curl or
    WebFetch call is gated, without free_patterns every call to a listed host is paid.
    Omit estimate_usd when the price is unknown: the gate then checks the cap without a pending
    amount and the model is asked to record the real cost afterwards.

Profile (~/.config/zero-to-one-os/profile.json, read through _am_profile.py): budget.paid_cli_patterns[],
budget.paid_mcp_servers[], budget.on_cap and budget.commands.record (the command named in the reminder).
Branch ids for gates.disabled[]: spend-logger-budget-gate.paid-cli, spend-logger-budget-gate.paid-mcp.
gate.json "paid_commands": [{"pattern": REGEX, "provider": NAME, "free_args": [REGEX], "estimate_usd": N}].

Environment
  MASTER_SPEND_GATE_OFF=1   disable the hook
  SPEND_DIR=PATH            data directory
  SPEND_TOOL=PATH           explicit path to spend.mjs

Commands
  (no arguments)                     hook mode: hook JSON on stdin; internal errors exit 0 (fail-open)
  suggest TOOLS.json [--marker TXT]  read [{"name","description"}] and print paid_tools entries for the
                                     tools whose description contains the marker (default: "COST WARNING")
  --self-test                        offline tests in a temp directory; exit 0 when all pass

Requirements: python3 (standard library only), node 18+ for the gate (spend.mjs). No network.
"""

import importlib.util
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

MAX_STDIN = 1024 * 1024
HARNESS_MAX_AGE_S = 300
SID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
TOKEN_KEYS = ("input", "output", "cache_write_5m", "cache_write_1h", "cache_read")
SPEND_REL = os.path.join("core", "library", "maliyet-gozlem", "spend-budget-tracker", "scripts", "spend.mjs")


# --------------------------------------------------------------------------- profile
_PROFILE = {}


def profile_module():
    """The vendored reader _am_profile.py beside this script, loaded once; None when it cannot load."""
    if "mod" not in _PROFILE:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_am_profile.py")
        try:
            spec = importlib.util.spec_from_file_location("am_profile", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        except Exception:
            mod = None
        _PROFILE["mod"] = mod
    return _PROFILE["mod"]


def profile_values():
    """Resolved profile through the vendored reader, loaded once; {} when it is missing or broken."""
    if "values" not in _PROFILE:
        mod = profile_module()
        try:
            vals = mod.load() if mod else {}
        except Exception:
            vals = {}
        _PROFILE["values"] = vals if isinstance(vals, dict) else {}
    return _PROFILE["values"]


def gate_disabled(branch_id):
    try:
        return branch_id in ((profile_values().get("gates") or {}).get("disabled") or [])
    except Exception:
        return False


def budget_profile():
    b = profile_values().get("budget")
    return b if isinstance(b, dict) else {}


def effective_gate(gate):
    """gate.json merged with the profile's paid lists; None when nothing is listed anywhere."""
    b = budget_profile()
    cli = [] if gate_disabled("spend-logger-budget-gate.paid-cli") else list(b.get("paid_cli_patterns") or [])
    mcp = [] if gate_disabled("spend-logger-budget-gate.paid-mcp") else list(b.get("paid_mcp_servers") or [])
    if gate is None and not cli and not mcp:
        return None
    g = dict(gate or {})
    g["_profile_commands"] = [x if isinstance(x, dict) else {"pattern": x} for x in cli if isinstance(x, (dict, str))]
    g["_profile_servers"] = [x if isinstance(x, dict) else {"match": x} for x in mcp if isinstance(x, (dict, str))]
    return g


# --------------------------------------------------------------------------- paths and files
def data_dir():
    return os.path.abspath(os.environ.get("SPEND_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "spend"))


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def append_rows(d, rows):
    """One write per call, O_APPEND, mode 0600; repairs a torn last line; refuses symlinks."""
    if not rows:
        return
    path = os.path.join(d, "ledger.jsonl")
    if os.path.islink(path):
        raise OSError("ledger is a symlink")
    prefix = ""
    try:
        size = os.stat(path).st_size
        if size > 0:
            with open(path, "rb") as f:
                f.seek(size - 1)
                if f.read(1) != b"\n":
                    prefix = "\n"
    except FileNotFoundError:
        pass
    payload = prefix + "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n"
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, payload.encode("utf-8"))
    finally:
        os.close(fd)


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ledger_ready(d):
    return os.path.isfile(os.path.join(d, "ledger.jsonl")) and os.path.isfile(os.path.join(d, "config.json"))


# --------------------------------------------------------------------------- transcript usage
def num(v):
    try:
        n = float(v)
    except (TypeError, ValueError):
        return 0
    return n if n == n and n >= 0 else 0


def max_merge(a, b):
    if a is None:
        return b
    out = dict(a)
    for k, v in b.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            out[k] = max(num(out.get(k)), num(v))
        elif isinstance(v, dict):
            out[k] = max_merge(out.get(k) if isinstance(out.get(k), dict) else None, v)
    return out


def usage_tokens(u):
    cc = u.get("cache_creation") if isinstance(u.get("cache_creation"), dict) else None
    c1h = num(cc.get("ephemeral_1h_input_tokens")) if cc else 0
    c5m = num(cc.get("ephemeral_5m_input_tokens")) if cc else num(u.get("cache_creation_input_tokens"))
    return {
        "input": int(num(u.get("input_tokens"))),
        "output": int(num(u.get("output_tokens"))),
        "cache_write_5m": int(c5m),
        "cache_write_1h": int(c1h),
        "cache_read": int(num(u.get("cache_read_input_tokens"))),
    }


def transcript_files(transcript_path):
    """Parent transcript first, then subagent transcripts under <stem>/ (replayed uuids belong to the parent)."""
    files = [transcript_path]
    stem = transcript_path[:-6] if transcript_path.endswith(".jsonl") else transcript_path
    if os.path.isdir(stem):
        for root, _dirs, names in os.walk(stem):
            for n in sorted(names):
                if n.endswith(".jsonl"):
                    files.append(os.path.join(root, n))
    return files


def session_usage(transcript_path):
    seen_uuid = set()
    responses = {}
    for p in transcript_files(transcript_path):
        try:
            f = open(p, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with f:
            for n, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(e, dict):
                    continue
                uid = e.get("uuid")
                if uid:
                    if uid in seen_uuid:
                        continue
                    seen_uuid.add(uid)
                msg = e.get("message")
                if e.get("type") != "assistant" or not isinstance(msg, dict) or not isinstance(msg.get("usage"), dict):
                    continue
                key = e.get("requestId") or msg.get("id") or "%s:%s" % (p, n)
                prev = responses.get(key)
                responses[key] = {
                    "usage": max_merge(prev["usage"] if prev else None, msg["usage"]),
                    "model": msg.get("model") or (prev["model"] if prev else None) or "(unknown model)",
                }
    by_model = {}
    for r in responses.values():
        if r["model"] == "<synthetic>":
            continue
        t = usage_tokens(r["usage"])
        cur = by_model.setdefault(r["model"], {k: 0 for k in TOKEN_KEYS})
        for k in TOKEN_KEYS:
            cur[k] += t[k]
    return by_model


def total_tokens(t):
    return sum(int(t.get(k, 0) or 0) for k in TOKEN_KEYS)


# --------------------------------------------------------------------------- pricing
def load_prices(d):
    try:
        p = read_json(os.path.join(d, "prices.json"))
    except (OSError, ValueError):
        return None
    if not isinstance(p, dict) or not isinstance(p.get("models"), dict):
        return None
    try:
        datetime.strptime(str(p.get("as_of")), "%Y-%m-%d")
    except ValueError:
        return None
    return p


def rate_for(prices, model):
    models = prices["models"]
    if model in models:
        return models[model]
    best = None
    for k in models:
        if model.startswith(k) and (best is None or len(k) > len(best)):
            best = k
    return models[best] if best else None


def price_tokens(t, rate):
    total = 0.0
    if not isinstance(rate, dict):
        return None
    for k in TOKEN_KEYS:
        if not t.get(k):
            continue
        r = rate.get(k)
        if isinstance(r, bool) or not isinstance(r, (int, float)) or r < 0:
            return None  # a needed rate is missing: unpriced, never zero
        total += t[k] * r / 1e6
    return total


def price_by_model(by_model, prices):
    total, priced, unpriced = 0.0, 0, []
    for m, t in by_model.items():
        if not total_tokens(t):
            continue
        r = rate_for(prices, m)
        c = price_tokens(t, r) if r else None
        if c is None:
            unpriced.append(m)
        else:
            total += c
            priced += 1
    return (total if priced else None), unpriced


def harness_cost(sid, tmpdir=None):
    try:
        p = os.path.join(tmpdir or tempfile.gettempdir(), "harness-cost-%s.json" % sid)
        o = read_json(p)
        if not isinstance(o, dict):
            return None
        ts, cost = float(o["ts"]), float(o["cost_usd"])
        age = time.time() - ts
        if cost < 0 or age < -5 or age > HARNESS_MAX_AGE_S:
            return None
        return cost
    except (OSError, ValueError, KeyError, TypeError):
        return None


# --------------------------------------------------------------------------- Stop
def handle_stop(payload, d=None, tmpdir=None):
    d = d or data_dir()
    sid = payload.get("session_id")
    tp = payload.get("transcript_path")
    if not isinstance(sid, str) or not SID_RE.match(sid) or not isinstance(tp, str) or not os.path.isfile(tp):
        return
    if not ledger_ready(d):
        return
    by_model = session_usage(tp)
    totals = {k: sum(t[k] for t in by_model.values()) for k in TOKEN_KEYS}
    if not total_tokens(totals):
        return
    state_dir = os.path.join(d, ".hook-state")
    state_file = os.path.join(state_dir, sid + ".json")
    try:
        last = read_json(state_file)
    except (OSError, ValueError):
        last = None
    if isinstance(last, dict) and last.get("tokens") == totals:
        return  # nothing new since the last snapshot
    cost, basis, as_of, unpriced = None, None, None, []
    hc = harness_cost(sid, tmpdir)
    if hc is not None:
        cost, basis = round(hc, 6), "harness"
    else:
        prices = load_prices(d)
        if prices:
            usd, unpriced = price_by_model(by_model, prices)
            if usd is not None:
                cost, basis, as_of = round(usd, 6), "table", prices["as_of"]
        else:
            unpriced = [m for m, t in by_model.items() if total_tokens(t)]
    dom = max(by_model.items(), key=lambda kv: total_tokens(kv[1]))[0]
    row = {
        "kind": "session", "ts": now_iso(), "session_id": sid, "source": "hook",
        "model": dom, "by_model": by_model, "tokens": totals,
        "cost_usd": cost, "cost_basis": basis, "price_as_of": as_of, "unpriced_models": unpriced,
    }
    append_rows(d, [row])
    try:
        os.makedirs(state_dir, mode=0o700, exist_ok=True)
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump({"tokens": totals}, f)
    except OSError:
        pass


# --------------------------------------------------------------------------- gate
def load_gate(d):
    """Return (gate_dict or None, error string or None)."""
    try:
        g = read_json(os.path.join(d, "gate.json"))
    except (OSError, ValueError):
        return None, "gate.json is not valid JSON"
    if g is None:
        return None, None
    if not isinstance(g, dict):
        return None, "gate.json must be a JSON object"
    return g, None


def segments_of(command):
    """The single commands of a shell line: split on &&, ||, ;, | and newlines."""
    return [part.strip() for part in re.split(r"&&|\|\||[;|\n]", command) if part.strip()]


NET_CLIENTS = {"curl", "wget", "http", "https", "xh", "httpie", "aria2c"}


def is_net_client(segment):
    """True when the command word (after VAR=value, sudo, env, command) is an HTTP client."""
    for word in segment.split():
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", word) or word in ("sudo", "env", "command", "exec"):
            continue
        return os.path.basename(word.strip("\"'")) in NET_CLIENTS
    return False


def searches(pattern, text):
    try:
        return re.search(pattern, text) is not None
    except (re.error, TypeError):
        return False


def match_host(gate, tool_name, tool_input):
    """A Bash or WebFetch call that reaches a paid_hosts host on a non-free URL, else None."""
    hosts = gate.get("paid_hosts")
    if not isinstance(hosts, dict) or not isinstance(tool_input, dict):
        return None
    hosts = {str(h).strip().lower(): ent for h, ent in hosts.items() if str(h).strip()}
    if tool_name == "WebFetch":
        tokens = [str(tool_input.get("url") or "")]
    elif tool_name == "Bash":
        command = str(tool_input.get("command") or "")
        low = command.lower()
        if not any(h in low for h in hosts):
            return None  # fast path: most shell lines name no paid host
        tokens = [t.strip("\"'") for seg in segments_of(command) if is_net_client(seg) for t in seg.split()]
    else:
        return None
    free = gate.get("free_patterns") if isinstance(gate.get("free_patterns"), list) else []
    for tok in tokens:
        for host, ent in hosts.items():
            if not re.search(r"(?:^|://|@)%s(?:[:/?#]|$)" % re.escape(host), tok, re.I):
                continue
            if any(searches(p, tok) for p in free):
                continue
            ent = ent if isinstance(ent, dict) else {"provider": ent}
            return call_info("host", "%s:%s" % (tool_name, host), ent.get("provider") or host, ent, tool_input)
    return None


READER_WORDS = {"cat", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg", "ag", "ls", "which", "type",
                "file", "wc", "stat", "echo", "printf", "git", "man", "find", "du", "diff", "awk", "sed", "whereis",
                "readlink", "realpath", "basename", "dirname", "test", "["}
ALWAYS_FREE_ARGS = (r"(?:^|\s)(?:--help|-h|--version|-V)(?:\s|$)",)
SEG_SKIP = ("sudo", "env", "command", "exec", "nohup", "time", "nice")


def first_word(segment):
    for word in segment.split():
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", word) or word in SEG_SKIP:
            continue
        return os.path.basename(word.strip("\"'(")) or None
    return None


def match_command(gate, tool_input):
    """A Bash line whose command matches paid_commands (gate.json) or the profile's paid_cli_patterns."""
    entries = [e for e in (gate.get("paid_commands") or []) if isinstance(e, dict)] + list(gate.get("_profile_commands") or [])
    if not entries or not isinstance(tool_input, dict):
        return None
    command = str(tool_input.get("command") or "")
    for seg in segments_of(command):
        w = first_word(seg)
        if not w or w in READER_WORDS:
            continue
        for ent in entries:
            pat = ent.get("pattern")
            if not pat or not searches(pat, seg):
                continue
            free = list(ALWAYS_FREE_ARGS) + [x for x in (ent.get("free_args") or []) if isinstance(x, str)]
            if any(searches(x, seg) for x in free):
                continue
            prov = ent.get("provider") or ent.get("category") or w
            return call_info("command", "Bash:%s" % w, prov, ent, tool_input)
    return None


def server_token(server):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", server).lower()
    return "_" + re.sub(r"[^a-z0-9]+", "_", s).strip("_") + "_"


def match_server(gate, tool_name, tool_input):
    """An MCP call whose server matches the profile's paid_mcp_servers (default paid, free_ops excepted)."""
    entries = gate.get("_profile_servers") or []
    if not entries or not tool_name.startswith("mcp__"):
        return None
    server, _, op = tool_name[5:].partition("__")
    tok = server_token(server)
    for ent in entries:
        pat = ent.get("match")
        if not pat or not (searches(pat, tok) or searches(pat, server)):
            continue
        if (ent.get("default") or "paid") == "free":
            paid = any(searches(x, op) for x in ent.get("paid_ops") or [] if isinstance(x, str))
        else:
            paid = not any(searches(x, op) for x in ent.get("free_ops") or [] if isinstance(x, str))
        if paid:
            return call_info("tool", tool_name, ent.get("category") or server, ent, tool_input)
        return None
    return None


def match_call(gate, tool_name, tool_input):
    """Return a dict {kind, name, provider, estimate, units, unit_name} or None."""
    host = match_host(gate, tool_name, tool_input)
    if host:
        return host
    if tool_name == "Bash":
        return match_command(gate, tool_input)
    if tool_name == "Skill":
        skill = ""
        if isinstance(tool_input, dict):
            skill = str(tool_input.get("skill") or tool_input.get("name") or "")
        for ent in gate.get("expensive_skills") or []:
            try:
                if ent.get("skill") and re.fullmatch(ent["skill"], skill):
                    return call_info("skill", skill, "skill:" + skill, ent, tool_input)
            except (re.error, AttributeError):
                continue
        return None
    for ent in gate.get("paid_tools") or []:
        try:
            if ent.get("tool") and re.search(ent["tool"], tool_name):
                return call_info("tool", tool_name, ent.get("provider") or tool_name, ent, tool_input)
        except (re.error, AttributeError):
            continue
    return match_server(gate, tool_name, tool_input)


def call_info(kind, name, provider, ent, tool_input):
    units = 1.0
    field = ent.get("units_field")
    if field and isinstance(tool_input, dict):
        v = tool_input.get(field)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0:
            units = float(v)
    est = ent.get("estimate_usd")
    est = est * units if isinstance(est, (int, float)) and not isinstance(est, bool) and est >= 0 else None
    return {"kind": kind, "name": name, "provider": str(provider), "estimate": est, "units": units,
            "unit_name": str(ent.get("unit_name") or "")}


def locate_spend_tool(gate):
    for c in (os.environ.get("SPEND_TOOL"), (gate or {}).get("spend_tool")):
        if isinstance(c, str) and c:  # an explicit path is authoritative: missing means unknown
            c = os.path.abspath(os.path.expanduser(c))
            return c if os.path.isfile(c) else None
    cands = []
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if root:
        cands.append(os.path.join(root, "..", SPEND_REL))
    cands.append(os.path.join(here, "..", "..", SPEND_REL))
    for c in cands:
        if os.path.isfile(c):
            return os.path.abspath(c)
    return None


def run_check(tool, d, plus):
    """Return (exit_code, parsed_json or None, error text or None)."""
    cmd = ["node", tool, "check", "--json", "--dir", d]
    if plus and plus > 0:
        cmd += ["--plus", repr(float(plus))]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
    except FileNotFoundError:
        return 2, None, "node is not installed"
    except subprocess.TimeoutExpired:
        return 2, None, "spend check timed out"
    try:
        j = json.loads(r.stdout)
    except ValueError:
        return 2, None, "spend check gave no JSON"
    return r.returncode, j, None


def usd(n):
    n = float(n)
    return "$%.4f" % n if abs(n) < 1 else "$%.2f" % n


def describe(info):
    est = "estimate %s" % usd(info["estimate"]) if info["estimate"] is not None else "estimate unknown"
    return "%s (%s)" % (info["name"], est)


def budget_line(j):
    s = "%s: %s of %s counted (%s%%), level %s" % (
        j.get("month"), usd(j.get("counted_usd", 0)), usd(j.get("cap_usd", 0)), j.get("utilization_pct"), j.get("level"))
    p = j.get("pending")
    if p:
        s += "; with this call %s (%s%%) -> %s" % (usd(p["counted_after_usd"]), p["utilization_after_pct"], p["level_after"])
    if j.get("lower_bound"):
        s += "; lower bound, some rows have no amount"
    return s


def legacy_budget(path, b):
    """{spent, cap, warn_pct, stop_pct, jev} for this month: the profile reader's budget_month() over the legacy file
    {monthly_cap_usd, alert_thresholds, entries[{period, amount_usd}]} plus the Jev router USD (spent includes jev).
    Fail-closed: None (state unknown, never 0 spent) when the reader cannot load or budget_month() says unknown."""
    mod = profile_module()
    try:
        got = mod.budget_month({"budget": dict(b or {}, legacy_file=path)})
    except Exception:
        return None
    if not isinstance(got, dict) or got.get("level") == "unknown":
        return None
    return {"spent": got["counted_usd"], "cap": got["cap_usd"], "warn_pct": got["warn_pct"], "stop_pct": got["stop_pct"],
            "jev": got["jev_usd"]}


def legacy_state(path, info):
    """(level, budget line) from the legacy file, or (None, detail) when its state is unknown."""
    got = legacy_budget(path, budget_profile())
    if got is None:
        return None, "legacy budget file %s is missing, unreadable, malformed or has no cap, or the Jev log is unreadable" % path
    after = got["spent"] + (info["estimate"] or 0)
    pct = after * 100 / got["cap"]
    level = "HARD_STOP" if pct >= got["stop_pct"] else "WARNING" if pct >= got["warn_pct"] else "OK"
    line = "%s: %s of %s spent (%d%%) in %s" % (
        datetime.now().strftime("%Y-%m"), usd(got["spent"]), usd(got["cap"]), int(got["spent"] * 100 // got["cap"]), path)
    if got["jev"]:
        line += " (Jev %s)" % usd(got["jev"])
    if info["estimate"]:
        line += "; with this call %s (%d%%)" % (usd(after), int(pct))
    return level, line + ", level " + level


_MODE = []


def am_mode():
    """_am_mode.py beside this script; None if absent."""
    if not _MODE:
        try:
            spec = importlib.util.spec_from_file_location(
                "am_mode", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_am_mode.py"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
        except Exception:
            m = None
        _MODE.append(m)
    return _MODE[0]


def attended(payload):
    m = am_mode()
    if m is not None:
        try:
            return m.attended(payload)
        except Exception:
            pass
    if os.environ.get("MASTER_GUARD_UNATTENDED", "").strip().lower() in ("1", "true", "yes", "on"):
        return False
    if os.environ.get("CLAUDE_OPS_PROFILE", "").strip().lower() == "unattended":
        return False
    return (payload or {}).get("permission_mode") != "dontAsk"


def run_mode(payload):
    """interactive, unattended (nobody can answer a prompt) or subagent. bypassPermissions is interactive."""
    payload = payload or {}
    if not attended(payload):
        return "unattended"
    if payload.get("agent_id") and os.environ.get("MASTER_GUARD_SUBAGENT_ASK", "").lower() != "ask":
        return "subagent"
    return "interactive"


def ask(reason, mode):
    if mode == "unattended":
        return pre("deny", reason + " Unattended run: nobody can confirm, report it.")
    if mode == "subagent":
        return pre("deny", reason + " Subagent: return to the main session and ask there.")
    return pre("ask", reason)


def decide_pre(info, gate, d, payload=None):
    """Return (hook output dict or None for no opinion, budget level or "unknown") for a matched call."""
    mode = run_mode(payload)
    what = describe(info)
    legacy = budget_profile().get("legacy_file")
    if legacy:
        level, line = legacy_state(legacy, info)
        if level is None:
            return ask("Budget state unknown for %s: %s. Spend is unknown, not zero." % (what, line), mode), "unknown"
    else:
        tool = locate_spend_tool(gate)
        if not tool:
            code, j, err = 2, None, "spend.mjs not found (set SPEND_TOOL or spend_tool in gate.json)"
        else:
            code, j, err = run_check(tool, d, info["estimate"])
        if code == 2 or j is None or not j.get("ok", False):
            detail = err or (j or {}).get("message") or "state unknown"
            return ask("Budget state unknown for %s: %s. Spend is unknown, not zero. "
                       "Initialise with: node spend.mjs budget set --cap <usd> --yes" % (what, detail), mode), "unknown"
        level = "HARD_STOP" if code == 1 else (j.get("pending") or {}).get("level_after") or j.get("level")
        line = budget_line(j)
    if level == "HARD_STOP":
        if budget_profile().get("on_cap") == "ask":
            return ask("Monthly cap reached, confirm this paid call: %s. %s. The profile asks at the cap "
                       "(budget.on_cap ask) instead of blocking." % (what, line), mode), level
        return pre("deny", "Monthly cap reached, paid call blocked: %s. %s. Only the user can raise the cap "
                           "(spend.mjs budget set), after seeing why it was reached." % (what, line)), level
    if level == "CRITICAL":
        return ask("Budget CRITICAL, confirm this paid call: %s. %s." % (what, line), mode), level
    if info["kind"] == "skill":
        return ask("Expensive skill, confirm before it starts: %s. %s." % (what, line), mode), level
    if level == "WARNING":
        msg = "Budget WARNING before %s. %s. Prefer a free or local route." % (what, line)
        return {"systemMessage": msg, "hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": msg}}, level
    return None, level


def audit(decision, payload, reasons):
    """Best effort: append the decision to the tamper-evident audit log if it is installed."""
    try:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tamper-evident-audit-log.py")
        if not os.path.isfile(path):
            return
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("master_audit_log", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.append_guard_decision("spend-logger-budget-gate", decision, payload, reasons=list(reasons))
    except Exception:
        pass


def pre(decision, reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                   "permissionDecisionReason": reason}}


def handle_pre(payload, d=None):
    d = d or data_dir()
    gate, err = load_gate(d)
    if err:
        return {"systemMessage": "spend gate disabled: %s (%s). Paid calls are not being gated." % (err, os.path.join(d, "gate.json"))}
    gate = effective_gate(gate)
    if gate is None:
        return None
    info = match_call(gate, str(payload.get("tool_name") or ""), payload.get("tool_input"))
    if info is None:
        return None
    out, level = decide_pre(info, gate, d, payload)
    decision = ((out or {}).get("hookSpecificOutput") or {}).get("permissionDecision")
    if decision in ("ask", "deny"):
        audit(decision, payload, [info["kind"], info["provider"], level or "unknown"])
    return out


def handle_post(payload, d=None):
    d = d or data_dir()
    gate, err = load_gate(d)
    if err:
        return None
    gate = effective_gate(gate)
    if gate is None:
        return None
    info = match_call(gate, str(payload.get("tool_name") or ""), payload.get("tool_input"))
    if info is None:
        return None
    sid = payload.get("session_id")
    sid = sid if isinstance(sid, str) and SID_RE.match(sid) else None
    tool = info["name"]
    if info["estimate"] is None:
        record = ((budget_profile().get("commands") or {}).get("record") or "").strip()
        how = ("%s (provider %s, tool %s)" % (record, info["provider"], tool)) if record else (
            "node spend.mjs add --amount <usd> --basis measured|manual --provider %s --tool %s" % (info["provider"], tool))
        msg = "Paid call finished with no known price: %s. Record the real amount: %s" % (tool, how)
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}
    if not ledger_ready(d):
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
                "Paid call %s was not logged: no ledger. Run: node spend.mjs budget set --cap <usd> --yes" % tool}}
    ts = datetime.now(timezone.utc)
    row = {"kind": "api", "ts": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "id": "api-%s-%s" % (ts.strftime("%Y%m%d%H%M%S"), secrets.token_hex(3)),
           "provider": info["provider"][:64], "tool": tool[:64], "amount_usd": round(info["estimate"], 6),
           "cost_basis": "estimated", "units": info["units"], "unit_name": info["unit_name"][:32],
           "note": "gate estimate", "source": "hook"}
    if sid:
        row["session_id"] = sid
    append_rows(d, [row])
    return None


# --------------------------------------------------------------------------- suggest
def cmd_suggest(argv):
    marker = "COST WARNING"
    args = list(argv)
    if "--marker" in args:
        i = args.index("--marker")
        marker = args[i + 1] if i + 1 < len(args) else marker
        del args[i:i + 2]
    if not args:
        print("usage: suggest TOOLS.json [--marker TEXT]", file=sys.stderr)
        return 2
    try:
        tools = read_json(args[0])
    except (OSError, ValueError) as e:
        print("cannot read %s: %s" % (args[0], e), file=sys.stderr)
        return 2
    out = []
    for t in tools if isinstance(tools, list) else []:
        if isinstance(t, dict) and marker.lower() in str(t.get("description", "")).lower() and t.get("name"):
            out.append({"tool": "^" + re.escape(str(t["name"])) + "$", "provider": "FILL-ME", "estimate_usd": None})
    print(json.dumps({"paid_tools": out}, indent=2))
    return 0


# --------------------------------------------------------------------------- self-test
def self_test():
    import shutil
    failed = []

    def ok(name, cond):
        print("%s  %s" % ("PASS" if cond else "FAIL", name))
        if not cond:
            failed.append(name)

    tmp = tempfile.mkdtemp(prefix="spend-gate-test-")
    saved_env = {k: os.environ.get(k) for k in ("AM_PROFILE", "MASTER_AUDIT_DIR", "MASTER_AUDIT_KEY_DIR", "MASTER_AUDIT_OFF",
                                                "MASTER_GUARD_UNATTENDED", "CLAUDE_OPS_PROFILE", "MASTER_GUARD_SUBAGENT_ASK")}
    for k in saved_env:
        os.environ.pop(k, None)
    os.environ["AM_PROFILE"] = os.path.join(tmp, "profile.json")  # the person's profile must not steer the cases
    os.environ["MASTER_AUDIT_DIR"] = os.path.join(tmp, "audit")
    os.environ["MASTER_AUDIT_KEY_DIR"] = os.path.join(tmp, "audit-keys")
    _PROFILE.clear()
    try:
        d = os.path.join(tmp, "spend")
        os.makedirs(d)
        tool = locate_spend_tool({})
        ok("spend.mjs located", tool is not None)
        # transcript with duplicate lines per response, a replayed uuid, a subagent file
        tr = os.path.join(tmp, "s1.jsonl")
        os.makedirs(os.path.join(tmp, "s1", "subagents"))

        def a(uid, rid, mid, model, i, o):
            return json.dumps({"type": "assistant", "uuid": uid, "requestId": rid,
                               "message": {"id": mid, "model": model, "usage": {"input_tokens": i, "output_tokens": o}}})
        with open(tr, "w") as f:
            f.write(a("u1", "r1", "m1", "model-a", 100, 10) + "\n")
            f.write(a("u2", "r1", "m1", "model-a", 100, 20) + "\n")   # same response, later line
            f.write(a("u3", "r2", "m2", "model-b", 50, 5) + "\n")
        with open(os.path.join(tmp, "s1", "subagents", "agent-x.jsonl"), "w") as f:
            f.write(a("u3", "r2", "m2", "model-b", 50, 5) + "\n")      # replayed uuid: skipped
            f.write(a("u9", "r9", "m9", "model-b", 7, 3) + "\n")
        bm = session_usage(tr)
        ok("dedup per response and uuid, per model",
           bm == {"model-a": {"input": 100, "output": 20, "cache_write_5m": 0, "cache_write_1h": 0, "cache_read": 0},
                  "model-b": {"input": 57, "output": 8, "cache_write_5m": 0, "cache_write_1h": 0, "cache_read": 0}})
        # Stop without a ledger writes nothing
        handle_stop({"session_id": "s1", "transcript_path": tr}, d, tmp)
        ok("no ledger -> Stop writes nothing", not os.path.exists(os.path.join(d, "ledger.jsonl")))
        # initialise like `budget set --yes`
        if tool:
            subprocess.run(["node", tool, "--dir", d, "budget", "set", "--cap", "10", "--yes"], capture_output=True)
        ok("budget set initialised config and ledger", ledger_ready(d))
        handle_stop({"session_id": "s1", "transcript_path": tr}, d, tmp)
        rows = [json.loads(x) for x in open(os.path.join(d, "ledger.jsonl")) if x.strip()]
        sess = [r for r in rows if r.get("kind") == "session"]
        ok("Stop wrote one session row, unpriced cost is null not 0",
           len(sess) == 1 and sess[0]["cost_usd"] is None and sess[0]["tokens"]["input"] == 157)
        handle_stop({"session_id": "s1", "transcript_path": tr}, d, tmp)
        ok("unchanged tokens -> no second row",
           len([1 for x in open(os.path.join(d, "ledger.jsonl")) if '"session"' in x]) == 1)
        with open(os.path.join(tmp, "harness-cost-s1.json"), "w") as f:
            json.dump({"ts": time.time(), "cost_usd": 1.25}, f)
        with open(tr, "a") as f:
            f.write(a("u5", "r5", "m5", "model-a", 1, 1) + "\n")
        handle_stop({"session_id": "s1", "transcript_path": tr}, d, tmp)
        rows = [json.loads(x) for x in open(os.path.join(d, "ledger.jsonl")) if x.strip()]
        ok("fresh harness cost preferred", rows[-1]["cost_usd"] == 1.25 and rows[-1]["cost_basis"] == "harness")
        # gate
        gate = {"paid_tools": [{"tool": "^mcp__acme__gen", "provider": "acme", "estimate_usd": 0.04, "units_field": "n", "unit_name": "images"},
                               {"tool": "^mcp__acme__nocost", "provider": "acme"}],
                "expensive_skills": [{"skill": "deep-research", "estimate_usd": 2}]}
        with open(os.path.join(d, "gate.json"), "w") as f:
            json.dump(gate, f)
        os.environ["SPEND_DIR"] = d
        ev = lambda name, inp=None: handle_pre({"tool_name": name, "tool_input": inp or {}}, d)
        ok("unlisted tool ignored", ev("mcp__other__thing") is None)
        ok("listed paid tool under cap -> no decision", ev("mcp__acme__gen", {"n": 2}) is None)
        r = ev("Skill", {"skill": "deep-research"})
        ok("expensive skill -> ask with estimate",
           r["hookSpecificOutput"]["permissionDecision"] == "ask" and "$2.00" in r["hookSpecificOutput"]["permissionDecisionReason"])
        ok("skill name must match fully", ev("Skill", {"skill": "deep-research-lite"}) is None)
        # push spend to WARNING (75%) then CRITICAL then HARD_STOP with api rows
        def add_spend(amount):
            subprocess.run(["node", tool, "--dir", d, "add", "--amount", str(amount), "--basis", "manual", "--provider", "acme"], capture_output=True)
        add_spend(7.7)
        r = ev("mcp__acme__gen", {"n": 1})
        ok("WARNING -> allowed with message", r and "permissionDecision" not in r["hookSpecificOutput"] and "WARNING" in r["systemMessage"])
        add_spend(1.5)
        r = ev("mcp__acme__gen", {"n": 1})
        ok("CRITICAL -> ask", r["hookSpecificOutput"]["permissionDecision"] == "ask")
        r = handle_pre({"tool_name": "mcp__acme__gen", "tool_input": {"n": 1}, "agent_id": "a1"}, d)
        ok("CRITICAL in a subagent -> deny", r["hookSpecificOutput"]["permissionDecision"] == "deny"
           and "return to the main session" in r["hookSpecificOutput"]["permissionDecisionReason"])
        os.environ["MASTER_GUARD_SUBAGENT_ASK"] = "ask"
        r = handle_pre({"tool_name": "mcp__acme__gen", "tool_input": {"n": 1}, "agent_id": "a1"}, d)
        ok("CRITICAL in a subagent allowed to ask -> ask", r["hookSpecificOutput"]["permissionDecision"] == "ask")
        del os.environ["MASTER_GUARD_SUBAGENT_ASK"]
        os.environ["MASTER_GUARD_UNATTENDED"] = "1"
        r = ev("mcp__acme__gen", {"n": 1})
        ok("CRITICAL unattended -> deny", r["hookSpecificOutput"]["permissionDecision"] == "deny"
           and "nobody can confirm" in r["hookSpecificOutput"]["permissionDecisionReason"])
        del os.environ["MASTER_GUARD_UNATTENDED"]
        r = handle_pre({"tool_name": "mcp__acme__gen", "tool_input": {"n": 1}, "permission_mode": "dontAsk"}, d)
        ok("CRITICAL dontAsk -> deny", r["hookSpecificOutput"]["permissionDecision"] == "deny")
        r = ev("mcp__acme__gen", {"n": 40})
        ok("pending call reaching the cap -> deny", r["hookSpecificOutput"]["permissionDecision"] == "deny")
        add_spend(2)
        r = ev("mcp__acme__nocost")
        ok("HARD_STOP, no estimate -> deny", r["hookSpecificOutput"]["permissionDecision"] == "deny")
        audit_ledger = os.path.join(tmp, "audit", "ledger.jsonl")
        if os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tamper-evident-audit-log.py")):
            with open(audit_ledger) as f:
                mine = [x for x in map(json.loads, f) if x.get("origin") == "spend-logger-budget-gate"]
            ok("ask and deny go to the audit log", mine and mine[-1].get("decision") == "deny"
               and "HARD_STOP" in mine[-1].get("reasons") and all(x.get("decision") in ("ask", "deny") for x in mine))
        # post: known estimate is logged, unknown estimate reminds
        before = len(open(os.path.join(d, "ledger.jsonl")).readlines())
        r = handle_post({"tool_name": "mcp__acme__gen", "tool_input": {"n": 3}, "session_id": "s1"}, d)
        after = [json.loads(x) for x in open(os.path.join(d, "ledger.jsonl")) if x.strip()]
        ok("Post logs api row with estimate", r is None and len(after) == before + 1 and abs(after[-1]["amount_usd"] - 0.12) < 1e-9
           and after[-1]["cost_basis"] == "estimated")
        r = handle_post({"tool_name": "mcp__acme__nocost", "tool_input": {}}, d)
        ok("Post without estimate reminds, writes nothing",
           "spend.mjs add" in r["hookSpecificOutput"]["additionalContext"]
           and len(open(os.path.join(d, "ledger.jsonl")).readlines()) == before + 1)
        # unknown state
        os.environ["SPEND_TOOL"] = os.path.join(tmp, "missing.mjs")
        r = ev("mcp__acme__gen", {"n": 1})
        ok("spend tool missing -> ask", r["hookSpecificOutput"]["permissionDecision"] == "ask")
        del os.environ["SPEND_TOOL"]
        os.remove(os.path.join(d, "config.json"))
        r = ev("mcp__acme__gen", {"n": 1})
        ok("no config -> ask", r["hookSpecificOutput"]["permissionDecision"] == "ask")
        with open(os.path.join(d, "gate.json"), "w") as f:
            f.write("{broken")
        r = ev("mcp__acme__gen")
        ok("broken gate.json -> visible warning, no crash", r and "gate disabled" in r["systemMessage"])
        # suggest
        tools = os.path.join(tmp, "tools.json")
        with open(tools, "w") as f:
            json.dump([{"name": "gen_audio", "description": "x COST WARNING: y"}, {"name": "list_voices", "description": "free"}], f)
        ok("suggest finds marked tools only", cmd_suggest([tools]) == 0)
        # profile paid lists (no gate.json needed)
        os.remove(os.path.join(d, "gate.json"))
        with open(os.environ["AM_PROFILE"], "w") as f:
            json.dump({"budget": {"paid_cli_patterns": [{"pattern": "(^|/)acme-img(\\s|$)", "category": "acme-images",
                                                         "free_args": ["--costs"]}],
                                  "paid_mcp_servers": [{"match": "_acme_seo_", "default": "paid", "free_ops": ["^list_"]}],
                                  "commands": {"record": "/spend-record"}}}, f)
        _PROFILE.clear()
        os.environ["SPEND_TOOL"] = os.path.join(tmp, "missing.mjs")
        b = lambda c: ev("Bash", {"command": c})
        ok("profile CLI pattern paid -> ask (state unknown)", (b("acme-img gen x") or {}).get("hookSpecificOutput", {}).get("permissionDecision") == "ask")
        ok("profile CLI free arg -> free", b("acme-img --costs") is None and b("acme-img --help") is None)
        ok("reader mention -> free", b("grep acme-img README.md") is None and b("cat $(which acme-img)") is None)
        ok("profile MCP server paid op -> ask", (ev("mcp__acme-seo__keyword_volume") or {}).get("hookSpecificOutput", {}).get("permissionDecision") == "ask")
        ok("profile MCP free op -> free", ev("mcp__acme-seo__list_projects") is None)
        r = handle_post({"tool_name": "mcp__acme-seo__keyword_volume", "tool_input": {}}, d)
        ok("reminder names the profile's record command", "/spend-record" in r["hookSpecificOutput"]["additionalContext"])
        with open(os.environ["AM_PROFILE"], "w") as f:
            json.dump({"budget": {"paid_cli_patterns": ["acme-img"]}, "gates": {"disabled": ["spend-logger-budget-gate.paid-cli"]}}, f)
        _PROFILE.clear()
        ok("gates.disabled switches paid-cli off", b("acme-img gen x") is None)
        legacy = os.path.join(tmp, "legacy.json")

        def legacy_spend(amount, extra=None):
            with open(legacy, "w") as f:
                json.dump({"monthly_cap_usd": 10, "alert_thresholds": [0.8],
                           "entries": [{"period": datetime.now().strftime("%Y-%m"), "amount_usd": amount}]}, f)
            with open(os.environ["AM_PROFILE"], "w") as f:
                json.dump({"budget": dict({"legacy_file": legacy, "paid_cli_patterns": ["acme-img"]}, **(extra or {}))}, f)
            _PROFILE.clear()
            return b("acme-img gen x")
        ok("legacy file below warn -> no decision", legacy_spend(1) is None)
        r = legacy_spend(8.5)
        ok("legacy file at warn -> WARNING message", r and "WARNING" in r["systemMessage"] and legacy in r["systemMessage"])
        ok("legacy file at cap -> deny", legacy_spend(10)["hookSpecificOutput"]["permissionDecision"] == "deny")
        ok("legacy file at cap, on_cap ask -> ask",
           legacy_spend(10, {"on_cap": "ask"})["hookSpecificOutput"]["permissionDecision"] == "ask")
        with open(legacy, "w") as f:
            f.write("{broken")
        r = b("acme-img gen x")
        ok("legacy file broken -> ask, unknown not zero", r["hookSpecificOutput"]["permissionDecision"] == "ask"
           and "unknown, not zero" in r["hookSpecificOutput"]["permissionDecisionReason"])
        del os.environ["SPEND_TOOL"]
    finally:
        _PROFILE.clear()
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        os.environ.pop("SPEND_DIR", None)
        shutil.rmtree(tmp, ignore_errors=True)
    print("all passed" if not failed else "FAILED: " + ", ".join(failed))
    return 0 if not failed else 1


# --------------------------------------------------------------------------- main
def main():
    argv = sys.argv[1:]
    if argv and argv[0] == "--self-test":
        return self_test()
    if argv and argv[0] == "suggest":
        return cmd_suggest(argv[1:])
    if os.environ.get("MASTER_SPEND_GATE_OFF") == "1":
        return 0
    try:
        raw = sys.stdin.read(MAX_STDIN + 1)
        if len(raw) > MAX_STDIN:
            return 0
        payload = json.loads(raw) if raw.strip() else {}
        if not isinstance(payload, dict):
            return 0
        event = payload.get("hook_event_name")
        out = None
        if event == "Stop":
            handle_stop(payload)
        elif event == "PreToolUse":
            out = handle_pre(payload)
        elif event == "PostToolUse":
            out = handle_post(payload)
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception:  # fail-open: a broken hook must never block the session
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
