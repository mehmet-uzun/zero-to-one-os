#!/usr/bin/env python3
"""Start, stop and inspect local agenttrail Map daemons (vendored, patched build under ../vendor/agenttrail).

Usage:
  trailctl.py start [repo] [--port N]   start a Map daemon for repo (default: git root of cwd), print its URL
  trailctl.py stop [repo]               stop the daemon for repo; without repo stop all started here
  trailctl.py status [--json|--short]   list daemons; --short prints one statusline token (empty when idle)
  trailctl.py open [repo]               print the board URL(s); opening the browser is left to the user

State: pid, port and log per daemon under $AM_TRAIL_DIR or ~/.claude/master-local/trail/ (<id>.json, <id>.log).
The daemon binds 127.0.0.1 only and never runs `agenttrail init` or `autostart`; the home folder and its ancestors
are refused. Isolated workspaces mean "no data leaves for a third-party service"; the daemon is local, so they are
watched by default (trail.izole_ok true: the daemon gets AM_TRAIL_IZOLE_OK=1 and no isolated roots). With
trail.izole_ok false, isolated workspaces and folders that contain an isolated root are refused (exit 3) and the
daemon drops isolated paths itself. A changed flag reaches a running daemon after stop and start.
Requires Node.js 20+; the vendored Map has no npm dependencies, so nothing is installed.
Exit codes: 0 ok, 1 stop failed, 2 usage or refused path, 3 isolated workspace, 4 node missing or too old,
5 daemon failed to start.
"""
import importlib.util, json, os, signal, socket, subprocess, sys, tempfile, time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(os.path.dirname(HERE), "vendor", "agenttrail", "bin", "agenttrail.mjs")
PORTS = range(5330, 5345)


