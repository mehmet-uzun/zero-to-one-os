#!/usr/bin/env python3
"""Provider-neutral preflight for an account-service CLI (stdlib only).

Checks: binary on PATH, version, optional auth status command, optional required environment
variable names (presence only, values are never printed).

Usage:
  python3 cli_preflight.py gog --auth-cmd "gog --json auth status"
  python3 cli_preflight.py himalaya --auth-cmd "himalaya account list" --env MAIL_ACCOUNT
  python3 cli_preflight.py gws --json
  python3 cli_preflight.py --self-test
Exit code: 0 when installed and (if given) auth command succeeds; 1 otherwise.
"""
import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys


def run(cmd, timeout=15):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, "", str(e)


def check(cli, auth_cmd=None, env_names=()):
    checks = []
    path = shutil.which(cli)
    if not path:
        checks.append({"name": "installed", "status": "FAIL", "message": f"{cli} not found on PATH",
                       "fix": "install it with your package manager"})
        return checks
    checks.append({"name": "installed", "status": "PASS", "message": path})
    for flag in ("--version", "version", "-V"):
        rc, out, err = run([cli, flag])
        if rc == 0 and (out or err):
            checks.append({"name": "version", "status": "PASS", "message": (out or err).splitlines()[0][:120]})
            break
    else:
        checks.append({"name": "version", "status": "WARN", "message": "no version output"})
    for name in env_names:
        state = "PASS" if os.environ.get(name) else "WARN"
        checks.append({"name": f"env:{name}", "status": state, "message": "set" if state == "PASS" else "not set"})
    if auth_cmd:
        rc, out, err = run(shlex.split(auth_cmd), timeout=20)
        text = (out or err)[:200].replace("\n", " ")
        if rc == 0:
            checks.append({"name": "auth", "status": "PASS", "message": text or "ok"})
        else:
            checks.append({"name": "auth", "status": "FAIL", "message": text or f"exit {rc}",
                           "fix": "report the exact setup step to the user; do not run OAuth setup unprompted"})
    return checks


def exit_code(checks):
    return 1 if any(c["status"] == "FAIL" for c in checks) else 0


def self_test():
    c = check("definitely-not-a-real-cli-xyz")
    assert exit_code(c) == 1
    c = check(sys.executable and os.path.basename(sys.executable) or "python3", auth_cmd=f"{shlex.quote(sys.executable)} -c pass")
    assert exit_code(c) == 0, c
    c = check(os.path.basename(sys.executable), auth_cmd=f"{shlex.quote(sys.executable)} -c 'import sys; sys.exit(3)'")
    assert exit_code(c) == 1
    print("self-test ok")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cli", nargs="?")
    ap.add_argument("--auth-cmd", help="command that reports auth status (must be read-only)")
    ap.add_argument("--env", action="append", default=[], help="environment variable name that must be set")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.cli:
        ap.error("cli is required")
    checks = check(a.cli, a.auth_cmd, a.env)
    if a.json:
        print(json.dumps(checks, indent=2))
    else:
        for c in checks:
            print(f"[{c['status']}] {c['name']}: {c['message']}" + (f"\n       -> {c['fix']}" if c.get("fix") else ""))
    return exit_code(checks)


if __name__ == "__main__":
    sys.exit(main())
