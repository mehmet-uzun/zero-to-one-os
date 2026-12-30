#!/usr/bin/env python3
"""Start one or more servers, wait until their ports accept connections, run a command, stop the servers.

Usage
  python3 with_server.py --server "npm run dev" --port 5173 -- ./check-flow.sh
  python3 with_server.py \
    --server "cd backend && python3 server.py" --port 3000 \
    --server "cd frontend && npm run dev" --port 5173 \
    -- npx playwright test tests/smoke.spec.ts

Behavior
  - Each --server is a shell command (so `cd dir && ...` works) paired, in order, with one --port.
  - Servers start one after another; the next starts only when the previous port is ready.
  - A port that already accepts connections before its server starts is an error: the check
    would pass against the wrong process. Stop that process or run your command directly.
  - Server output goes to a log file per server (in --log-dir, default the temp directory),
    so it never fills a pipe or your context. The last lines are printed on failure.
  - The command after `--` runs without a shell; its exit code becomes this script's exit code.
  - Servers are always stopped at the end, including their child processes (process group).

Exit codes
  <n>  exit code of the command
  2    usage error, or a port was already in use
  3    a server exited early or did not open its port within --timeout

Adapted from an Apache-2.0 licensed helper of the same name (source repository and commit
are recorded in ../_meta.json): added log files instead of unread pipes, early-exit
detection, busy-port check and process-group shutdown.
"""
import argparse
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time

POSIX = os.name == "posix"


def port_open(host, port):
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def wait_ready(proc, host, port, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            return "exited with code %d" % proc.returncode
        if port_open(host, port):
            return None
        time.sleep(0.3)
    return "port %d not ready after %ds" % (port, timeout)


def tail(path, lines=20):
    try:
        with open(path, "r", errors="replace") as fh:
            return "".join(fh.readlines()[-lines:])
    except OSError:
        return ""


def stop(proc):
    if proc.poll() is not None:
        return
    try:
        if POSIX:
            os.killpg(proc.pid, signal.SIGTERM)
        else:
            proc.terminate()
        proc.wait(timeout=5)
    except (ProcessLookupError, PermissionError):
        pass
    except subprocess.TimeoutExpired:
        try:
            if POSIX:
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
        except (ProcessLookupError, PermissionError):
            pass
        proc.wait()


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Run a command while one or more servers are up; servers are stopped afterwards.")
    parser.add_argument("--server", action="append", dest="servers", required=True,
                        help="server shell command (repeatable, paired in order with --port)")
    parser.add_argument("--port", action="append", dest="ports", type=int, required=True,
                        help="port the matching server listens on (repeatable)")
    parser.add_argument("--host", default="localhost", help="host used for the readiness check (default: localhost)")
    parser.add_argument("--timeout", type=int, default=30, help="seconds to wait for each server (default: 30)")
    parser.add_argument("--log-dir", default=tempfile.gettempdir(),
                        help="directory for server logs (default: the temp directory)")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="command to run after `--`")
    args = parser.parse_args(argv)
    if args.command and args.command[0] == "--":
        args.command = args.command[1:]
    if not args.command:
        parser.error("no command given after --")
    if len(args.servers) != len(args.ports):
        parser.error("the number of --server and --port arguments must match")
    return args


def main(argv=None):
    args = parse_args(argv if argv is not None else sys.argv[1:])
    os.makedirs(args.log_dir, exist_ok=True)
    procs = []
    try:
        for i, (cmd, port) in enumerate(zip(args.servers, args.ports), 1):
            if port_open(args.host, port):
                print("Error: port %d already accepts connections; stop that process first." % port, file=sys.stderr)
                return 2
            log_path = os.path.join(args.log_dir, "with_server-%d-%d.log" % (port, os.getpid()))
            print("Starting server %d/%d on port %d: %s (log: %s)" % (i, len(args.servers), port, cmd, log_path))
            log = open(log_path, "wb")
            proc = subprocess.Popen(cmd, shell=True, stdout=log, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, start_new_session=POSIX)
            log.close()
            procs.append(proc)
            problem = wait_ready(proc, args.host, port, args.timeout)
            if problem:
                print("Error: server %d %s. Last log lines:\n%s" % (i, problem, tail(log_path)), file=sys.stderr)
                return 3
            print("Server ready on port %d" % port)
        print("Running: %s" % " ".join(args.command), flush=True)
        try:
            return subprocess.run(args.command).returncode
        except FileNotFoundError:
            print("Error: command not found: %s" % args.command[0], file=sys.stderr)
            return 127
    except KeyboardInterrupt:
        return 130
    finally:
        for proc in reversed(procs):
            stop(proc)
        if procs:
            print("Stopped %d server(s)" % len(procs))


if __name__ == "__main__":
    sys.exit(main())
