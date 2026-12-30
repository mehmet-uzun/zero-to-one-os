#!/usr/bin/env python3
"""Run the vendored axe-core (or the a11y.js fallback) against a page through playwright-cli.

The page is a URL or a local HTML file or folder; local pages are served on 127.0.0.1 by a
throwaway http.server (file:// is not used). The browser is the installed Chrome
(`playwright-cli open --browser chrome`). axe-core is read from assets/axe-core/axe.min.js,
checked against its pinned SHA-256 and evaluated inside the page with `page.evaluate`, so it is
never downloaded and a page CSP cannot block it. The result is saved as JSON and the violations
are printed most severe first. Standard library only; Python 3.9+.

Every browser call is a plain argv whose first word is the CLI (no env prefix, no shell), run in
one fixed working folder (--workdir, default a new temporary folder): playwright-cli writes its
.playwright-cli/ logs and snapshots into its working directory, so they never land in the caller's
folder or a source tree. The folder is left in place and named on stderr. When
this script itself runs inside a sandbox that blocks the browser, use --emit-only: it writes the
runner file and prints the commands to run one by one, then --from-output formats the result.

Usage:
  python3 axe_run.py page.html --out OUT/axe.json
  python3 axe_run.py http://127.0.0.1:3000/ --out OUT/axe.json --best-practice
  python3 axe_run.py page.html --engine a11y --out OUT/a11y.json      # fallback probe
  python3 axe_run.py page.html --out OUT/axe.json --emit-only         # print the commands only
  python3 axe_run.py --from-output OUT/axe.raw.txt --out OUT/axe.json  # format a captured run

Exit codes: 0 no violation at or above --fail-on, 1 violations, 2 runtime error, 3 usage error.
"""
import argparse
import functools
import hashlib
import http.server
import json
import os
import shlex
import socket
import subprocess
import sys
import tempfile
import threading
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")
AXE_PATH = os.path.join(ASSETS, "axe-core", "axe.min.js")
A11Y_PATH = os.path.join(ASSETS, "a11y.js")
AXE_VERSION = "4.14.0"
AXE_SHA256 = "20c09fe157a8a34a30e241aaa1fcdade657734f08ab379ecfbeb7d45cc46e878"
DEFAULT_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]
IMPACTS = ["critical", "serious", "moderate", "minor"]
SANDBOX_HINT = ("the browser did not start. Inside a sandbox Chrome launch is often blocked "
                "(EPERM on ms-playwright, bootstrap_check_in 1100). Run this script outside the sandbox, "
                "or use --emit-only and run the printed playwright-cli commands one by one.")


class UsageError(Exception):
    pass


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def build_runner(engine, tags, source_path):
    """Return the run-code function text. The engine source is embedded as a JSON string."""
    source = json.dumps(read_text(source_path))
    if engine == "axe":
        options = json.dumps({"runOnly": {"type": "tag", "values": tags}, "resultTypes": ["violations", "incomplete"]})
        return (
            "async page => {\n"
            "  await page.waitForLoadState('load');\n"
            "  const source = " + source + ";\n"
            "  await page.evaluate(source);\n"
            "  const result = await page.evaluate(async options => {\n"
            "    const r = await window.axe.run(document, options);\n"
            "    return {testEngine: r.testEngine, testRunner: r.testRunner, url: r.url, timestamp: r.timestamp,\n"
            "      toolOptions: r.toolOptions, violations: r.violations, incomplete: r.incomplete,\n"
            "      passes: r.passes.length, inapplicable: r.inapplicable.length};\n"
            "  }, " + options + ");\n"
            "  return JSON.stringify(result);\n"
            "}\n"
        )
    if engine == "a11y":
        return (
            "async page => {\n"
            "  await page.waitForLoadState('load');\n"
            "  // a11y.js fallback probe\n"
            "  const source = " + source + ";\n"
            "  const result = await page.evaluate('(' + source + ')()');\n"
            "  return JSON.stringify(result);\n"
            "}\n"
        )
    raise UsageError("unknown engine %r" % engine)


def parse_output(text):
    """Extract the result object from playwright-cli output (raw value, quoted JSON or noisy lines)."""
    def decode(chunk):
        value = json.loads(chunk)
        if isinstance(value, str):
            value = json.loads(value)
        if not isinstance(value, dict):
            raise ValueError("not an object")
        return value

    candidates = [text.strip()] + [ln.strip() for ln in reversed(text.splitlines()) if ln.strip()[:1] in ('"', "{")]
    for chunk in candidates:
        try:
            return decode(chunk)
        except ValueError:
            continue
    start, end = text.find("{"), text.rfind("}")
    if start >= 0 and end > start:
        try:
            return decode(text[start:end + 1])
        except ValueError:
            pass
    raise ValueError("no result object found in playwright-cli output")


