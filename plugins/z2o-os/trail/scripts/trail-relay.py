#!/usr/bin/env python3
"""z2o-os hook: forwards Claude Code hook events to a local agenttrail Map daemon.

Flag off (feature "trail" in ~/.claude/master-local/flags.json or $AM_FLAGS_FILE; default off, see
plugins/commands/scripts/toggle/toggle.py): exits at once without reading stdin or touching the network.
Flag on: when the session cwd lies inside a repo whose daemon trailctl.py registered, a detached child
POSTs the event to http://127.0.0.1:<port>/hook and the hook returns immediately. The body is the same
JSON object upstream `agenttrail hook` relays, reduced to the fields the Map reads (tool output, file
contents and the transcript path are dropped, long strings are cut, common secret forms are masked).
Isolated workspaces (see isolated(); one reader for every plugin: _am_profile.py, the union of the isolated-dirs
list, AM_ISOLATED_* and the profile's isolated_dirs[]; a broken configuration isolates every path) mean "no data
leaves for a third-party service". The Map daemon is local
(127.0.0.1), so by default (trail.izole_ok true) events from isolated workspaces are forwarded like any other.
With trail.izole_ok false (toggle.py set trail izole_ok off) they are not: an event whose cwd or transcript is
isolated is dropped, and a tool_input field naming an isolated path or folder is replaced by "[isolated]"; the
same flag governs both the listed roots and the folder-name hash check. Secret masking applies either way.
Only daemons whose registered pid is alive and whose /whoami reports the registered repo and pid get the
event (a stale port may belong to an unrelated process). Any error: silent exit 0 (fail-open).

Child mode (internal): trail-relay.py --send <json [{port, repo, pid}]> reads the body from stdin, checks
each target's /whoami and POSTs it.
"""
import json, os, sys

SALT = "zero-to-one-os-leak-guard-v1"
# Salted SHA-256 of isolated workspace folder names (same scheme as guard/denylist.sha256). None: derived at run time
# from the isolated directories the reader returns (no name and no hash lives in this repository); tests may set a set.
ISOLATED_HASHES = None
DEFAULT_ON = False  # mirrors OZELLIKLER["trail"]["varsayilan"] in toggle.py
DEFAULT_IZOLE_OK = True  # same; trail only talks to 127.0.0.1
EVENTS = {"SessionStart", "PreToolUse", "PostToolUse", "Stop", "SubagentStop", "SessionEnd"}
INPUT_KEYS = ("file_path", "notebook_path", "command", "description", "pattern", "url", "query", "prompt", "subagent_type")
PATH_KEYS = ("file_path", "notebook_path", "pattern")
MAX_STR = 300
ISOLATED_MARK = "[isolated]"


def master_local():
    return os.path.join(os.path.expanduser("~"), ".claude", "master-local")


def flags_path():
    return os.environ.get("AM_FLAGS_FILE") or os.path.join(master_local(), "flags.json")


def trail_dir():
    return os.environ.get("AM_TRAIL_DIR") or os.path.join(master_local(), "trail")


def _flag(key, default):
    p = flags_path()
    if not os.path.exists(p):
        return default
    try:
        with open(p) as f:
            v = json.load(f).get("trail")
        if isinstance(v, dict) and isinstance(v.get(key), bool):
            return v[key]
    except (OSError, ValueError, AttributeError):
        pass
    return default


def flag_on():
    return _flag("on", DEFAULT_ON)


def izole_ok():
    """True (default): isolated workspaces are forwarded to the local daemon. False: the isolation checks apply."""
    return _flag("izole_ok", DEFAULT_IZOLE_OK)


_READER = []


