#!/usr/bin/env python3
"""desktop_logs.py: read-only access to the desktop app's MCP logs and installed extensions.

    python3 desktop_logs.py --list [--json] [--root DIR]
    python3 desktop_logs.py --tail NAME [-n 80] [--root DIR]
    python3 desktop_logs.py --extensions [--json] [--ext-root DIR]

--list        MCP log files (mcp.log, mcp-server-<name>.log, any mcp*.log) with size and modification time.
--tail NAME   Last N lines of one log: NAME is a server name (mcp-server-<NAME>.log, case-insensitive),
              "mcp" for mcp.log, or an exact file name from --list. Secret-shaped values are masked.
--extensions  Installed desktop extensions (MCPB/DXT folders) with the server command from manifest.json,
              ready for `mcp_handshake.py --stdio`.

Directories: --root / --ext-root > profile mcp.desktop_log_dir / mcp.extensions_dir > platform default:
  darwin  ~/Library/Logs/Claude                and ~/Library/Application Support/Claude/Claude Extensions
  win32   %APPDATA%\\Claude\\logs               and %APPDATA%\\Claude\\Claude Extensions (not verified; Windows is outside v1)
  linux   none (no official desktop app): pass --root
The profile is read with the z2o-os reader (../../../../scripts/profile.py) when present.

Standard library only, Python 3.8+. Writes nothing. Exit codes: 0 ok (also "no directory"), 1 log not found, 2 usage.
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
import sys
from collections import deque

PROFILE_PY = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "scripts", "profile.py"))
MASKS = [
    (re.compile(r"sk-ant-[A-Za-z0-9_-]{8,}"), "sk-ant-***"),
    (re.compile(r"\b(gh[pousr]_|github_pat_)[A-Za-z0-9_]{10,}"), r"\1***"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{8,}"), "xox*-***"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AKIA***"),
    (re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}"), r"\1 ***"),
    (re.compile(r"(?i)((?:api[_-]?key|access[_-]?token|refresh[_-]?token|token|secret|password|passwd|client[_-]?secret)"
                r"[\"']?\s*[:=]\s*[\"']?)[^\s\"',}]{4,}"), r"\1***"),
]


def mask(line):
    for rx, rep in MASKS:
        line = rx.sub(rep, line)
    return line


def _profile_mcp():
    try:
        spec = importlib.util.spec_from_file_location("am_profile", PROFILE_PY)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.load().get("mcp") or {}
    except Exception:
        return {}


def default_dirs(platform=None, env=None):
    platform = platform or sys.platform
    env = os.environ if env is None else env
    home = env.get("HOME") or os.path.expanduser("~")
    if platform == "darwin":
        return (os.path.join(home, "Library", "Logs", "Claude"),
                os.path.join(home, "Library", "Application Support", "Claude", "Claude Extensions"))
    if platform.startswith("win"):
        app = env.get("APPDATA")
        if app:
            return os.path.join(app, "Claude", "logs"), os.path.join(app, "Claude", "Claude Extensions")
    return None, None


def resolve(args):
    prof = _profile_mcp()
    dlog, dext = default_dirs()
    log = args.root or prof.get("desktop_log_dir") or dlog
    ext = args.ext_root or prof.get("extensions_dir") or dext
    return (os.path.expanduser(log) if log else None), (os.path.expanduser(ext) if ext else None)


def log_files(d):
    out = []
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if name.lower().startswith("mcp") and name.lower().endswith(".log") and os.path.isfile(p):
            st = os.stat(p)
            out.append({"file": name, "bytes": st.st_size,
                        "modified": datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    return out


def find_log(d, name):
    files = [f["file"] for f in log_files(d)]
    want = {name.lower(), ("mcp-server-%s.log" % name).lower()}
    if name.lower() == "mcp":
        want.add("mcp.log")
    for f in files:
        if f.lower() in want:
            return f
    return None


def tail(path, n):
    with open(path, encoding="utf-8", errors="replace") as f:
        return list(deque((l.rstrip("\n") for l in f), maxlen=n))


def extensions(d):
    out = []
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if not os.path.isdir(p):
            continue
        row = {"folder": name, "manifest": False, "command": None}
        m = os.path.join(p, "manifest.json")
        try:
            with open(m, encoding="utf-8") as f:
                man = json.load(f)
            row["manifest"] = True
            row["name"] = man.get("name")
            row["version"] = man.get("version")
            cfg = ((man.get("server") or {}).get("mcp_config") or {})
            if cfg.get("command"):
                args = [str(a).replace("${__dirname}", p) for a in cfg.get("args") or []]
                row["command"] = " ".join([str(cfg["command"])] + args)
            row["server_type"] = (man.get("server") or {}).get("type")
        except (OSError, ValueError, AttributeError):
            pass
        for dep in ("pyproject.toml", "requirements.txt", "package.json"):
            if os.path.isfile(os.path.join(p, dep)):
                row.setdefault("dependency_files", []).append(dep)
        out.append(row)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list", action="store_true")
    g.add_argument("--tail", metavar="NAME")
    g.add_argument("--extensions", action="store_true")
    ap.add_argument("-n", type=int, default=80)
    ap.add_argument("--root", help="MCP log directory (overrides the profile and the platform default)")
    ap.add_argument("--ext-root", help="extensions directory")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.n < 1:
        print("error: -n must be positive", file=sys.stderr)
        return 2
    log_dir, ext_dir = resolve(a)
    if a.extensions:
        if not ext_dir or not os.path.isdir(ext_dir):
            print("no extensions directory%s; pass --ext-root" % (" at " + ext_dir if ext_dir else " for this platform"))
            return 0
        rows = extensions(ext_dir)
        if a.json:
            print(json.dumps({"dir": ext_dir, "extensions": rows}, indent=2))
        else:
            for r in rows:
                print("%s%s\n   command: %s%s" % (r["folder"], "" if r["manifest"] else "  (no manifest.json)", r["command"] or "-",
                                                  ("\n   files: " + ", ".join(r["dependency_files"])) if r.get("dependency_files") else ""))
        return 0
    if not log_dir or not os.path.isdir(log_dir):
        print("no Desktop log dir%s; pass --root" % (" at " + log_dir if log_dir else " for this platform"))
        return 0
    if a.list:
        rows = log_files(log_dir)
        if a.json:
            print(json.dumps({"dir": log_dir, "logs": rows}, indent=2))
        else:
            for r in rows:
                print("%-48s %10d  %s" % (r["file"], r["bytes"], r["modified"]))
            if not rows:
                print("no MCP log files in " + log_dir)
        return 0
    f = find_log(log_dir, a.tail)
    if not f:
        print("error: no MCP log for %r in %s (see --list)" % (a.tail, log_dir), file=sys.stderr)
        return 1
    for line in tail(os.path.join(log_dir, f), a.n):
        print(mask(line))
    return 0


if __name__ == "__main__":
    sys.exit(main())
