#!/usr/bin/env python3
"""tamper-evident-audit-log: append-only, hash-chained JSONL ledger of agent activity.

Every hook event below becomes one JSON line. Each line carries a schema version, a monotonic seq,
the previous line's hash and its own hash (sha256 over the canonical JSON of the line without its
hash and signature), so editing, inserting or deleting any line breaks the chain from that point.
Content is never written: prompts, commands, file contents and tool output appear only as sha256
digests plus metadata (tool name, sizes, durations, decisions).

Events recorded (hook mode)
  SessionStart         source, cwd digest, git HEAD, permission mode; snapshots settings files
  UserPromptSubmit     prompt sha256 and length only
  PreToolUse           tool, tool_use_id, input sha256, metadata (shell argv0, file digest + extension,
                       MCP server); circuit breaker decision
  PostToolUse          duration, result sha256; a signed "receipt" line for consequential actions
  PostToolUseFailure   error sha256, interrupt flag
  PermissionDenied     auto-mode denial and its rule label; counts toward the circuit breaker
  SubagentStart/Stop   agent id and type, so subagent activity stays in the parent ledger
  ConfigChange         source, file digest, guard-hook fingerprint; strict profile blocks a change
                       that removes guard hooks (disableAllHooks, disabled guard plugin, fewer hooks)
  StopFailure          the turn ended on an API error: error type (rate_limit, overloaded ...) and the
                       sha256 of the error details; never the text
  SessionEnd           reason, then a checkpoint line and the head anchor file
Other guards add their decisions through append_guard_decision() or the `append` command.

Receipts: a receipt line is cut only when an action is side-effecting, consequential and worth
proving later: outbound or remote changes (push, publish, deploy, kubectl/terraform apply, HTTP
POST/PUT/DELETE, scp/ssh), destructive local commands (rm -r, reset --hard, DROP), permission
changes, MCP tools with a write verb (send, create, delete, merge, pay ...) and edits to agent or
CI configuration. Receipts and checkpoints are signed when a local key exists.

Circuit breaker: 3 consecutive denials for one agent (auto-mode PermissionDenied or a guard deny
reported through append_guard_decision), or 3 consecutive unparseable hook payloads, open the
breaker. While open, risky tool families (shell, file writes, WebFetch, MCP write tools) get ask.
A successful tool call resets the count but not an open breaker; only `reset-circuit` closes it
(run by the user; while open, the Bash call that runs it is itself asked).

Failure policy: a ledger write failure never blocks a tool; the user sees one notice per session.
Guard decisions fail closed: an unreadable breaker state counts as open (ask on risky families).

Files (directory: $MASTER_AUDIT_DIR, default ${CLAUDE_CONFIG_DIR:-~/.claude}/audit)
  ledger.jsonl                 current segment
  ledger.<lastseq>.jsonl       rotated segments; the next segment's first line links back to the
                               previous segment's last hash (checkpointed rotation, never trimmed)
  ledger.head.json             head anchor (seq, hash) written at each checkpoint; detects truncation
  circuit.json                 breaker state            config.json   optional settings
  config-snapshots.json        guard-hook fingerprints of settings files
Keys (directory: $MASTER_AUDIT_KEY_DIR, default ${XDG_CONFIG_HOME:-~/.config}/claude-audit), never
inside a repository: hmac.key (stdlib HMAC-SHA256) or ed25519.key + ed25519.pub (needs the
`cryptography` package). Give auditors ed25519.pub; HMAC verification needs the secret itself.

config.json (optional): {"plain_paths": false, "max_bytes": 20971520, "checkpoint_every": 500,
  "circuit_threshold": 3, "profile": "standard", "fsync": false}
Environment: MASTER_AUDIT_OFF=1 (stop recording; a notice line is still written at SessionStart so
the gap is visible), MASTER_AUDIT_DIR, MASTER_AUDIT_KEY_DIR, MASTER_AUDIT_PLAIN_PATHS=1 (store
relative paths instead of digests), MASTER_GUARD_PROFILE=strict or MASTER_AUDIT_PROFILE=strict.

Commands
  (no arguments)                  hook mode: JSON on stdin; exit 0 always
  verify [--strict] [--dir D] [--pubkey F] [--hmac-key F] [--json]
                                  re-walk every segment; exit 0 intact, 1 broken or tampered,
                                  2 unreadable. Reports the first broken line. --strict also
                                  requires signed receipts and checkpoints, a matching head anchor
                                  and no unmatched subagent starts.
  drill [--dir D]                 tamper drill on a temporary copy: edits one line, deletes one,
                                  truncates the tail, and shows verify failing each time
  checkpoint                      write a checkpoint line and the head anchor now
  status                          paths, size, last seq, breaker, keys
  reset-circuit [--agent ID]      close the breaker (all agents by default)
  keygen --hmac | --ed25519       create a signing key with mode 600 (never overwrites)
  export [--from ISO] [--to ISO] [--csv]
                                  evidence extract for an audit period
  append --origin NAME --decision allow|ask|deny [--reason CODE ...]
                                  record another guard's decision (hook payload on stdin)
  seal | unseal                   macOS: set or clear the user append-only flag (chflags uappnd);
                                  Linux: prints the root-only chattr command. Sealing stops
                                  rotation; the owner can still clear the flag, so it is a speed
                                  bump, not a security boundary.
  --self-test                     run the built-in tests in a temp dir; exit 0 when all pass

Policy entry points: evaluate(payload) returns the hook output dict or None;
append_guard_decision(origin, decision, payload, reasons) records a guard decision.
Stdlib only (Ed25519 optional). No network. Hook mode typically 30-60 ms.
"""
import base64
import csv
import glob
import hashlib
import hmac
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

try:
    import fcntl
except ImportError:  # Windows: appends still work, without the inter-process lock
    fcntl = None

SCHEMA_VERSION = 1
GENESIS = "0" * 64
DEFAULTS = {"plain_paths": False, "max_bytes": 20 * 1024 * 1024, "checkpoint_every": 500,
            "circuit_threshold": 3, "profile": "standard", "fsync": False}
SHELL_TOOLS = ("Bash", "PowerShell")
FILE_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
GUARD_PLUGINS = ("z2o-guards", "z2o-guards", "z2o-guards", "z2o-guards", "z2o-os")
WRAPPERS = {"sudo", "env", "nohup", "time", "command", "exec", "nice", "xargs", "builtin"}
MCP_WRITE_VERBS = {"send", "post", "publish", "create", "delete", "remove", "update", "merge", "deploy", "pay",
                   "payment", "transfer", "charge", "refund", "grant", "revoke", "invite", "share", "upload", "write",
                   "execute", "run", "schedule", "archive", "trash", "move", "rename", "cancel", "approve", "reject",
                   "close", "submit", "push", "put", "patch", "set", "add", "edit", "modify", "reply", "forward",
                   "drop", "purge", "insert", "commit"}
OUTBOUND = re.compile(
    r"\bgit\s+push\b|\bgh\s+(pr\s+(create|merge|close)|release\s+create|repo\s+(create|delete)|api\b.*-X\s*(post|put|patch|delete))"
    r"|\b(npm|pnpm|yarn|bun)\s+publish\b|\btwine\s+upload\b|\bcargo\s+publish\b|\bgem\s+push\b|\bdocker\s+push\b"
    r"|\bkubectl\s+(apply|delete|scale|rollout|patch|replace|create)\b|\bhelm\s+(install|upgrade|uninstall|rollback)\b"
    r"|\bterraform\s+(apply|destroy|import)\b|\bpulumi\s+(up|destroy)\b|\b(vercel|netlify|flyctl|fly|firebase|wrangler)\b.*\bdeploy\b"
    r"|(^|[;&|]\s*)(\S*/)?deploy(\.sh)?\b|\b(npm|pnpm|yarn|bun|make|just)\s+(run\s+)?deploy\b"
    r"|\bcurl\b.*(-X\s*(post|put|patch|delete)|--data|\s-d\s|\s-F\s|--upload-file|\s-T\s)|\bwget\b.*--post"
    r"|(^|[;&|]\s*)(scp|rsync|sftp|ssh)\s|\bsendmail\b|\bmail\s+-s\b"
    r"|\baws\s+\S+\s+(create|delete|put|update|deploy|terminate|run-instances|cp|sync)\b"
    r"|\b(gcloud|az)\b.*\b(create|delete|deploy|update)\b|\bstripe\b.*\b(create|refund|delete)\b", re.I)
