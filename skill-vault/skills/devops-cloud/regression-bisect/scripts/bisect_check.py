#!/usr/bin/env python3
"""Wrapper for `git bisect run`: turns a check command into bisect exit codes.

Exit codes
  0    good  - every run passed (and, in performance mode, the median time is within the limit)
  1    bad   - a run failed with a real failure (exit code in --fail-codes and, if given, a --symptom match)
  125  skip  - this commit cannot be judged: build failed, environment error, other exit code,
               failure without the expected symptom, timeout, command missing at this commit
  255  abort - usage error; git bisect run stops instead of marking commits

The check command comes after `--` and runs without a shell. Never paste user text into
--build or the command; build them yourself from the repository's documented commands.

Examples
  python3 bisect_check.py --symptom 'expected 3, got 4' -- npm test -- tests/cart.test.ts
  python3 bisect_check.py --build 'make' --env-error 'ModuleNotFoundError' -- pytest -q tests/test_cart.py
  python3 bisect_check.py --max-seconds 2.5 --runs 5 -- ./bin/report --fixture big.json
  git bisect run python3 "$TMPDIR/bisect_check.py" --symptom 'KeyError' -- pytest -q tests/test_x.py
"""
import argparse
import os
import re
import signal
import statistics
import subprocess
import sys
import tempfile
import time

GOOD, BAD, SKIP, ABORT = 0, 1, 125, 255
NAMES = {GOOD: "GOOD", BAD: "BAD", SKIP: "SKIP", ABORT: "ABORT"}


def build_parser():
    p = argparse.ArgumentParser(
        prog="bisect_check.py",
        description="Map a check command to git bisect exit codes (0 good, 1 bad, 125 skip).",
        epilog="Put the check command after --, for example: bisect_check.py --runs 3 -- pytest -q tests/test_x.py",
    )
    p.add_argument("--build", help="shell command run before the check, authored by you; failure or timeout means skip")
    p.add_argument("--fail-codes", default="1",
                   help="comma-separated exit codes that mean a real failure (default 1; cargo test uses 101; "
                        "a crash by signal shows as a negative code, for example --fail-codes=1,-11 for a segfault)")
    p.add_argument("--symptom", action="append", default=[],
                   help="regex that must appear in the output for a failure to count as bad (repeatable, any match)")
    p.add_argument("--env-error", action="append", default=[],
                   help="regex that marks an environment failure, for example 'ModuleNotFoundError|ECONNREFUSED' (repeatable)")
    p.add_argument("--runs", type=int, default=1,
                   help="run the check N times; bad if any run is a real failure, good only if all pass (default 1)")
    p.add_argument("--timeout", type=float, default=600.0, help="hard limit per run in seconds (default 600)")
    p.add_argument("--max-seconds", type=float,
                   help="performance mode: bad when the median passing run takes longer than this many seconds")
    p.add_argument("--cwd", help="directory to run the build and the check in (default: current directory)")
    p.add_argument("--log-dir", help="directory for per-commit logs (default: $TMPDIR/bisect-check)")
    p.add_argument("--label", help="label for this run in logs (default: short HEAD commit)")
    return p


def git_label(cwd):
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=cwd, capture_output=True,
                             text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return "unknown"


def kill_group(proc):
    """Stop the command and every process it started (test runners and build tools spawn children)."""
    try:
        if hasattr(os, "killpg"):
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except (OSError, ProcessLookupError):
        pass


def run(cmd, cwd, timeout):
    """Run cmd (list = no shell) in its own process group.

    Returns (returncode or None, output, seconds, timed_out, missing). A negative return code
    means the command was killed by that signal (-11 is a segmentation fault).
    """
    start = time.monotonic()
    try:
        proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                start_new_session=True)
    except (FileNotFoundError, PermissionError) as e:
        return None, str(e), time.monotonic() - start, False, True
    try:
        raw, _ = proc.communicate(timeout=timeout)
        return proc.returncode, raw.decode("utf-8", "replace"), time.monotonic() - start, False, False
    except subprocess.TimeoutExpired:
        kill_group(proc)
        try:
            raw, _ = proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            raw = b""
        return None, (raw or b"").decode("utf-8", "replace"), time.monotonic() - start, True, False


def any_match(patterns, text):
    return any(p.search(text) for p in patterns)