def sorted_violations(violations):
    rank = {name: i for i, name in enumerate(IMPACTS)}
    return sorted(violations, key=lambda v: (rank.get(v.get("impact") or "minor", len(IMPACTS)),
                                             -len(v.get("nodes") or []), v.get("id", "")))


def exit_code(result, fail_on):
    limit = IMPACTS.index(fail_on)
    for v in result.get("violations") or []:
        impact = v.get("impact") or "minor"
        if impact in IMPACTS and IMPACTS.index(impact) <= limit:
            return 1
    return 0


def print_report(result, out_path):
    engine = result.get("testEngine") or {}
    violations = sorted_violations(result.get("violations") or [])
    nodes = sum(len(v.get("nodes") or []) for v in violations)
    print("%s %s · %s" % (engine.get("name", "?"), engine.get("version", "?"), result.get("url", "")))
    for v in violations:
        targets = [" ".join(n.get("target") or []) if isinstance(n.get("target"), list) else str(n.get("target"))
                   for n in v.get("nodes") or []]
        print("[%s] %s: %s (%d node%s)" % (v.get("impact") or "minor", v.get("id"), v.get("help", ""),
                                            len(targets), "" if len(targets) == 1 else "s"))
        for t in targets[:5]:
            print("    %s" % t)
        if len(targets) > 5:
            print("    ... %d more" % (len(targets) - 5))
    print("violations: %d rule(s), %d node(s) · incomplete: %d · saved: %s"
          % (len(violations), nodes, len(result.get("incomplete") or []), out_path))


def save(result, out_path):
    folder = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(folder, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2, ensure_ascii=False)


def resolve_target(target):
    """Return (url, serve_dir, page_path). serve_dir is None for remote URLs."""
    parsed = urllib.parse.urlparse(target)
    if parsed.scheme in ("http", "https"):
        return target, None, None
    if parsed.scheme == "file":
        target = urllib.parse.unquote(parsed.path)
    elif parsed.scheme and len(parsed.scheme) > 1:
        raise UsageError("unsupported target %r: use http(s) URL or a local path" % target)
    path = os.path.abspath(target)
    if os.path.isdir(path):
        return None, path, ""
    if os.path.isfile(path):
        return None, os.path.dirname(path), os.path.basename(path)
    raise UsageError("target not found: %s" % target)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def start_server(directory):
    handler = functools.partial(QuietHandler, directory=directory)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def page_url(port, page):
    return "http://127.0.0.1:%d/%s" % (port, urllib.parse.quote(page))


def browser_commands(cli, session, browser, url, runner_path):
    base = cli + ["-s=%s" % session]
    return [base + ["open", "--browser", browser, url],
            base + ["run-code", "--filename", runner_path, "--raw"],
            base + ["close"]]


def run_cli(argv, timeout, cwd):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    except FileNotFoundError:
        raise RuntimeError("%s not found; install playwright-cli or pass --cli" % argv[0])
    except subprocess.TimeoutExpired:
        raise RuntimeError("%s timed out after %ss" % (" ".join(argv[:3]), timeout))