DESTRUCTIVE = re.compile(
    r"\brm\s+(-[a-z]*[rf]|--recursive|--force)|\bgit\s+(reset\s+--hard|clean\s+-[a-z]*f|branch\s+-D|tag\s+-d|checkout\s+\.|restore\s+\.)"
    r"|\bgit\s+push\b.*--delete|\b(drop\s+(table|database|schema)|truncate\s+table|delete\s+from)\b|\bdd\s+.*of=/dev/|\bmkfs\b|\bshred\b", re.I)
PERMISSION = re.compile(r"\bchmod\s+(-R|[0-7]*777)\b|\bchown\s+-R\b|(^|[;&|]\s*)sudo\s", re.I)
CONFIG_PATH = re.compile(r"(^|/)\.claude/(settings(\.local)?\.json|hooks/|agents/|commands/|skills/)|(^|/)\.mcp\.json$"
                         r"|(^|/)\.github/workflows/|(^|/)CLAUDE\.md$|(^|/)\.claude-plugin/", re.I)
_LOGGED_FAILURE = False


# ------------------------------------------------------------------------------------- paths
def config_home():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def audit_dir():
    return os.environ.get("MASTER_AUDIT_DIR") or os.path.join(config_home(), "audit")


def key_dir():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.environ.get("MASTER_AUDIT_KEY_DIR") or os.path.join(base, "claude-audit")


def ledger_path(d=None):
    return os.path.join(d or audit_dir(), "ledger.jsonl")


def segments(d=None):
    """All ledger files, oldest first: rotated segments by last seq, then the current file."""
    d = d or audit_dir()
    files = sorted(glob.glob(os.path.join(d, "ledger.[0-9]*.jsonl")))
    cur = ledger_path(d)
    if os.path.exists(cur):
        files.append(cur)
    return files