def main(argv):
    parser = build_parser()
    head = argv[:argv.index("--")] if "--" in argv else argv
    if "-h" in head or "--help" in head:
        parser.print_help()
        return GOOD
    if "--" not in argv:
        parser.print_usage(sys.stderr)
        print("bisect_check.py: put the check command after --", file=sys.stderr)
        return ABORT
    cut = argv.index("--")
    opts, cmd = argv[:cut], argv[cut + 1:]
    try:
        args = parser.parse_args(opts)
    except SystemExit as e:
        return GOOD if e.code == 0 else ABORT
    if not cmd:
        print("bisect_check.py: empty check command after --", file=sys.stderr)
        return ABORT
    try:
        fail_codes = {int(x) for x in args.fail_codes.split(",") if x.strip()}
        symptoms = [re.compile(x) for x in args.symptom]
        env_errors = [re.compile(x) for x in args.env_error]
    except (ValueError, re.error) as e:
        print("bisect_check.py: bad option value: %s" % e, file=sys.stderr)
        return ABORT
    if args.runs < 1:
        print("bisect_check.py: --runs must be at least 1", file=sys.stderr)
        return ABORT
    if 0 in fail_codes:
        print("bisect_check.py: exit code 0 cannot be a failure code", file=sys.stderr)
        return ABORT
    if args.max_seconds is not None and args.timeout <= args.max_seconds:
        print("bisect_check.py: --timeout must be larger than --max-seconds", file=sys.stderr)
        return ABORT

    cwd = args.cwd or os.getcwd()
    label = args.label or git_label(cwd)
    log_dir = args.log_dir or os.path.join(tempfile.gettempdir(), "bisect-check")
    os.makedirs(log_dir, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", label)[:60] or "run"
    log_path = os.path.join(log_dir, safe + ".log")
    perf = args.max_seconds is not None

    log_lines = []
    verdict, reason, durations = None, "", []

    if args.build:
        rc, out, secs, timed_out, missing = run(["bash", "-c", args.build], cwd, args.timeout)
        log_lines.append("### build (%.2fs, rc=%s)\n%s" % (secs, rc, out))
        if timed_out or missing or rc != 0:
            verdict, reason = SKIP, "build failed or timed out (rc=%s)" % rc

    if verdict is None:
        for i in range(args.runs):
            rc, out, secs, timed_out, missing = run(cmd, cwd, args.timeout)
            log_lines.append("### run %d (%.3fs, rc=%s)\n%s" % (i + 1, secs, rc, out))
            if missing:
                verdict, reason = SKIP, "check command not found at this commit"
            elif timed_out:
                if perf:
                    verdict, reason = BAD, "run %d hit the %.1fs timeout (slower than %.3fs)" % (i + 1, args.timeout, args.max_seconds)
                else:
                    verdict, reason = SKIP, "run %d timed out after %.1fs (hang or too slow to judge)" % (i + 1, args.timeout)
            elif env_errors and any_match(env_errors, out):
                verdict, reason = SKIP, "environment error matched in run %d" % (i + 1)
            elif rc == 0:
                durations.append(secs)
                continue
            elif perf:
                verdict, reason = SKIP, "check failed in performance mode (rc=%s); cannot time it" % rc
            elif rc in fail_codes:
                if symptoms and not any_match(symptoms, out):
                    verdict, reason = SKIP, "run %d failed (rc=%s) without the expected symptom" % (i + 1, rc)
                else:
                    verdict, reason = BAD, "run %d failed (rc=%s)" % (i + 1, rc)
            else:
                verdict, reason = SKIP, "run %d exited %s, not a failure code %s" % (i + 1, rc, sorted(fail_codes))
            break

    if verdict is None:
        if perf:
            med = statistics.median(durations)
            if med > args.max_seconds:
                verdict, reason = BAD, "median %.3fs > limit %.3fs over %d runs" % (med, args.max_seconds, len(durations))
            else:
                verdict, reason = GOOD, "median %.3fs <= limit %.3fs over %d runs" % (med, args.max_seconds, len(durations))
        else:
            verdict, reason = GOOD, "all %d runs passed" % args.runs

    try:
        with open(log_path, "w", encoding="utf-8") as fh:
            fh.write("label: %s\ncommand: %s\nverdict: %s (%s)\n\n" % (label, " ".join(cmd), NAMES[verdict], reason))
            fh.write("\n".join(log_lines))
        with open(os.path.join(log_dir, "summary.tsv"), "a", encoding="utf-8") as fh:
            fh.write("%s\t%s\t%s\n" % (label, NAMES[verdict], reason))
    except OSError:
        pass

    print("[bisect-check] %s %s: %s (log: %s)" % (label, NAMES[verdict], reason, log_path))
    return verdict


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(ABORT)