def clean_stderr(text):
    lines = [ln for ln in text.splitlines() if "failed to copy trust settings" not in ln]
    return "\n".join(lines[-8:])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", nargs="?", help="http(s) URL, local HTML file or folder")
    ap.add_argument("--out", default="axe-results.json", help="result JSON path (default: ./axe-results.json)")
    ap.add_argument("--engine", choices=["axe", "a11y"], default="axe", help="axe (default) or the a11y.js fallback")
    ap.add_argument("--tags", default=",".join(DEFAULT_TAGS), help="axe tags (default: WCAG 2.0-2.2 A and AA)")
    ap.add_argument("--best-practice", action="store_true", help="add axe best-practice rules (heading-order, region)")
    ap.add_argument("--fail-on", choices=IMPACTS, default="minor", help="lowest impact that makes exit code 1")
    ap.add_argument("--browser", default="chrome", help="playwright-cli browser or channel (default: chrome)")
    ap.add_argument("--session", default="axe-%d" % os.getpid(), help="playwright-cli session name")
    ap.add_argument("--cli", default="playwright-cli", help="CLI command (default: playwright-cli)")
    ap.add_argument("--axe", default=AXE_PATH, help="axe.min.js path; must match the pinned SHA-256")
    ap.add_argument("--timeout", type=int, default=120, help="seconds per browser command")
    ap.add_argument("--workdir", help="working folder for playwright-cli and its .playwright-cli/ logs "
                    "(default: a new temporary folder; --emit-only: the --out folder)")
    ap.add_argument("--port", type=int, default=0, help="--emit-only: port for the printed http.server command")
    ap.add_argument("--emit-only", action="store_true", help="write the runner file and print the commands; run nothing")
    ap.add_argument("--from-output", metavar="RAW", help="format a captured run-code output file instead of running")
    ap.add_argument("--json", action="store_true", help="print the result JSON instead of the summary")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 3

    try:
        if args.from_output:
            result = parse_output(read_text(args.from_output))
            return finish(result, args)
        if not args.target:
            raise UsageError("target is required")
        url, serve_dir, page = resolve_target(args.target)
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        if args.best_practice and "best-practice" not in tags:
            tags.append("best-practice")
        if args.engine == "axe":
            digest = sha256_of(args.axe)
            if digest != AXE_SHA256:
                print("error: %s SHA-256 %s does not match the pinned axe-core %s (%s)"
                      % (args.axe, digest, AXE_VERSION, AXE_SHA256), file=sys.stderr)
                return 2
            source = args.axe
        else:
            source = A11Y_PATH
        runner = build_runner(args.engine, tags, source)
        runner_path = os.path.abspath(args.out) + ".runner.js"
        os.makedirs(os.path.dirname(runner_path), exist_ok=True)
        with open(runner_path, "w", encoding="utf-8") as fh:
            fh.write(runner)
        cli = shlex.split(args.cli)
        if args.emit_only:
            return emit(args, cli, url, serve_dir, page, runner_path)
        if args.workdir:
            workdir = os.path.abspath(args.workdir)
            os.makedirs(workdir, exist_ok=True)
        else:
            workdir = tempfile.mkdtemp(prefix="axe-run-")
        server = None
        if serve_dir is not None:
            server = start_server(serve_dir)
            url = page_url(server.server_address[1], page)
        try:
            cmds = browser_commands(cli, args.session, args.browser, url, runner_path)
            opened = run_cli(cmds[0], args.timeout, workdir)
            if opened.returncode != 0:
                print("error: %s\n%s" % (SANDBOX_HINT, clean_stderr(opened.stderr or opened.stdout)), file=sys.stderr)
                return 2
            ran = run_cli(cmds[1], args.timeout, workdir)
            if ran.returncode != 0:
                print("error: run-code failed\n%s" % clean_stderr(ran.stderr or ran.stdout), file=sys.stderr)
                return 2
            result = parse_output(ran.stdout)
        finally:
            try:
                run_cli(browser_commands(cli, args.session, args.browser, url, runner_path)[2], 30, workdir)
            except RuntimeError:
                pass
            note_workdir(workdir, bool(args.workdir))
            if server is not None:
                server.shutdown()
                server.server_close()
            try:
                os.remove(runner_path)
            except OSError:
                pass
        return finish(result, args)
    except UsageError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 3
    except (RuntimeError, ValueError, OSError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


def note_workdir(workdir, given):
    """Remove the folder when playwright-cli left nothing in it; otherwise leave it and say where it is."""
    try:
        if not given and not os.listdir(workdir):
            os.rmdir(workdir)
            return
    except OSError:
        pass
    print("playwright-cli files: %s (left in place; delete when no longer needed)"
          % os.path.join(workdir, ".playwright-cli"), file=sys.stderr)


def finish(result, args):
    save(result, args.out)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print_report(result, args.out)
    return exit_code(result, args.fail_on)


def emit(args, cli, url, serve_dir, page, runner_path):
    raw = os.path.abspath(args.out) + ".raw.txt"
    workdir = os.path.abspath(args.workdir) if args.workdir else os.path.dirname(os.path.abspath(args.out))
    print("# run each line as its own command; keep the server running in the background until close")
    print("# working directory for the playwright-cli lines: %s (playwright-cli writes .playwright-cli/ logs "
          "into its working directory; never run them from a source folder)" % workdir)
    if serve_dir is not None:
        port = args.port or free_port()
        print("python3 -m http.server %d --bind 127.0.0.1 --directory %s" % (port, shlex.quote(serve_dir)))
        url = page_url(port, page)
    else:
        print("# remote target: no local server needed")
    cmds = browser_commands(cli, args.session, args.browser, url, runner_path)
    print(" ".join(shlex.quote(c) for c in cmds[0]))
    print(" ".join(shlex.quote(c) for c in cmds[1]) + " > " + shlex.quote(raw))
    print(" ".join(shlex.quote(c) for c in cmds[2]))
    print("# then: python3 %s --from-output %s --out %s"
          % (shlex.quote(os.path.abspath(__file__)), shlex.quote(raw), shlex.quote(os.path.abspath(args.out))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
