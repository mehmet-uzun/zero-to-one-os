#!/usr/bin/env python3
"""Allocate non-colliding local port slots for parallel git worktrees.

Slot n gives every service base + n * stride. Slot 0 is reserved for the main
checkout (it keeps the default ports). A slot is skipped when any of its ports
is recorded in another worktree's .worktree-ports.json, repeats inside the
slot, or is already bound on 127.0.0.1. The chosen map is written to
<worktree>/.worktree-ports.json as {"service": port}. Allocation is idempotent:
an existing file is kept unless --reallocate is given.

Only use this when the project runs servers or databases locally and two
checkouts may run at the same time. No network access: the bind test opens a
local socket on 127.0.0.1 and closes it.

Usage:
  python3 worktree_ports.py allocate --worktree PATH [--service app=3000 ...]
                                     [--stride 10] [--start-slot 1] [--reallocate]
                                     [--no-bind-check] [--format text|json]
  python3 worktree_ports.py list [--repo .] [--format text|json]
  python3 worktree_ports.py selftest

Exit codes: 0 ok, 1 no free slot, 2 usage or git error.
"""

import argparse
import errno
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

PORTS_FILE = ".worktree-ports.json"
DEFAULT_SERVICES = ["app=3000", "db=5432", "redis=6379"]
MAX_SLOTS = 200


class PortError(Exception):
    pass


def git(cwd, *args, check=True):
    proc = subprocess.run(["git", *args], cwd=str(cwd), text=True, capture_output=True)
    if check and proc.returncode != 0:
        raise PortError("git %s failed: %s" % (" ".join(args), proc.stderr.strip()))
    return proc.stdout.strip()


def worktree_paths(repo):
    paths = []
    for line in git(repo, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            paths.append(Path(line[len("worktree "):]).resolve())
    return paths


def read_ports(path):
    f = path / PORTS_FILE
    if not f.is_file():
        return None
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    return {k: v for k, v in data.items() if isinstance(v, int)}


def parse_services(items):
    services = {}
    for item in items:
        name, sep, port = item.partition("=")
        if not sep or not name or not port.isdigit():
            raise PortError("bad --service %r, expected name=port" % item)
        services[name] = int(port)
    if not services:
        raise PortError("no services given")
    return services


def bind_state(port):
    """'free' | 'busy' | 'unknown'"""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port))
        return "free"
    except OSError as exc:
        return "busy" if exc.errno == errno.EADDRINUSE else "unknown"
    finally:
        s.close()


def allocate(worktree, services, stride, start_slot, reallocate, bind_check):
    worktree = Path(worktree).resolve()
    if not worktree.is_dir():
        raise PortError("worktree path does not exist: %s" % worktree)
    all_wts = worktree_paths(worktree)
    if worktree not in all_wts:
        raise PortError("not a registered worktree: %s" % worktree)
    existing = read_ports(worktree)
    if existing and not reallocate:
        return {"worktree": str(worktree), "ports": existing, "slot": None, "reused": True, "warnings": []}
    used = set()
    for wt in all_wts:
        if wt == worktree:
            continue
        rec = read_ports(wt)
        if rec:
            used.update(rec.values())
    warnings = []
    for slot in range(start_slot, start_slot + MAX_SLOTS):
        ports = {name: base + slot * stride for name, base in services.items()}
        values = list(ports.values())
        if len(set(values)) != len(values) or any(p in used for p in values) or any(p > 65535 for p in values):
            continue
        if bind_check:
            states = {p: bind_state(p) for p in values}
            if any(s == "busy" for s in states.values()):
                continue
            unknown = [p for p, s in states.items() if s == "unknown"]
            if unknown:
                warnings.append("bind test unavailable for %s; collisions with non-repo services not checked" % unknown)
        (worktree / PORTS_FILE).write_text(json.dumps(ports, indent=2) + "\n", encoding="utf-8")
        if subprocess.run(["git", "check-ignore", "-q", PORTS_FILE], cwd=str(worktree)).returncode != 0:
            warnings.append("%s is not ignored; add it to .gitignore or to the file printed by "
                            "'git rev-parse --git-path info/exclude' so it is never committed" % PORTS_FILE)
        return {"worktree": str(worktree), "ports": ports, "slot": slot, "reused": False, "warnings": warnings}
    raise PortError("no free slot within %d slots; change --stride or the base ports" % MAX_SLOTS)


def list_ports(repo):
    rows = []
    for wt in worktree_paths(repo):
        rows.append({"worktree": str(wt), "ports": read_ports(wt)})
    seen, dupes = {}, []
    for r in rows:
        for p in (r["ports"] or {}).values():
            if p in seen:
                dupes.append(p)
            seen[p] = r["worktree"]
    return {"worktrees": rows, "duplicates": sorted(set(dupes))}