def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(os.path.join(audit_dir(), "config.json"), encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            for k in DEFAULTS:
                if k in raw and isinstance(raw[k], type(DEFAULTS[k])):
                    cfg[k] = raw[k]
    except (OSError, ValueError):
        pass
    if os.environ.get("MASTER_AUDIT_PLAIN_PATHS") == "1":
        cfg["plain_paths"] = True
    if "strict" in (os.environ.get("MASTER_GUARD_PROFILE", ""), os.environ.get("MASTER_AUDIT_PROFILE", "")):
        cfg["profile"] = "strict"
    return cfg


# ---------------------------------------------------------------------------------- hashing
def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def sha(data):
    if data is None:
        return None
    if not isinstance(data, (bytes, bytearray)):
        data = data.encode("utf-8", "surrogatepass") if isinstance(data, str) else canonical(data)
    return hashlib.sha256(data).hexdigest()


def line_hash(entry):
    body = {k: v for k, v in entry.items() if k not in ("hash", "sig")}
    return hashlib.sha256(canonical(body)).hexdigest()


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


# ---------------------------------------------------------------------------------- signing
def _load_ed25519_private():
    path = os.path.join(key_dir(), "ed25519.key")
    if not os.path.isfile(path):
        return None
    from cryptography.hazmat.primitives import serialization
    with open(path, "rb") as f:
        return serialization.load_pem_private_key(f.read(), password=None)


def sign(hash_hex):
    """Signature over the line hash, or None when no key is configured."""
    try:
        priv = _load_ed25519_private()
    except Exception:
        priv = None
    if priv is not None:
        from cryptography.hazmat.primitives import serialization
        pub = priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        return {"alg": "ed25519", "kid": hashlib.sha256(pub).hexdigest()[:16],
                "value": base64.b64encode(priv.sign(bytes.fromhex(hash_hex))).decode()}
    path = os.path.join(key_dir(), "hmac.key")
    try:
        with open(path, "rb") as f:
            key = f.read().strip()
    except OSError:
        return None
    if not key:
        return None
    return {"alg": "hmac-sha256", "kid": hashlib.sha256(key).hexdigest()[:16],
            "value": hmac.new(key, bytes.fromhex(hash_hex), hashlib.sha256).hexdigest()}


def check_sig(entry, pubkey=None, hmac_key=None):
    """Return 'ok', 'bad' or 'unverifiable'."""
    sig = entry.get("sig") or {}
    try:
        if sig.get("alg") == "hmac-sha256":
            if hmac_key is None:
                return "unverifiable"
            want = hmac.new(hmac_key, bytes.fromhex(entry["hash"]), hashlib.sha256).hexdigest()
            return "ok" if hmac.compare_digest(want, sig.get("value", "")) else "bad"
        if sig.get("alg") == "ed25519":
            if pubkey is None:
                return "unverifiable"
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            try:
                Ed25519PublicKey.from_public_bytes(pubkey).verify(base64.b64decode(sig.get("value", "")),
                                                                  bytes.fromhex(entry["hash"]))
                return "ok"
            except Exception:
                return "bad"
    except Exception:
        return "unverifiable"
    return "bad"


# ---------------------------------------------------------------------------------- ledger IO
class Locked:
    """Exclusive inter-process lock. The ledger and the breaker state use separate lock files, so a
    breaker update never waits on (or nests inside) a ledger append."""

    def __init__(self, d, name=".ledger.lock"):
        self.d, self.name, self.fd = d, name, None

    def __enter__(self):
        os.makedirs(self.d, mode=0o700, exist_ok=True)
        self.fd = os.open(os.path.join(self.d, self.name), os.O_RDWR | os.O_CREAT, 0o600)
        if fcntl:
            fcntl.flock(self.fd, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        try:
            if fcntl:
                fcntl.flock(self.fd, fcntl.LOCK_UN)
            os.close(self.fd)
        except OSError:
            pass


def _last_lines(path, want=8, block=65536):
    """Return up to `want` last non-empty raw lines (bytes) of a file."""
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            data = b""
            pos = size
            while pos > 0 and data.count(b"\n") <= want:
                step = min(block, pos)
                pos -= step
                f.seek(pos)
                data = f.read(step) + data
            return [ln for ln in data.split(b"\n") if ln.strip()][-want:]
    except OSError:
        return []


def tail_state(d):
    """(seq, hash, corrupt) of the newest line across segments; genesis when empty."""
    for path in reversed(segments(d)):
        lines = _last_lines(path)
        if not lines:
            continue
        raw = lines[-1]
        try:
            last = json.loads(raw)
            return int(last["seq"]), str(last["hash"]), False
        except (ValueError, KeyError, TypeError):
            back = 1
            for ln in reversed(lines[:-1]):
                try:
                    seq = int(json.loads(ln)["seq"])
                    return seq + back, hashlib.sha256(raw).hexdigest(), True
                except (ValueError, KeyError, TypeError):
                    back += 1
            return back - 1, hashlib.sha256(raw).hexdigest(), True
    return -1, GENESIS, False


def _write_line(path, entry, cfg):
    data = canonical(entry) + b"\n"
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, data)
        if cfg.get("fsync"):
            os.fsync(fd)
    finally:
        os.close(fd)


def _make(seq, prev, fields, signed=False):
    entry = {"v": SCHEMA_VERSION, "seq": seq, "ts": now_iso(), "prev": prev}
    entry.update({k: v for k, v in fields.items() if v is not None})
    entry["hash"] = line_hash(entry)
    if signed:
        s = sign(entry["hash"])
        if s:
            entry["sig"] = s
    return entry


def _maybe_rotate(d, cfg, seq, prev):
    cur = ledger_path(d)
    try:
        if os.path.getsize(cur) <= cfg["max_bytes"]:
            return seq, prev
        target = os.path.join(d, f"ledger.{seq:012d}.jsonl")
        os.rename(cur, target)  # fails when sealed (append-only flag): keep appending, no data lost
    except OSError:
        return seq, prev
    entry = _make(seq + 1, prev, {"kind": "segment", "prev_segment": os.path.basename(target), "origin": "audit-log"})
    _write_line(cur, entry, cfg)
    return entry["seq"], entry["hash"]


def append_entries(entries, d=None, cfg=None, signed_kinds=("receipt", "checkpoint")):
    """Append field dicts as chained lines under the ledger lock. Returns the written lines."""
    d = d or audit_dir()
    cfg = cfg or load_config()
    written = []
    with Locked(d):
        seq, prev, corrupt = tail_state(d)
        if seq < 0:
            g = _make(0, GENESIS, {"kind": "genesis", "origin": "audit-log"})
            _write_line(ledger_path(d), g, cfg)
            seq, prev = g["seq"], g["hash"]
            written.append(g)
        elif corrupt:
            n = _make(seq + 1, prev, {"kind": "notice", "note": "previous line unparseable; chained to its raw sha256",
                                      "origin": "audit-log"})
            _write_line(ledger_path(d), n, cfg)
            seq, prev = n["seq"], n["hash"]
            written.append(n)
        seq, prev = _maybe_rotate(d, cfg, seq, prev)
        for fields in entries:
            fields = dict(fields)
            if fields.get("kind") == "checkpoint" and "head_seq" not in fields:
                fields.update(head_seq=seq, head_hash=prev)
            e = _make(seq + 1, prev, fields, signed=fields.get("kind") in signed_kinds)
            _write_line(ledger_path(d), e, cfg)
            seq, prev = e["seq"], e["hash"]
            written.append(e)
        every = max(1, int(cfg["checkpoint_every"]))
        if not any(w.get("kind") == "checkpoint" for w in written) and any(w["seq"] > 0 and w["seq"] % every == 0 for w in written):
            cp = _make(seq + 1, prev, {"kind": "checkpoint", "head_seq": seq, "head_hash": prev, "origin": "audit-log"},
                       signed=True)
            _write_line(ledger_path(d), cp, cfg)
            written.append(cp)
        for w in written:
            if w.get("kind") == "checkpoint":
                _write_head(d, w)
    return written


def _write_head(d, cp):
    head = {"seq": cp["seq"], "hash": cp["hash"], "ts": cp["ts"], "segment": "ledger.jsonl"}
    tmp = os.path.join(d, f".head.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(head, f)
    os.replace(tmp, os.path.join(d, "ledger.head.json"))


# ---------------------------------------------------------------------------------- metadata
def _path_meta(path, cfg, cwd=None):
    if not path:
        return {}
    meta = {"path_sha256": sha(path), "ext": os.path.splitext(str(path))[1][:12] or None}
    if cfg["plain_paths"]:
        p = str(path)
        if cwd and p.startswith(cwd.rstrip("/") + "/"):
            p = p[len(cwd.rstrip("/")) + 1:]
        meta["path"] = p[:300]
    return meta


def argv0(command):
    for tok in re.split(r"\s+", (command or "").strip()):
        if not tok or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tok) or tok in WRAPPERS or tok.startswith("-"):
            continue
        name = os.path.basename(tok.strip("'\"()"))
        return re.sub(r"[^A-Za-z0-9._+-]", "", name)[:40] or None
    return None


def action_class(tool, tool_input):
    ti = tool_input if isinstance(tool_input, dict) else {}
    if tool in SHELL_TOOLS:
        cmd = str(ti.get("command") or "")
        if DESTRUCTIVE.search(cmd):
            return "destructive"
        if OUTBOUND.search(cmd):
            return "outbound"
        if PERMISSION.search(cmd):
            return "permission"
        return None
    if tool in FILE_TOOLS:
        p = str(ti.get("file_path") or ti.get("notebook_path") or "")
        return "config" if CONFIG_PATH.search(p) else None
    if tool.startswith("mcp__"):
        name = tool.split("__", 2)[-1].lower()
        if set(re.split(r"[_\-.]+", name)) & MCP_WRITE_VERBS:
            return "remote-change"
    return None


def risky_tool(tool, tool_input):
    if tool in SHELL_TOOLS or tool in FILE_TOOLS or tool == "WebFetch":
        return True
    return tool.startswith("mcp__") and action_class(tool, tool_input) == "remote-change"


def tool_meta(payload, cfg):
    tool = payload.get("tool_name") or ""
    ti = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    meta = {"tool": tool, "tool_use_id": payload.get("tool_use_id"), "input_sha256": sha(ti)}
    if tool in SHELL_TOOLS:
        meta.update(argv0=argv0(ti.get("command")), cmd_chars=len(str(ti.get("command") or "")))
    elif tool in FILE_TOOLS or "file_path" in ti:
        meta.update(_path_meta(ti.get("file_path") or ti.get("notebook_path"), cfg, payload.get("cwd")))
    if tool.startswith("mcp__"):
        meta["mcp_server"] = tool.split("__")[1] if tool.count("__") >= 2 else None
    return meta


def base_fields(payload, event, kind="event", origin="audit-log"):
    return {"kind": kind, "event": event, "origin": origin, "session": payload.get("session_id"),
            "agent": payload.get("agent_id") or "main", "agent_type": payload.get("agent_type")}


# ---------------------------------------------------------------------------------- breaker
def _circuit_path(d):
    return os.path.join(d, "circuit.json")


def load_circuit(d):
    """Return (state, readable). Missing file is an empty, readable state."""
    path = _circuit_path(d)
    if not os.path.exists(path):
        return {"agents": {}, "parse_errors": 0, "global_open": False}, True
    try:
        with open(path, encoding="utf-8") as f:
            st = json.load(f)
        if not isinstance(st, dict) or not isinstance(st.get("agents", {}), dict):
            raise ValueError("bad shape")
        st.setdefault("agents", {})
        st.setdefault("parse_errors", 0)
        st.setdefault("global_open", False)
        return st, True
    except (OSError, ValueError):
        return {"agents": {}, "parse_errors": 0, "global_open": True}, False


def save_circuit(d, st):
    tmp = os.path.join(d, f".circuit.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, sort_keys=True)
    os.replace(tmp, _circuit_path(d))


def circuit_event(d, cfg, agent, what, reason=""):
    """Update the breaker. what: deny | success | parse_error | parse_ok. Returns a ledger fields dict
    when the breaker opens, else None."""
    with Locked(d, ".circuit.lock"):
        return _circuit_update(d, cfg, agent, what, reason)


def _circuit_update(d, cfg, agent, what, reason):
    st, readable = load_circuit(d)
    if not readable:
        return None
    threshold = max(1, int(cfg["circuit_threshold"]))
    opened = None
    if what == "parse_error":
        st["parse_errors"] = int(st.get("parse_errors", 0)) + 1
        if st["parse_errors"] >= threshold and not st.get("global_open"):
            st["global_open"] = True
            opened = {"kind": "circuit", "state": "open", "agent": "*", "origin": "audit-log",
                      "reason": f"{threshold} consecutive unparseable hook payloads"}
    elif what == "parse_ok":
        if not st.get("parse_errors"):
            return None
        st["parse_errors"] = 0
    else:
        a = st["agents"].setdefault(agent, {"consecutive": 0, "open": False})
        if what == "deny":
            a["consecutive"] = int(a.get("consecutive", 0)) + 1
            a["last_reason"] = str(reason)[:120]
            if a["consecutive"] >= threshold and not a.get("open"):
                a["open"], a["since"] = True, now_iso()
                opened = {"kind": "circuit", "state": "open", "agent": agent, "origin": "audit-log",
                          "reason": f"{threshold} consecutive denials (last: {a['last_reason']})"}
        elif what == "success":
            if not a.get("consecutive"):
                return None
            a["consecutive"] = 0
    save_circuit(d, st)
    return opened


def circuit_open_for(d, agent):
    st, readable = load_circuit(d)
    if not readable:
        return "breaker state file is unreadable (treated as open)"
    if st.get("global_open"):
        return "breaker open for all agents (repeated unparseable hook payloads)"
    a = st["agents"].get(agent) or {}
    if a.get("open"):
        return f"breaker open for agent '{agent}' since {a.get('since', '?')} ({a.get('last_reason', '')})"
    return None


# ---------------------------------------------------------------------------------- settings
def guard_fingerprint(path):
    """Guard-relevant facts of a settings file: disableAllHooks, disabled guard plugins, hook count."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    hooks = data.get("hooks") if isinstance(data.get("hooks"), dict) else {}
    count = sum(len(h.get("hooks", [])) for groups in hooks.values() if isinstance(groups, list)
                for h in groups if isinstance(h, dict))
    plugins = data.get("enabledPlugins") if isinstance(data.get("enabledPlugins"), dict) else {}
    disabled = sorted(k for k, v in plugins.items() if v is False and k.split("@")[0] in GUARD_PLUGINS)
    return {"disable_all": data.get("disableAllHooks") is True, "guard_plugins_disabled": disabled, "hook_count": count}


def _snap_path(d):
    return os.path.join(d, "config-snapshots.json")


def load_snapshots(d):
    try:
        with open(_snap_path(d), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_snapshots(d, snaps):
    tmp = os.path.join(d, f".snap.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(snaps, f, sort_keys=True)
    os.replace(tmp, _snap_path(d))


def settings_files(cwd):
    files = [os.path.join(config_home(), "settings.json")]
    for root in {os.environ.get("CLAUDE_PROJECT_DIR"), cwd}:
        if root:
            files += [os.path.join(root, ".claude", "settings.json"), os.path.join(root, ".claude", "settings.local.json")]
    return files


def weakening(before, after):
    if after is None:
        return []
    before = before or {"disable_all": False, "guard_plugins_disabled": [], "hook_count": after["hook_count"]}
    out = []
    if after["disable_all"] and not before.get("disable_all"):
        out.append("disableAllHooks turned on")
    newly = set(after["guard_plugins_disabled"]) - set(before.get("guard_plugins_disabled", []))
    if newly:
        out.append("guard plugin disabled: " + ", ".join(sorted(newly)))
    if after["hook_count"] < int(before.get("hook_count", 0)):
        out.append(f"hook commands removed ({before.get('hook_count')} -> {after['hook_count']})")
    return out


# ---------------------------------------------------------------------------------- hook mode
def _session_notice(d, session, text):
    """One user notice per session for ledger write failures."""
    global _LOGGED_FAILURE
    if _LOGGED_FAILURE:
        return None
    marker = os.path.join(tempfile.gettempdir(), "master-audit-notice-" + re.sub(r"[^A-Za-z0-9_-]", "_", str(session))[:80])
    if os.path.exists(marker):
        return None
    try:
        open(marker, "w").close()
    except OSError:
        pass
    _LOGGED_FAILURE = True
    return text


def _git_head(cwd):
    try:
        r = subprocess.run(["git", "-C", cwd, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=1.5,
                           env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
        return r.stdout.strip()[:40] if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def evaluate(payload, raw_ok=True):
    """Record one hook event. Returns the hook output dict or None. Never raises."""
    d = audit_dir()
    try:
        cfg = load_config()
    except Exception:
        cfg = dict(DEFAULTS)
    if not raw_ok or not isinstance(payload, dict):
        try:
            opened = circuit_event(d, cfg, "*", "parse_error")
            append_entries([{"kind": "event", "event": "unparseable", "origin": "audit-log"}] + ([opened] if opened else []), d, cfg)
        except Exception:
            pass
        return None
    ev = payload.get("hook_event_name") or ""
    if os.environ.get("MASTER_AUDIT_OFF", "").strip().lower() in ("1", "true", "yes", "on"):
        if ev == "SessionStart":
            try:
                append_entries([dict(base_fields(payload, ev, kind="notice"), note="recording disabled by MASTER_AUDIT_OFF")], d, cfg)
            except Exception:
                pass
        return None
    out = None
    agent = payload.get("agent_id") or "main"
    try:
        entries = []
        fields = base_fields(payload, ev)
        if ev == "SessionStart":
            cwd = payload.get("cwd") or ""
            fields.update(source=payload.get("source"), cwd_sha256=sha(cwd), git_head=_git_head(cwd) if cwd else None,
                          permission_mode=payload.get("permission_mode"), model=payload.get("model") if isinstance(payload.get("model"), str) else None)
            if cfg["plain_paths"]:
                fields["cwd"] = cwd
            entries.append(fields)
            snaps = load_snapshots(d)
            for f in settings_files(cwd):
                fp = guard_fingerprint(f)
                if fp is not None:
                    snaps[sha(os.path.realpath(f))] = fp
            try:
                os.makedirs(d, mode=0o700, exist_ok=True)
                save_snapshots(d, snaps)
            except OSError:
                pass
        elif ev == "UserPromptSubmit":
            prompt = payload.get("prompt") or ""
            fields.update(prompt_sha256=sha(prompt), prompt_chars=len(prompt))
            entries.append(fields)
        elif ev == "PreToolUse":
            fields.update(tool_meta(payload, cfg), permission_mode=payload.get("permission_mode"))
            why = circuit_open_for(d, agent) if risky_tool(payload.get("tool_name") or "", payload.get("tool_input")) else None
            fields["decision"] = "ask" if why else None
            entries.append(fields)
            if why:
                out = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                              "permissionDecisionReason": (
                                                  f"[audit circuit breaker] {why}. Review the recent denials, then close it with: "
                                                  f"python3 \"{os.path.abspath(__file__)}\" reset-circuit")}}
        elif ev in ("PostToolUse", "PostToolUseFailure"):
            fields.update(tool_meta(payload, cfg), duration_ms=payload.get("duration_ms") if isinstance(payload.get("duration_ms"), int) else None)
            if ev == "PostToolUse":
                fields.update(outcome="ok", result_sha256=sha(payload.get("tool_response")))
            else:
                fields.update(outcome="interrupt" if payload.get("is_interrupt") else "error", error_sha256=sha(payload.get("error")))
            entries.append(fields)
            cls = action_class(payload.get("tool_name") or "", payload.get("tool_input")) if ev == "PostToolUse" else None
            if cls:
                entries.append({"kind": "receipt", "event": ev, "origin": "audit-log", "session": payload.get("session_id"),
                                "agent": agent, "action_class": cls, "tool": payload.get("tool_name"),
                                "tool_use_id": payload.get("tool_use_id"), "input_sha256": fields["input_sha256"],
                                "result_sha256": fields.get("result_sha256")})
            if ev == "PostToolUse":
                circuit_event(d, cfg, agent, "success")
        elif ev == "PermissionDenied":
            fields.update(tool_meta(payload, cfg), decision="deny", origin="auto-mode",
                          reason=str(payload.get("reason") or "")[:120])
            entries.append(fields)
            opened = circuit_event(d, cfg, agent, "deny", fields["reason"])
            if opened:
                entries.append(opened)
        elif ev in ("SubagentStart", "SubagentStop"):
            fields.update(subagent_id=payload.get("agent_id"), subagent_type=payload.get("agent_type"))
            if ev == "SubagentStop":
                fields["last_message_sha256"] = sha(payload.get("last_assistant_message"))
            entries.append(fields)
        elif ev == "ConfigChange":
            path = payload.get("file_path") or ""
            fields.update(source=payload.get("source"), file_sha256=None, **_path_meta(path, cfg))
            try:
                with open(path, "rb") as f:
                    fields["file_sha256"] = hashlib.sha256(f.read()).hexdigest()
            except (OSError, TypeError):
                pass
            snaps = load_snapshots(d)
            key = sha(os.path.realpath(path)) if path else None
            after = guard_fingerprint(path) if path and payload.get("source") != "skills" else None
            weak = weakening(snaps.get(key), after) if after is not None else []
            fields["weakens_guards"] = weak or None
            blockable = payload.get("source") != "policy_settings"
            if weak and cfg["profile"] == "strict" and blockable:
                fields["decision"] = "block"
                out = {"decision": "block", "reason": "strict audit profile: settings change removes guard hooks ("
                                                      + "; ".join(weak) + ")"}
            elif after is not None and key:
                snaps[key] = after
                try:
                    save_snapshots(d, snaps)
                except OSError:
                    pass
            entries.append(fields)
        elif ev == "StopFailure":
            err = payload.get("error")
            fields.update(error=str(err)[:40] if isinstance(err, str) else "unknown",
                          error_sha256=sha(payload.get("error_details")))
            entries.append(fields)
        elif ev == "SessionEnd":
            fields["reason"] = payload.get("reason")
            entries.append(fields)
            entries.append({"kind": "checkpoint", "origin": "audit-log", "session": payload.get("session_id")})
        else:
            return None
        # checkpoints carry the head they close; fill in at write time
        written = append_entries(entries, d, cfg)
        if written is None:
            raise OSError("append failed")
        if ev != "PreToolUse" or not out:
            circuit_event(d, cfg, "*", "parse_ok")
    except Exception as e:
        note = _session_notice(d, payload.get("session_id"), f"[tamper-evident-audit-log] could not write the audit "
                                                             f"ledger in {d}: {e.__class__.__name__}. Tool calls continue "
                                                             f"unrecorded until this is fixed.")
        if note and ev not in ("SessionEnd", "ConfigChange"):
            out = dict(out or {}, systemMessage=note)
    return out


def append_guard_decision(origin, decision, payload, reasons=None):
    """Record a decision made by another guard. A deny counts toward the circuit breaker."""
    try:
        if os.environ.get("MASTER_AUDIT_OFF", "").strip().lower() in ("1", "true", "yes", "on"):
            return False
        payload = payload if isinstance(payload, dict) else {}
        d, cfg = audit_dir(), load_config()
        fields = base_fields(payload, payload.get("hook_event_name") or "guard", kind="guard", origin=str(origin)[:60])
        if payload.get("tool_name"):
            fields.update(tool_meta(payload, cfg))
        elif payload.get("prompt") is not None:
            fields["prompt_sha256"] = sha(payload.get("prompt"))
        fields.update(decision=str(decision), reasons=[str(r)[:80] for r in (reasons or [])][:10] or None)
        entries = [fields]
        if decision == "deny":
            opened = circuit_event(d, cfg, payload.get("agent_id") or "main", "deny", f"{origin}: {','.join(reasons or [])}")
            if opened:
                entries.append(opened)
        append_entries(entries, d, cfg)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------------- verify
def verify(d=None, strict=False, pubkey=None, hmac_key=None):
    d = d or audit_dir()
    res = {"dir": d, "segments": 0, "lines": 0, "first_break": None, "errors": [], "warnings": [],
           "receipts": 0, "signed": 0, "last_seq": None, "last_ts": None}
    files = segments(d)
    if not files:
        res["errors"].append("no ledger found")
        res["status"] = "unreadable"
        return res
    if pubkey is None:
        try:
            with open(os.path.join(key_dir(), "ed25519.pub"), encoding="utf-8") as f:
                pubkey = bytes.fromhex(f.read().strip())
        except (OSError, ValueError):
            pubkey = None
    if hmac_key is None:
        try:
            with open(os.path.join(key_dir(), "hmac.key"), "rb") as f:
                hmac_key = f.read().strip() or None
        except OSError:
            hmac_key = None
    prev, prev_seq = None, None
    sub_open, sessions = {}, []
    seq_hash = {}

    def brk(where, msg):
        res["errors"].append(f"{where}: {msg}")
        if res["first_break"] is None:
            res["first_break"] = where

    for path in files:
        res["segments"] += 1
        name = os.path.basename(path)
        try:
            fh = open(path, "rb")
        except OSError as e:
            brk(name, f"unreadable ({e.__class__.__name__})")
            continue
        with fh:
            for n, raw in enumerate(fh, 1):
                if not raw.strip():
                    continue
                where = f"{name}:{n}"
                res["lines"] += 1
                try:
                    e = json.loads(raw)
                    if not isinstance(e, dict):
                        raise ValueError
                except ValueError:
                    brk(where, "line is not valid JSON")
                    prev, prev_seq = hashlib.sha256(raw.rstrip(b"\n")).hexdigest(), (prev_seq + 1 if prev_seq is not None else None)
                    continue
                seq = e.get("seq")
                if e.get("v") != SCHEMA_VERSION:
                    brk(where, f"unknown schema version {e.get('v')!r}")
                if line_hash(e) != e.get("hash"):
                    brk(where, f"seq {seq}: content does not match its hash (edited line)")
                if prev is None and e.get("kind") == "segment":
                    res["warnings"].append(f"{where}: earlier segments are missing (archived?); chain checked from seq {seq}")
                    prev, prev_seq = e.get("prev"), (seq - 1 if isinstance(seq, int) else None)
                expected_prev = GENESIS if prev is None else prev
                if e.get("prev") != expected_prev:
                    brk(where, f"seq {seq}: prev hash does not link to the line before (inserted, deleted or reordered)")
                if prev_seq is not None and seq != prev_seq + 1:
                    brk(where, f"seq jumps from {prev_seq} to {seq}")
                if prev is None and e.get("kind") not in ("genesis", "segment"):
                    brk(where, "ledger does not start with a genesis line")
                kind = e.get("kind")
                if kind == "checkpoint" and (seq_hash.get(e.get("head_seq")) != e.get("head_hash")):
                    brk(where, f"checkpoint seq {seq} names a head that is not in the ledger")
                if "sig" in e:
                    res["signed"] += 1
                    st = check_sig(e, pubkey, hmac_key)
                    if st == "bad":
                        brk(where, f"seq {seq}: signature does not verify")
                    elif st == "unverifiable":
                        (res["errors"] if strict else res["warnings"]).append(f"{where}: signature present but no key to check it")
                elif kind in ("receipt", "checkpoint") and strict:
                    res["errors"].append(f"{where}: unsigned {kind} (strict mode)")
                if kind == "receipt":
                    res["receipts"] += 1
                if e.get("event") == "SubagentStart":
                    sub_open[e.get("subagent_id")] = where
                elif e.get("event") == "SubagentStop":
                    sub_open.pop(e.get("subagent_id"), None)
                if e.get("event") == "SessionStart":
                    sessions.append(e.get("session"))
                seq_hash[seq] = e.get("hash")
                prev, prev_seq = e.get("hash"), seq
                res["last_seq"], res["last_ts"] = seq, e.get("ts")
    head_path = os.path.join(d, "ledger.head.json")
    try:
        with open(head_path, encoding="utf-8") as f:
            head = json.load(f)
        if head.get("seq") is not None and res["last_seq"] is not None and head["seq"] > res["last_seq"]:
            brk("ledger.head.json", f"head anchor seq {head['seq']} is beyond the last line {res['last_seq']} (tail truncated)")
        elif seq_hash.get(head.get("seq")) != head.get("hash"):
            brk("ledger.head.json", f"head anchor seq {head.get('seq')} does not match the ledger")
        elif isinstance(head.get("seq"), int) and res["last_seq"] is not None and res["last_seq"] > head["seq"]:
            res["warnings"].append(f"{res['last_seq'] - head['seq']} line(s) after the last checkpoint are not covered by "
                                   f"the head anchor (cutting them would go unnoticed until the next checkpoint)")
    except (OSError, ValueError):
        (res["errors"] if strict else res["warnings"]).append("no head anchor (ledger.head.json): tail truncation is not detectable")
    if sub_open:
        msg = f"{len(sub_open)} subagent start(s) without a stop (first at {next(iter(sub_open.values()))})"
        (res["errors"] if strict else res["warnings"]).append(msg)
    res["sessions"] = len(set(sessions))
    res["status"] = "intact" if not res["errors"] else "broken"
    return res


# ---------------------------------------------------------------------------------- commands
def drill(d=None):
    d = d or audit_dir()
    tmp = tempfile.mkdtemp(prefix="audit-drill-")
    ok = True
    try:
        src = segments(d)
        if len(src) == 0 or sum(1 for p in src for _ in open(p, "rb")) < 4:
            print("drill: ledger has fewer than 4 lines, using a synthetic ledger")
            saved = os.environ.get("MASTER_AUDIT_DIR")
            os.environ["MASTER_AUDIT_DIR"] = d = os.path.join(tmp, "src")
            try:
                for i in range(6):
                    evaluate({"hook_event_name": "UserPromptSubmit", "session_id": "drill", "prompt": f"p{i}"})
                evaluate({"hook_event_name": "SessionEnd", "session_id": "drill", "reason": "other"})
            finally:
                if saved is None:
                    os.environ.pop("MASTER_AUDIT_DIR", None)
                else:
                    os.environ["MASTER_AUDIT_DIR"] = saved
        base = verify(d)
        print(f"baseline: {base['status']} ({base['lines']} lines, {base['segments']} segment(s))")
        if base["status"] != "intact":
            print("drill: the real ledger is already broken; run verify first")
            return 1

        def copy():
            c = tempfile.mkdtemp(dir=tmp)
            for p in segments(d) + [os.path.join(d, "ledger.head.json")]:
                if os.path.exists(p):
                    shutil.copy2(p, c)
            return c

        def target(cdir):
            """The segment with the most lines, so a middle line always exists."""
            files = segments(cdir)
            return max(files, key=lambda f: sum(1 for _ in open(f, "rb")))

        cases = []
        c = copy()
        cur = target(c)
        lines = open(cur, "rb").read().splitlines(keepends=True)
        mid = max(1, len(lines) // 2)
        e = json.loads(lines[mid])
        e["ts"] = "2000-01-01T00:00:00.000Z"
        lines[mid] = canonical(e) + b"\n"
        open(cur, "wb").writelines(lines)
        cases.append(("edit one field of a middle line", c))
        c = copy()
        cur = target(c)
        lines = open(cur, "rb").read().splitlines(keepends=True)
        del lines[max(1, len(lines) // 2)]
        open(cur, "wb").writelines(lines)
        cases.append(("delete one middle line", c))
        c = copy()
        cur = ledger_path(c)
        lines = open(cur, "rb").read().splitlines(keepends=True)
        last_cp = max((i for i, ln in enumerate(lines) if b'"kind":"checkpoint"' in ln), default=None)
        if last_cp is not None and last_cp > 0:
            open(cur, "wb").writelines(lines[:last_cp])
            cases.append(("truncate the tail from the last checkpoint on", c))
        else:
            print("SKIPPED   truncation: no checkpoint in the current segment yet; run `checkpoint` first")
        for label, cdir in cases:
            if label.startswith("truncate") and not os.path.exists(os.path.join(cdir, "ledger.head.json")):
                print(f"SKIPPED   {label}: no head anchor yet, so truncation is undetectable; run `checkpoint` "
                      f"(SessionEnd also writes one)")
                continue
            r = verify(cdir)
            detected = r["status"] != "intact"
            ok = ok and detected
            print(f"{'DETECTED' if detected else 'MISSED  '}  {label}: verify exit {0 if not detected else 1}; "
                  f"first break {r['first_break']}")
        print("drill passed: every tampering was detected" if ok else "drill FAILED: a tampering went unnoticed")
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def keygen(kind):
    kd = key_dir()
    os.makedirs(kd, mode=0o700, exist_ok=True)
    if kind == "--hmac":
        path = os.path.join(kd, "hmac.key")
        if os.path.exists(path):
            print(f"exists, not overwritten: {path}")
            return 1
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(os.urandom(32).hex())
        print(f"created {path} (mode 600). Auditors need this same secret to check HMAC signatures.")
        return 0
    if kind == "--ed25519":
        path = os.path.join(kd, "ed25519.key")
        if os.path.exists(path):
            print(f"exists, not overwritten: {path}")
            return 1
        try:
            from cryptography.hazmat.primitives import serialization
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        except ImportError:
            print("Ed25519 needs the 'cryptography' package (pip install cryptography); use --hmac for stdlib only")
            return 1
        priv = Ed25519PrivateKey.generate()
        pem = priv.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(pem)
        pub = priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
        with open(os.path.join(kd, "ed25519.pub"), "w") as f:
            f.write(pub + "\n")
        print(f"created {path} (mode 600) and ed25519.pub; give auditors the public key: {pub}")
        return 0
    print("usage: keygen --hmac | --ed25519")
    return 2


def status():
    d = audit_dir()
    files = segments(d)
    seq, h, corrupt = tail_state(d)
    st, readable = load_circuit(d)
    opened = [a for a, v in st.get("agents", {}).items() if v.get("open")]
    print(f"ledger dir   {d}")
    print(f"segments     {len(files)}; current size {os.path.getsize(ledger_path(d)) if os.path.exists(ledger_path(d)) else 0} bytes")
    print(f"last line    seq {seq} hash {h[:16]}{' (unparseable tail)' if corrupt else ''}")
    print(f"head anchor  {'present' if os.path.exists(os.path.join(d, 'ledger.head.json')) else 'missing'}")
    print(f"breaker      {'UNREADABLE (treated as open)' if not readable else ('open: ' + ', '.join(opened + (['*'] if st.get('global_open') else []))) if (opened or st.get('global_open')) else 'closed'}")
    kd = key_dir()
    keys = [k for k in ("ed25519.key", "hmac.key") if os.path.exists(os.path.join(kd, k))]
    print(f"signing      {', '.join(keys) if keys else 'none (receipts and checkpoints unsigned)'} in {kd}")
    print(f"profile      {load_config()['profile']}")
    return 0


def reset_circuit(agent=None):
    d = audit_dir()
    with Locked(d, ".circuit.lock"):
        st, _ = load_circuit(d)
        if agent:
            st.setdefault("agents", {}).pop(agent, None)
        else:
            st = {"agents": {}, "parse_errors": 0, "global_open": False}
        save_circuit(d, st)
    append_entries([{"kind": "circuit", "state": "reset", "agent": agent or "*", "origin": "user-cli"}], d)
    print(f"circuit breaker closed for {agent or 'all agents'}")
    return 0


def export(args):
    frm = args[args.index("--from") + 1] if "--from" in args else ""
    to = args[args.index("--to") + 1] if "--to" in args else "9999"
    rows = []
    for path in segments():
        with open(path, "rb") as f:
            for raw in f:
                try:
                    e = json.loads(raw)
                except ValueError:
                    continue
                if frm <= str(e.get("ts", "")) <= to:
                    rows.append(e)
    if "--csv" in args:
        cols = ["seq", "ts", "kind", "event", "origin", "session", "agent", "tool", "argv0", "decision", "outcome",
                "action_class", "input_sha256", "result_sha256", "hash"]
        w = csv.DictWriter(sys.stdout, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    else:
        for r in rows:
            print(json.dumps(r, sort_keys=True, ensure_ascii=False))
    return 0


def seal(on):
    path = ledger_path()
    if sys.platform == "darwin":
        r = subprocess.run(["chflags", "uappnd" if on else "nouappnd", path], capture_output=True, text=True)
        print(r.stderr.strip() or f"{'sealed' if on else 'unsealed'} {path}")
        return r.returncode
    print(f"run as root: chattr {'+a' if on else '-a'} {path}   (Linux append-only attribute)")
    return 0


# ---------------------------------------------------------------------------------- self-test
def self_test():
    root = tempfile.mkdtemp(prefix="audit-test-")
    keys = ("MASTER_AUDIT_DIR", "MASTER_AUDIT_KEY_DIR", "MASTER_AUDIT_OFF", "MASTER_GUARD_PROFILE",
            "MASTER_AUDIT_PROFILE", "MASTER_AUDIT_PLAIN_PATHS", "CLAUDE_PROJECT_DIR", "CLAUDE_CONFIG_DIR")
    old = {k: os.environ.get(k) for k in keys}
    passed = failed = 0
    slowest = 0.0

    def check(name, cond):
        nonlocal passed, failed
        if cond:
            passed += 1
        else:
            failed += 1
            print(f"FAIL: {name}")

    def ev(p):
        nonlocal slowest
        t = time.time()
        out = evaluate(p)
        slowest = max(slowest, (time.time() - t) * 1000)
        return out or {}

    def decision(out):
        return (out.get("hookSpecificOutput") or {}).get("permissionDecision")

    try:
        for k in keys:
            os.environ.pop(k, None)
        d = os.path.join(root, "audit")
        proj = os.path.join(root, "proj")
        os.makedirs(os.path.join(proj, ".claude"))
        os.environ.update(MASTER_AUDIT_DIR=d, MASTER_AUDIT_KEY_DIR=os.path.join(root, "keys"),
                          CLAUDE_CONFIG_DIR=os.path.join(root, "cfg"), CLAUDE_PROJECT_DIR=proj)
        settings = os.path.join(proj, ".claude", "settings.json")
        with open(settings, "w") as f:
            json.dump({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "x"}]}]}}, f)
        s = {"session_id": "S1", "cwd": proj}
        ev(dict(s, hook_event_name="SessionStart", source="startup"))
        ev(dict(s, hook_event_name="UserPromptSubmit", prompt="deploy the secret-project now"))
        out = ev(dict(s, hook_event_name="PreToolUse", tool_name="Bash", tool_use_id="t1",
                      tool_input={"command": "FOO=1 sudo git push origin main"}))
        check("pre tool: no decision when breaker closed", out == {})
        ev(dict(s, hook_event_name="PostToolUse", tool_name="Bash", tool_use_id="t1",
                tool_input={"command": "git push origin main"}, tool_response={"stdout": "ok"}, duration_ms=120))
        ev(dict(s, hook_event_name="PostToolUse", tool_name="Read", tool_use_id="t2",
                tool_input={"file_path": proj + "/a.py"}, tool_response="x"))
        text = open(ledger_path(d), encoding="utf-8").read()
        check("prompt text never written", "secret-project" not in text)
        check("command text never written", "origin main" not in text)
        check("argv0 recorded through env and sudo", '"argv0":"git"' in text)
        check("receipt for git push", '"action_class":"outbound"' in text and text.count('"kind":"receipt"') == 1)
        check("path stored as digest by default", proj + "/a.py" not in text)
        r = verify(d)
        check("fresh ledger verifies", r["status"] == "intact" and r["receipts"] == 1)

        # breaker: three auto-mode denials
        for i in range(3):
            ev(dict(s, hook_event_name="PermissionDenied", tool_name="Bash", tool_use_id=f"d{i}",
                    tool_input={"command": "rm -rf /tmp/x"}, reason="[Irreversible Local Destruction]"))
        out = ev(dict(s, hook_event_name="PreToolUse", tool_name="Bash", tool_use_id="t3", tool_input={"command": "ls"}))
        check("breaker open -> ask on Bash", decision(out) == "ask" and "reset-circuit" in out["hookSpecificOutput"]["permissionDecisionReason"])
        check("breaker open -> Read not gated", ev(dict(s, hook_event_name="PreToolUse", tool_name="Read", tool_input={"file_path": "x"})) == {})
        check("breaker open -> other agent not gated",
              decision(ev(dict(s, hook_event_name="PreToolUse", tool_name="Bash", agent_id="sub1", tool_input={"command": "ls"}))) is None)
        ev(dict(s, hook_event_name="PostToolUse", tool_name="Bash", tool_input={"command": "ls"}, tool_response={}))
        check("success does not close an open breaker",
              decision(ev(dict(s, hook_event_name="PreToolUse", tool_name="Bash", tool_input={"command": "ls"}))) == "ask")
        sys_stdout = sys.stdout
        sys.stdout = open(os.devnull, "w")
        try:
            reset_circuit()
        finally:
            sys.stdout.close()
            sys.stdout = sys_stdout
        check("reset closes breaker", decision(ev(dict(s, hook_event_name="PreToolUse", tool_name="Bash", tool_input={"command": "ls"}))) is None)
        # guard decisions through the API also count
        for i in range(3):
            append_guard_decision("risky-action-gate", "deny", dict(s, hook_event_name="PreToolUse", tool_name="Bash",
                                                                     tool_input={"command": "git push -f"}), ["force-push"])
        check("guard denies open breaker",
              decision(ev(dict(s, hook_event_name="PreToolUse", tool_name="Write", tool_input={"file_path": "a"}))) == "ask")
        with open(_circuit_path(d), "w") as f:
            f.write("{not json")
        check("unreadable breaker state fails closed",
              decision(ev(dict(s, hook_event_name="PreToolUse", tool_name="Bash", tool_input={"command": "ls"}))) == "ask")
        os.remove(_circuit_path(d))
        # parse errors
        for _ in range(3):
            evaluate(None, raw_ok=False)
        check("3 unparseable payloads open the global breaker",
              decision(ev(dict(s, hook_event_name="PreToolUse", tool_name="Bash", agent_id="x", tool_input={"command": "ls"}))) == "ask")
        os.remove(_circuit_path(d))

        # subagents, failure, config change
        ev(dict(s, hook_event_name="SubagentStart", agent_id="a1", agent_type="Explore"))
        ev(dict(s, hook_event_name="SubagentStop", agent_id="a1", agent_type="Explore", last_assistant_message="done"))
        ev(dict(s, hook_event_name="PostToolUseFailure", tool_name="Bash", tool_input={"command": "make"}, error="Exit code 2"))
        with open(settings, "w") as f:
            json.dump({"disableAllHooks": True}, f)
        out = ev(dict(s, hook_event_name="ConfigChange", source="project_settings", file_path=settings))
        check("standard profile logs but does not block hook removal", out == {} and '"weakens_guards"' in open(ledger_path(d)).read())
        with open(settings, "w") as f:
            json.dump({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "x"}]}]}}, f)
        ev(dict(s, hook_event_name="ConfigChange", source="project_settings", file_path=settings))
        os.environ["MASTER_GUARD_PROFILE"] = "strict"
        with open(settings, "w") as f:
            json.dump({"enabledPlugins": {"z2o-guards@zero-to-one-os": False}}, f)
        out = ev(dict(s, hook_event_name="ConfigChange", source="project_settings", file_path=settings))
        check("strict profile blocks disabling the guard plugin", out.get("decision") == "block")
        out = ev(dict(s, hook_event_name="ConfigChange", source="policy_settings", file_path=settings))
        check("policy settings never blocked", out.get("decision") is None)
        os.environ.pop("MASTER_GUARD_PROFILE")
        ev(dict(s, hook_event_name="StopFailure", error="rate_limit", error_details="429 Too Many Requests"))
        last = json.loads(open(ledger_path(d), "rb").read().splitlines()[-1])
        check("StopFailure recorded with type and digest only", last.get("event") == "StopFailure"
              and last.get("error") == "rate_limit" and "Too Many" not in json.dumps(last))
        ev(dict(s, hook_event_name="SessionEnd", reason="other"))
        r = verify(d)
        check("ledger with all event kinds verifies", r["status"] == "intact" and os.path.exists(os.path.join(d, "ledger.head.json")))

        # tamper detection
        lines = open(ledger_path(d), "rb").read().splitlines(keepends=True)
        bad = list(lines)
        e = json.loads(bad[3])
        e["agent"] = "someone-else"
        bad[3] = canonical(e) + b"\n"
        open(ledger_path(d), "wb").writelines(bad)
        r = verify(d)
        check("edited line detected at its position", r["status"] == "broken" and r["first_break"].endswith(":4"))
        bad = lines[:5] + lines[6:]
        open(ledger_path(d), "wb").writelines(bad)
        check("deleted line detected", verify(d)["status"] == "broken")
        open(ledger_path(d), "wb").writelines(lines[:-1])
        check("tail truncation detected by head anchor", verify(d)["status"] == "broken")
        open(ledger_path(d), "wb").writelines(lines)
        check("restored ledger verifies", verify(d)["status"] == "intact")
        sys.stdout = open(os.devnull, "w")
        try:
            drill_rc = drill(d)
        finally:
            sys.stdout.close()
            sys.stdout = sys_stdout
        check("drill detects all three tamperings", drill_rc == 0)

        # corrupt tail: chained over, still reported
        with open(ledger_path(d), "ab") as f:
            f.write(b'{"partial": \n')
        ev(dict(s, hook_event_name="UserPromptSubmit", prompt="after crash"))
        r = verify(d)
        check("corrupt line reported, chain continues after it", r["status"] == "broken" and "not valid JSON" in " ".join(r["errors"])
              and len(r["errors"]) == 1)

        # rotation keeps the chain across segments
        d2 = os.path.join(root, "audit2")
        os.environ["MASTER_AUDIT_DIR"] = d2
        os.makedirs(d2)
        with open(os.path.join(d2, "config.json"), "w") as f:
            json.dump({"max_bytes": 1500, "checkpoint_every": 7}, f)
        for i in range(40):
            ev({"hook_event_name": "UserPromptSubmit", "session_id": "R", "prompt": f"p{i}"})
        r = verify(d2)
        check("rotation produced segments", r["segments"] > 2)
        check("chain verifies across segments with periodic checkpoints", r["status"] == "intact")
        first_rot = segments(d2)[0]
        data = open(first_rot, "rb").read().splitlines(keepends=True)
        open(first_rot, "wb").writelines(data[:-1])
        check("line removed at a segment boundary detected", verify(d2)["status"] == "broken")

        # concurrency: parallel writers keep one chain
        d3 = os.path.join(root, "audit3")
        env = dict(os.environ, MASTER_AUDIT_DIR=d3)
        procs = [subprocess.Popen([sys.executable, os.path.abspath(__file__)], stdin=subprocess.PIPE, env=env,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for _ in range(8)]
        for i, p in enumerate(procs):
            p.communicate(json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": f"c{i}", "prompt": "x"}).encode())
        r = verify(d3)
        check("8 concurrent writers produce one valid chain", r["status"] == "intact" and r["lines"] == 9)

        # signatures
        os.environ["MASTER_AUDIT_DIR"] = d4 = os.path.join(root, "audit4")
        sys.stdout = open(os.devnull, "w")
        try:
            keygen("--hmac")
        finally:
            sys.stdout.close()
            sys.stdout = sys_stdout
        ev({"hook_event_name": "PostToolUse", "session_id": "K", "tool_name": "mcp__mail__send_email", "tool_input": {"to": "a"},
            "tool_response": {"ok": True}})
        ev({"hook_event_name": "SessionEnd", "session_id": "K", "reason": "other"})
        r = verify(d4, strict=True)
        check("hmac-signed receipt and checkpoint pass strict verify", r["status"] == "intact" and r["signed"] == 2)
        lines = open(ledger_path(d4), "rb").read().splitlines(keepends=True)
        for i, ln in enumerate(lines):
            e = json.loads(ln)
            if "sig" in e:
                e["sig"]["value"] = "0" * 64
                lines[i] = canonical(e) + b"\n"
                break
        open(ledger_path(d4), "wb").writelines(lines)
        check("forged signature detected", verify(d4)["status"] == "broken")
        try:
            import cryptography  # noqa: F401
            os.remove(os.path.join(key_dir(), "hmac.key"))
            sys.stdout = open(os.devnull, "w")
            try:
                keygen("--ed25519")
            finally:
                sys.stdout.close()
                sys.stdout = sys_stdout
            os.environ["MASTER_AUDIT_DIR"] = d5 = os.path.join(root, "audit5")
            ev({"hook_event_name": "PostToolUse", "session_id": "E", "tool_name": "Bash",
                "tool_input": {"command": "terraform apply -auto-approve"}, "tool_response": {}})
            ev({"hook_event_name": "SessionEnd", "session_id": "E", "reason": "other"})
            check("ed25519 receipts verify with the public key", verify(d5, strict=True)["status"] == "intact")
        except ImportError:
            pass

        # strict verify requires signatures; kill switch leaves a visible notice
        os.environ["MASTER_AUDIT_DIR"] = d6 = os.path.join(root, "audit6")
        os.environ["MASTER_AUDIT_KEY_DIR"] = os.path.join(root, "nokeys")
        ev({"hook_event_name": "PostToolUse", "session_id": "U", "tool_name": "Bash", "tool_input": {"command": "git push"}, "tool_response": {}})
        ev({"hook_event_name": "SessionEnd", "session_id": "U", "reason": "other"})
        check("unsigned receipt fails strict, passes standard", verify(d6, strict=True)["status"] == "broken" and verify(d6)["status"] == "intact")
        os.environ["MASTER_AUDIT_OFF"] = "1"
        n_before = verify(d6)["lines"]
        ev({"hook_event_name": "SessionStart", "session_id": "O", "cwd": proj})
        ev({"hook_event_name": "PreToolUse", "session_id": "O", "tool_name": "Bash", "tool_input": {"command": "ls"}})
        check("kill switch records only a SessionStart notice", verify(d6)["lines"] == n_before + 1)
        os.environ.pop("MASTER_AUDIT_OFF")
        check("time budget (slowest hook call < 500 ms)", slowest < 500)
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(root, ignore_errors=True)
    print(f"self-test: {passed}/{passed + failed} passed; slowest hook call {slowest:.0f} ms")
    return 0 if failed == 0 else 1


def main(argv):
    if not argv:
        raw = ""
        try:
            raw = sys.stdin.read()
            payload = json.loads(raw) if raw.strip() else None
            ok = isinstance(payload, dict)
        except (ValueError, OSError):
            payload, ok = None, False
        try:
            out = evaluate(payload, raw_ok=ok) if (ok or raw.strip()) else None
            if out:
                print(json.dumps(out, ensure_ascii=False))
        except Exception:
            pass
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "--self-test":
        return self_test()
    if cmd == "verify":
        if "--dir" in rest:
            os.environ["MASTER_AUDIT_DIR"] = rest[rest.index("--dir") + 1]
        pub = hk = None
        if "--pubkey" in rest:
            with open(rest[rest.index("--pubkey") + 1], encoding="utf-8") as f:
                pub = bytes.fromhex(f.read().strip())
        if "--hmac-key" in rest:
            with open(rest[rest.index("--hmac-key") + 1], "rb") as f:
                hk = f.read().strip()
        r = verify(strict="--strict" in rest, pubkey=pub, hmac_key=hk)
        if "--json" in rest:
            print(json.dumps(r, indent=1))
        else:
            print(f"{r['status'].upper()}: {r['lines']} lines in {r['segments']} segment(s), last seq {r['last_seq']} at "
                  f"{r['last_ts']}, {r['receipts']} receipts, {r['signed']} signed")
            for e in r["errors"][:20]:
                print(f"  error   {e}")
            for w in r["warnings"][:20]:
                print(f"  warning {w}")
            if r["first_break"]:
                print(f"first broken line: {r['first_break']}")
        return {"intact": 0, "broken": 1}.get(r["status"], 2)
    if cmd == "drill":
        if "--dir" in rest:
            return drill(rest[rest.index("--dir") + 1])
        return drill()
    if cmd == "checkpoint":
        w = append_entries([{"kind": "checkpoint", "origin": "user-cli"}], audit_dir(), load_config())
        print(f"checkpoint at seq {w[-1]['seq']} hash {w[-1]['hash']}")
        return 0
    if cmd == "status":
        return status()
    if cmd == "reset-circuit":
        return reset_circuit(rest[rest.index("--agent") + 1] if "--agent" in rest else None)
    if cmd == "keygen":
        return keygen(rest[0] if rest else "")
    if cmd == "export":
        return export(rest)
    if cmd == "append":
        try:
            payload = json.loads(sys.stdin.read() or "{}")
        except ValueError:
            payload = {}
        origin = rest[rest.index("--origin") + 1] if "--origin" in rest else "external"
        decision = rest[rest.index("--decision") + 1] if "--decision" in rest else "allow"
        reasons = [rest[i + 1] for i, a in enumerate(rest) if a == "--reason" and i + 1 < len(rest)]
        return 0 if append_guard_decision(origin, decision, payload, reasons) else 1
    if cmd in ("seal", "unseal"):
        return seal(cmd == "seal")
    print(__doc__.split("Commands")[1].split("Policy entry points")[0], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