def _relay():
    spec = importlib.util.spec_from_file_location("trail_relay", os.path.join(HERE, "trail-relay.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


R = _relay()


def repo_root(p):
    p = os.path.abspath(os.path.expanduser(p))
    cur = p
    while True:
        if os.path.exists(os.path.join(cur, ".git")):
            return cur
        nxt = os.path.dirname(cur)
        if nxt == cur:
            return p
        cur = nxt


def ident(repo):
    import hashlib
    return hashlib.sha1(repo.encode()).hexdigest()[:12]


def whoami(port, timeout=0.4):
    import http.client
    try:
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
        c.request("GET", "/whoami")
        r = c.getresponse()
        data = r.read()
        c.close()
        return json.loads(data) if r.status == 200 else None
    except Exception:
        return None


def pid_alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except PermissionError:  # exists but belongs to another sandbox session
        return True
    except (OSError, ValueError, TypeError):
        return False


def live(e):
    """The daemon on e's port serves e's repo and reports e's pid (patched /whoami)."""
    w = whoami(e["port"])
    return bool(w and w.get("repoPath") == e["repo"] and w.get("pid") == e.get("pid"))


def url(port):
    return f"http://127.0.0.1:{port}"


def node_ok():
    try:
        v = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=5).stdout.strip()
        major = int(v.lstrip("v").split(".")[0])
    except Exception:
        return None, "node not found; install Node.js 20 or newer"
    if major < 20:
        return None, f"node {v} is too old; agenttrail Map needs Node.js 20 or newer"
    return v, ""


def free_port(taken):
    for p in PORTS:
        if p in taken:
            continue
        s = socket.socket()
        try:
            s.bind(("127.0.0.1", p))
            return p
        except OSError:
            continue
        finally:
            s.close()
    return None


def write_entry(e):
    d = R.trail_dir()
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    with os.fdopen(fd, "w") as f:
        json.dump({k: v for k, v in e.items() if not k.startswith("_")}, f, indent=1)
    os.replace(tmp, os.path.join(d, ident(e["repo"]) + ".json"))


def cmd_start(args):
    port = None
    if "--port" in args:
        i = args.index("--port")
        try:
            port = int(args[i + 1])
        except (IndexError, ValueError):
            print("usage: trailctl.py start [repo] [--port N]", file=sys.stderr)
            return 2
        args = args[:i] + args[i + 2:]
    repo = repo_root(args[0] if args else os.getcwd())
    guard = not R.izole_ok()
    roots = R.isolated_roots() if guard else []
    if guard and (R.isolated(repo, roots) or any(R._under(r, repo) for r in roots)):
        print("refused: isolated workspace (or a folder containing one) and trail.izole_ok is off; "
              "agenttrail is not started there", file=sys.stderr)
        return 3
    home = os.path.expanduser("~")
    if repo == os.sep or R._under(home, repo) or not os.path.isdir(repo):
        print(f"refused: {repo} is not a project folder", file=sys.stderr)
        return 2
    for e in R.registry():
        if e["repo"] == repo and live(e):
            print(f"already running: {repo} {url(e['port'])}")
            return 0
    ver, err = node_ok()
    if not ver:
        print(err, file=sys.stderr)
        return 4
    if not os.path.exists(BIN):
        print(f"vendored Map missing: {BIN}", file=sys.stderr)
        return 5
    taken = {e["port"] for e in R.registry() if e["repo"] != repo}
    port = port or free_port(taken)
    if not port:
        print("no free port in 5330-5344", file=sys.stderr)
        return 5
    d = R.trail_dir()
    os.makedirs(d, exist_ok=True)
    log = os.path.join(d, ident(repo) + ".log")
    env = {**os.environ, "AM_ISOLATED_ROOTS": os.pathsep.join(roots), "AM_TRAIL_IZOLE_OK": "" if guard else "1",
           "AM_ISOLATED_HASHES": ",".join(sorted(R.name_hashes())) if guard else ""}
    try:
        offset = os.path.getsize(log)  # earlier runs stay in the log; judge only what this run writes
    except OSError:
        offset = 0
    with open(log, "ab") as lf:
        child = subprocess.Popen(["node", BIN, repo, "--port", str(port), "--no-open"], cwd=d, env=env,
                                 stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
    found = pid = None
    deadline = time.time() + 6
    while time.time() < deadline and found is None:
        exited = child.poll() is not None
        for p in [port, *[q for q in PORTS if q != port]]:
            w = whoami(p, 0.2)
            if w and w.get("repoPath") == repo and w.get("port") == p and isinstance(w.get("pid"), int):
                found, pid = p, w["pid"]
                break
        if found is None:
            if exited:
                break
            time.sleep(0.2)
    if found is None:
        try:
            with open(log, "rb") as f:
                f.seek(offset)
                tail = f.read().decode(errors="replace")[-600:]
        except OSError:
            tail = ""
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(2)
            except subprocess.TimeoutExpired:
                child.kill()
        if "already running for this repo" in tail:
            print(f"another agenttrail instance already serves {repo}; not managed by trailctl:\n{tail.strip().splitlines()[-1]}")
            return 0
        print(f"daemon failed to start; log: {log}\n{tail}", file=sys.stderr)
        return 5
    write_entry({"repo": repo, "port": found, "pid": pid, "url": url(found), "node": ver, "log": log,
                 "started": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    print(f"{'started' if pid == child.pid else 'adopted running daemon'}: {repo} {url(found)}")
    return 0


def stop_entry(e):
    """Signal only a pid the daemon itself reports for this repo; returns (ok, note)."""
    pid = e.get("pid")
    if live(e):
        try:
            os.kill(int(pid), signal.SIGTERM)
        except PermissionError:
            return False, f"not permitted from this sandbox; run outside it or: kill {pid}"
        except OSError:
            pass
        for _ in range(30):
            if whoami(e["port"], 0.2) is None:
                break
            time.sleep(0.1)
        if live(e):
            return False, f"still running; kill {pid}"
    try:
        os.remove(e["_file"])
    except OSError:
        pass
    return True, ""


def cmd_stop(args):
    entries = R.registry()
    if args and args[0] != "--all":
        repo = repo_root(args[0])
        entries = [e for e in entries if e["repo"] == repo]
    if not entries:
        print("no trail daemon running")
        return 0
    rc = 0
    for e in entries:
        ok, note = stop_entry(e)
        print(f"{'stopped' if ok else 'stop failed'}: {e['repo']} {url(e['port'])}{' (' + note + ')' if note else ''}")
        rc = rc if ok else 1
    return rc


def cmd_status(args):
    rows = [{"repo": e["repo"], "url": url(e["port"]), "pid": e.get("pid"), "live": live(e), "started": e.get("started")}
            for e in R.registry()]
    flag = R.flag_on()
    if "--json" in args:
        print(json.dumps({"flag_on": flag, "izole_ok": R.izole_ok(), "daemons": rows}, ensure_ascii=False))
        return 0
    n = sum(r["live"] for r in rows)
    if "--short" in args:
        if flag:
            print(f"trail:{n}")
        elif n:
            print(f"trail:off({n} live)")
        return 0
    print(f"flag trail: {'on' if flag else 'off'}, izole_ok: {'on' if R.izole_ok() else 'off'}")
    if not rows:
        print("no trail daemon registered")
    for r in rows:
        print(f"{'live ' if r['live'] else 'stale'} {r['url']} {r['repo']}")
    return 0


def cmd_open(args):
    entries = R.registry()
    if args:
        repo = repo_root(args[0])
        entries = [e for e in entries if e["repo"] == repo]
    urls = [url(e["port"]) for e in entries if live(e)]
    if not urls:
        print("no live trail daemon; run: trailctl.py start [repo]", file=sys.stderr)
        return 2
    print("\n".join(urls))
    return 0


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if argv else 2
    cmds = {"start": cmd_start, "stop": cmd_stop, "status": cmd_status, "open": cmd_open}
    if argv[0] not in cmds:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    return cmds[argv[0]](argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