def env_lines(ports):
    return " ".join("%s_PORT=%d" % (k.upper().replace("-", "_"), v) for k, v in ports.items())


def selftest():
    tmp = Path(tempfile.mkdtemp(prefix="worktree-ports-selftest-"))
    env_keys = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@localhost",
                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@localhost"}
    saved = {k: os.environ.get(k) for k in env_keys}
    os.environ.update(env_keys)
    try:
        r = tmp / "repo"
        git(tmp, "init", "-q", "-b", "main", "repo")
        (r / ".gitignore").write_text(".worktrees/\n%s\n" % PORTS_FILE)
        git(r, "add", ".")
        git(r, "commit", "-qm", "init")
        git(r, "worktree", "add", "-q", "-b", "a", ".worktrees/a")
        git(r, "worktree", "add", "-q", "-b", "b", ".worktrees/b")
        svc = {"app": 43000, "db": 45432}
        a = allocate(r / ".worktrees/a", svc, 10, 1, False, False)
        b = allocate(r / ".worktrees/b", svc, 10, 1, False, False)
        a2 = allocate(r / ".worktrees/a", svc, 10, 1, False, False)
        lst = list_ports(r)
        checks = [
            ("first worktree gets slot 1", a["ports"] == {"app": 43010, "db": 45442}),
            ("second worktree skips used slot", b["ports"] == {"app": 43020, "db": 45452}),
            ("allocation is idempotent", a2["reused"] and a2["ports"] == a["ports"]),
            ("ignored file, no warning", not a["warnings"]),
            ("list has no duplicates", lst["duplicates"] == []),
            ("bind test runs", bind_state(43030) in ("free", "busy", "unknown")),
        ]
        (tmp / "plain").mkdir()
        try:
            allocate(tmp / "plain", svc, 10, 1, False, False)
            checks.append(("unregistered path rejected", False))
        except PortError:
            checks.append(("unregistered path rejected", True))
        for n, ok in checks:
            print("%s %s" % ("PASS" if ok else "FAIL", n))
        if all(ok for _, ok in checks):
            print("selftest OK")
            return 0
        return 1
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    if argv and argv[0] == "selftest":
        return selftest()
    ap = argparse.ArgumentParser(description="Allocate non-colliding local port slots for git worktrees.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    al = sub.add_parser("allocate", help="write <worktree>/.worktree-ports.json")
    al.add_argument("--worktree", required=True, help="path of the target worktree")
    al.add_argument("--service", action="append", help="name=base_port (repeatable; default app=3000 db=5432 redis=6379)")
    al.add_argument("--stride", type=int, default=10, help="port distance between slots (default 10)")
    al.add_argument("--start-slot", type=int, default=1, help="first slot to try; 0 is the main checkout (default 1)")
    al.add_argument("--reallocate", action="store_true", help="replace an existing map")
    al.add_argument("--no-bind-check", action="store_true", help="skip the 127.0.0.1 bind test")
    al.add_argument("--format", choices=["text", "json"], default="text")
    ls = sub.add_parser("list", help="show port maps of all worktrees and duplicates")
    ls.add_argument("--repo", default=".")
    ls.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "allocate":
            if args.stride < 1 or args.start_slot < 0:
                raise PortError("--stride must be >= 1 and --start-slot >= 0")
            res = allocate(args.worktree, parse_services(args.service or DEFAULT_SERVICES),
                           args.stride, args.start_slot, args.reallocate, not args.no_bind_check)
            if args.format == "json":
                print(json.dumps(res, indent=2))
            else:
                state = "kept existing map" if res["reused"] else "slot %d" % res["slot"]
                print("Ports for %s (%s): %s" % (res["worktree"], state,
                                                 ", ".join("%s=%d" % kv for kv in res["ports"].items())))
                print("Env suggestion: %s" % env_lines(res["ports"]))
                for w in res["warnings"]:
                    print("WARNING: %s" % w)
        else:
            res = list_ports(Path(args.repo).resolve())
            if args.format == "json":
                print(json.dumps(res, indent=2))
            else:
                for r in res["worktrees"]:
                    ports = r["ports"]
                    print("%s: %s" % (r["worktree"], ", ".join("%s=%d" % kv for kv in ports.items()) if ports else "-"))
                if res["duplicates"]:
                    print("DUPLICATE PORTS: %s" % res["duplicates"])
                    return 1
        return 0
    except PortError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1 if "no free slot" in str(exc) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