def reader():
    """The vendored profile reader next to this file (_am_profile.py, a byte copy of plugins/z2o-os/scripts/profile.py made by
    tools/vendor-profile.py), loaded by path: the standard library has a module named profile. None when it cannot load."""
    if not _READER:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("am_profile", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_am_profile.py"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _READER.append(m)
        except Exception:
            _READER.append(None)
    return _READER[0]


def isolation_state():
    """Union of AM_ISOLATED_ROOTS, AM_ISOLATED_DIRS, isolated-roots.txt ($AM_ISOLATED_FILE), isolated-dirs.txt and the
    profile's isolated_dirs[] (one reader for every plugin). A broken source or a missing reader sets "error"."""
    P = reader()
    if P is None:
        return {"configured": True, "error": "profile reader missing", "dirs": [], "name_hashes": []}
    try:
        return P.isolation_state()
    except Exception as e:
        return {"configured": True, "error": e.__class__.__name__, "dirs": [], "name_hashes": []}


def isolated_roots():
    return list(isolation_state()["dirs"])


def _broken():
    return bool(isolation_state().get("error"))


def _norm(s):
    """Lower case without diacritics (NFKD, combining marks dropped; Turkish dotless i folded)."""
    import unicodedata
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return s.lower().replace("ı", "i")


def name_hashes():
    return ISOLATED_HASHES if ISOLATED_HASHES is not None else set(isolation_state().get("name_hashes") or [])


def name_hit(s):
    """True when a word of s (split on anything but letters and digits) starts with an isolated name,
    so Name_fw, Name.old, NameSuffix, "Name Suffix" and NAME with Turkish dotted I all match."""
    import hashlib, re
    hashes = name_hashes()
    if not hashes:
        return False
    for part in re.split(r"[\W_]+", _norm(str(s))):
        for i in range(1, len(part) + 1):
            if hashlib.sha256((SALT + part[:i]).encode()).hexdigest() in hashes:
                return True
    return False


def _under(cand, root):
    c, r = cand.lower(), root.rstrip(os.sep).lower()  # case-insensitive: APFS default and fail-closed elsewhere
    return c == r or c.startswith(r + os.sep)


def isolated(p, roots=None):
    """True when p sits under an isolated root (case-insensitive), or a folder-name word hashes to an
    isolated name (see name_hit). The dash split also catches Claude Code project folders such as
    -Users-me-<name>-app."""
    if not p:
        return False
    if _broken():
        return True  # fail-closed: an unreadable isolation configuration isolates every path
    roots = isolated_roots() if roots is None else roots
    if reader().under_any(p, roots):
        return True
    return any(name_hit(cand) for cand in {os.path.abspath(os.path.expanduser(str(p))), os.path.realpath(os.path.expanduser(str(p)))})


def isolated_text(s, roots=None, cwd=None):
    """True when free text (a command, glob, prompt) names an isolated root, absolute, ~-relative or relative
    to cwd, or contains an isolated folder name."""
    if not s:
        return False
    if _broken():
        return True
    import re
    roots = isolated_roots() if roots is None else roots
    low = str(s).lower()
    home = os.path.expanduser("~").rstrip(os.sep)
    for r in roots:
        forms = [r.rstrip(os.sep)]
        if forms[0].lower().startswith(home.lower() + os.sep):
            forms.append("~" + forms[0][len(home):])
        if cwd and _under(r, cwd) and r.rstrip(os.sep).lower() != cwd.rstrip(os.sep).lower():
            forms.append(os.path.relpath(r, cwd))
        for f in forms:
            if not f:
                continue
            # a relative form must start a word (optionally ./); absolute and ~ forms may sit anywhere
            sol = "" if f[0] in (os.sep, "~") else r"(?:^|(?<=[\s'\"`=(:]))(?:\./)?"
            if re.search(sol + re.escape(f.lower()) + r"(?=$|[\s'\"`;|&)/])", low):
                return True
    return name_hit(s)


def registry():
    """Daemons started by trailctl.py: [{repo, port, pid, ...}]."""
    out = []
    d = trail_dir()
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return out
    for n in names:
        if not n.endswith(".json"):
            continue
        try:
            with open(os.path.join(d, n)) as f:
                e = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(e, dict) and isinstance(e.get("repo"), str) and isinstance(e.get("port"), int) and 1024 <= e["port"] <= 65535:
            e["_file"] = os.path.join(d, n)
            out.append(e)
    return out


def inside(cwd, repo):
    return cwd == repo or cwd.startswith(repo.rstrip(os.sep) + os.sep)


_SECRET_WORD = r"(?:api[_-]?key|access[_-]?key|private[_-]?key|token|secret|password|passwd|pwd|credential)"
_KNOWN_PREFIX = (r"(?<![A-Za-z0-9])(?:sk-[A-Za-z0-9_-]{8,}|(?:sk|pk)-lf-[A-Za-z0-9-]{8,}|gh[pousr]_[A-Za-z0-9]{8,}"
                 r"|github_pat_[A-Za-z0-9_]{8,}|glpat-[A-Za-z0-9_-]{8,}|(?:AKIA|ASIA)[0-9A-Z]{8,}"
                 r"|xox[abprs]-[A-Za-z0-9-]{6,}|AIza[0-9A-Za-z_-]{20,})")
_VALUE = r"(\"[^\"]*\"|'[^']*'|\S+)"


def _mask(s):
    import re
    s = re.sub(r"(?i)(\b[a-z][a-z0-9+.-]*://)[^/\s:@]+:[^/\s@]+@", r"\1***:***@", s)  # user:pass@ in URLs
    s = re.sub(r"(?i)(authorization\s*[:=]\s*)[^\n'\"]+", r"\1***", s)  # whole header value, any scheme
    s = re.sub(r"(?i)(\bbearer\s+)\S+", r"\1***", s)
    s = re.sub(r"(?i)(--?[\w-]*" + _SECRET_WORD + r"[\w-]*(?:\s*=\s*|\s+))" + _VALUE, r"\1***", s)  # --password X
    s = re.sub(r"(?i)([\w.-]*" + _SECRET_WORD + r"[\w.-]*\s*[=:]\s*)" + _VALUE, r"\1***", s)  # KEY=value
    s = re.sub(r"(?i)(\b[\w-]*" + _SECRET_WORD + r"[\w-]*\s+)(?![-*])" + _VALUE, r"\1***", s)  # set aws_secret_x V
    if re.search(r"(?i)\b(?:mysql\w*|mariadb\w*)\b", s):
        s = re.sub(r"(\s-p)(?=\S)\S+", r"\1***", s)  # mysql -pSECRET
    s = re.sub(_KNOWN_PREFIX, "***", s)
    return s[:MAX_STR]


def _field(k, v, roots, cwd, guard=True):
    if guard and (isolated_text(v, roots, cwd) or (k in PATH_KEYS and isolated(os.path.join(cwd or os.sep, v), roots))):
        return ISOLATED_MARK
    return _mask(v)


def minimize(ev, roots=None, guard=True):
    """Keep exactly what agenttrail Map's handleHookEvent reads; with guard, fields naming an isolated path are replaced."""
    roots = (isolated_roots() if guard else []) if roots is None else roots
    out = {k: ev[k] for k in ("hook_event_name", "session_id", "cwd", "tool_name", "agent") if isinstance(ev.get(k), str)}
    cwd = out.get("cwd")
    ti = ev.get("tool_input")
    if isinstance(ti, dict):
        t = {k: _field(k, ti[k], roots, cwd, guard) for k in INPUT_KEYS if isinstance(ti.get(k), str)}
        if isinstance(ti.get("todos"), list):
            t["todos"] = [{"content": _field("content", str(x.get("content", "")), roots, cwd, guard), "status": str(x.get("status", ""))[:20]}
                          for x in ti["todos"][:50] if isinstance(x, dict)]
        out["tool_input"] = t
    return out


def pid_alive(pid):
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:  # exists but belongs to another user or sandbox session
        return True
    except OSError:
        return False


def _whoami(port):
    import http.client
    c = http.client.HTTPConnection("127.0.0.1", int(port), timeout=0.4)
    try:
        c.request("GET", "/whoami")
        r = c.getresponse()
        data = r.read()
        return json.loads(data) if r.status == 200 else None
    finally:
        c.close()


def send(targets, body):
    """POST body to each target whose /whoami reports the registered repo and pid."""
    import http.client
    for t in targets:
        try:
            w = _whoami(t["port"])
            if not (isinstance(w, dict) and w.get("repoPath") == t["repo"] and w.get("pid") == t["pid"]):
                continue
            c = http.client.HTTPConnection("127.0.0.1", int(t["port"]), timeout=0.4)
            c.request("POST", "/hook", body=body, headers={"Content-Type": "application/json"})
            c.getresponse().read()
            c.close()
        except Exception:
            pass


def main(argv):
    if argv[:1] == ["--send"]:
        send(json.loads(argv[1]), sys.stdin.buffer.read())
        return 0
    if not flag_on():
        return 0
    ev = json.loads(sys.stdin.read() or "{}")
    if not isinstance(ev, dict) or ev.get("hook_event_name") not in EVENTS:
        return 0
    cwd = os.path.abspath(ev.get("cwd") or os.getcwd())
    guard = not izole_ok()  # roots and the name-hash check follow the same flag
    roots = isolated_roots() if guard else []
    if guard and (isolated(cwd, roots) or isolated(ev.get("transcript_path"), roots)):
        return 0
    targets = {e["port"]: {"port": e["port"], "repo": e["repo"], "pid": e.get("pid")} for e in registry()
               if inside(cwd, e["repo"]) and not (guard and isolated(e["repo"], roots)) and pid_alive(e.get("pid"))}
    if not targets:
        return 0
    ev["cwd"] = cwd
    body = json.dumps(minimize(ev, roots, guard), ensure_ascii=False).encode()
    import subprocess
    child = subprocess.Popen([sys.executable, "-I", "-S", os.path.abspath(__file__), "--send",
                              json.dumps([targets[p] for p in sorted(targets)])],
                             stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             close_fds=True, start_new_session=True)
    child.stdin.write(body)
    child.stdin.close()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception:
        sys.exit(0)
