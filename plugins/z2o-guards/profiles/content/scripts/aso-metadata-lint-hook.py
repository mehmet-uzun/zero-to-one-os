#!/usr/bin/env python3
"""aso-metadata-lint-hook: PostToolUse hook (Write|Edit) that validates app store metadata packages.

Target: a file named metadata*.json anywhere below a directory named `aso`, for example
aso/acme/02-metadata/metadata.json. Every other file is ignored without starting the validator.

The rules live in one place, the shared validator of the aso-metadata-pack method (z2o-os):
    python3 aso_tool.py validate --file <file> --format json
This hook only runs it and maps its exit code (0 pass, 1 validation errors, 2 usage error):
    0                     -> exit 0; warnings, if any, go back to Claude as additionalContext
    1                     -> exit 2; the report goes to stderr, Claude sees it and fixes the file
    2                     -> exit 0 with a warning (file is not valid JSON or not a package)
    missing, timeout, unreadable output -> exit 0 with a note to validate by hand
    bad hook input or any internal error -> exit 0, silent (fail-open)

Errors (from aso_tool.py): field limits (Apple title 30, subtitle 30, promotional text 170,
description 4000, What's New 4000, keyword field 100 UTF-8 bytes; Google title 30, short
description 80, full description 4000, What's New 500), spaces, empty terms and repeated words
in the Apple keyword field, a word repeated across Apple title, subtitle and keyword field,
competitor brand names, other platform names in Apple metadata, emoji, ALL CAPS and repeated
special characters in the Google title, performance or price claims and calls to action in the
Google title and short description. Warnings only: singular/plural pairs, unused space,
placeholder text, claim and price terms in Apple fields, HTML in Apple text, keyword density.

Validator lookup, first hit wins:
    <plugin root>/../core/library/aso-mobil/aso-metadata-pack/scripts/aso_tool.py   (repository checkout)
    <plugin root>/../../z2o-os/<version>/library/aso-mobil/...                      (plugin cache, newest first)

Usage
    (no arguments)  hook mode: reads the hook JSON on stdin
    --where         print the validator path that hook mode would use (exit 1 if none)
    --self-test     run the hook end to end on temporary packages; exit 0 when every case passes

Stdlib only. No network. Hook mode writes nothing; the self-test writes only to a temporary
directory that it deletes.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TOOL_REL = Path("library/aso-mobil/aso-metadata-pack/scripts/aso_tool.py")
TOOL_TIMEOUT_S = 3.5  # hook timeout is 5 s
MAX_FILE_BYTES = 1_000_000
MAX_REPORT_CHARS = 4000


def is_target(file_path):
    """True for metadata*.json below a directory named aso (any depth, any case, / or \\)."""
    parts = [p for p in str(file_path).replace("\\", "/").split("/") if p]
    if len(parts) < 2:
        return False
    name = parts[-1].lower()
    if not (name.startswith("metadata") and name.endswith(".json")):
        return False
    return any(p.lower() == "aso" for p in parts[:-1])


def find_tool():
    root = Path(os.environ.get("CLAUDE_PLUGIN_ROOT") or Path(__file__).resolve().parent.parent)
    candidates = [root.parent / "core" / TOOL_REL]
    cached = [p for p in (root.parent.parent / "z2o-os").glob("*") if (p / TOOL_REL).is_file()]
    cached.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    candidates += [p / TOOL_REL for p in cached]
    return next((c for c in candidates if c.is_file()), None)


def format_report(path, tool, findings):
    errors = [f for f in findings if f.get("severity") == "error"]
    warnings = [f for f in findings if f.get("severity") != "error"]
    lines = [f"ASO metadata lint: {path}"]
    for label, group in (("ERROR", errors), ("WARN ", warnings)):
        lines += [f"{label} {f.get('where', '?')}: {f.get('message', '')} [{f.get('code', '')}]" for f in group]
    if errors:
        lines.append(f"{len(errors)} error(s), {len(warnings)} warning(s). Fix every ERROR in the file and save it "
                     f"again; WARN lines are advisory. Recheck by hand: python3 \"{tool}\" validate --file \"{path}\" --format text")
    else:
        lines.append(f"0 errors, {len(warnings)} warning(s). Fix the warnings or list them as open items with a reason.")
    text = "\n".join(lines)
    return text if len(text) <= MAX_REPORT_CHARS else text[:MAX_REPORT_CHARS - 40] + "\n... (truncated, run the recheck command)"


def lint(path):
    """Return (hook_exit_code, text). Exit 2 means blocking feedback on stderr."""
    if Path(path).stat().st_size > MAX_FILE_BYTES:
        return 0, f"ASO metadata lint skipped {path}: larger than {MAX_FILE_BYTES} bytes."
    tool = find_tool()
    if tool is None:
        return 0, (f"ASO metadata lint did not run on {path}: aso_tool.py of the aso-metadata-pack method "
                   "(z2o-os) was not found. Validate the file with that tool before using it.")
    by_hand = f"python3 \"{tool}\" validate --file \"{path}\" --format text"
    try:
        proc = subprocess.run([sys.executable, str(tool), "validate", "--file", str(path), "--format", "json"],
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=TOOL_TIMEOUT_S)
    except (OSError, subprocess.SubprocessError):
        return 0, f"ASO metadata lint did not finish on {path} (validator failed to start or timed out). Run: {by_hand}"
    if proc.returncode == 2:
        reason = (proc.stderr.strip().splitlines() or ["usage error"])[-1]
        return 0, (f"ASO metadata lint could not read {path} as a metadata package: {reason}. Fix the JSON or the "
                   "package shape (aso-metadata-pack references/package-template.md) and save again.")
    try:
        findings = json.loads(proc.stdout)["findings"]
    except (ValueError, KeyError, TypeError):
        findings = None
    if proc.returncode not in (0, 1) or not isinstance(findings, list):
        return 0, f"ASO metadata lint returned unreadable output on {path}. Run: {by_hand}"
    if proc.returncode == 1 or any(f.get("severity") == "error" for f in findings):
        return 2, format_report(path, tool, findings)
    if findings:
        return 0, format_report(path, tool, findings)
    return 0, ""


def hook_mode():
    try:
        event = json.load(sys.stdin)
        if event.get("tool_name") not in ("Write", "Edit"):
            return 0
        path = (event.get("tool_input") or {}).get("file_path") or ""
        if not is_target(path) or not os.path.isfile(path):
            return 0
        code, text = lint(path)
    except Exception:
        return 0
    if code == 2:
        print(text, file=sys.stderr)
        return 2
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}))
    return 0


# ---------------------------------------------------------------------------------------------- self-test

def _run_hook(payload):
    started = time.monotonic()
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    proc = subprocess.run([sys.executable, str(Path(__file__).resolve())], input=raw,
                          capture_output=True, text=True, timeout=10)
    return proc.returncode, proc.stdout, proc.stderr, (time.monotonic() - started) * 1000


def self_test():
    tool = find_tool()
    print(f"validator: {tool or 'NOT FOUND'}")
    ok_apple = {"title": "Acme: To-Do List & Planner", "subtitle": "Task Manager & Daily Reminders",
                "keywords": "todo,checklist,organizer,schedule,deadline,goal,habit,widget,sync,team,calendar,routine,agenda",
                "promotional_text": "New this month: recurring tasks and a home screen widget.",
                "description": "Acme keeps every task and reminder in one place."}
    ok_google = {"title": "Acme: To-Do List & Planner",
                 "short_description": "Task manager with reminders, shared lists and a weekly planner for busy people",
                 "full_description": "Acme is a to-do list and task manager that keeps every task in one place."}
    pkg = lambda apple=None, google=None, loc="en-US": {"app": "Acme", "locales": {loc: {
        **({"apple": apple} if apple else {}), **({"google": google} if google else {})}}}
    # (name, file content or None for no file, tool name, relative path, exit, expected text, where)
    cases = [
        ("valid package passes", pkg(ok_apple, ok_google), "Write", "aso/acme/02-metadata/metadata.json", 0, "", "stderr-empty"),
        ("apple title over 30 blocks", pkg({**ok_apple, "title": "Acme: To-Do List & Planner Pro X"}), "Edit",
         "aso/acme/02-metadata/metadata.json", 2, "limit_exceeded", "stderr"),
        ("keyword field over 100 bytes blocks", pkg({"title": "Acme", "keywords": "日記,手帳,予定,習慣,目標,記録,計画,管理,時間,集中,毎日,仕事,勉強,健康,睡眠"}, loc="ja-JP"),
         "Write", "aso/acme/02-metadata/metadata-ja.json", 2, "byte_limit_exceeded", "stderr"),
        ("space after comma blocks", pkg({**ok_apple, "keywords": "checklist, organizer"}), "Write",
         "aso/acme/02-metadata/metadata.json", 2, "keywords_space_after_comma", "stderr"),
        ("cross-field repeat blocks", pkg({**ok_apple, "keywords": "planner,checklist"}), "Write",
         "aso/acme/02-metadata/metadata.json", 2, "cross_field_repeat", "stderr"),
        ("google title policy blocks", pkg(google={**ok_google, "title": "BEST NOTES \U0001F525 DOWNLOAD NOW"}), "Write",
         "aso/acme/metadata.json", 2, "emoji_in_title|all_caps_title|performance_claim|call_to_action", "stderr"),
        ("singular/plural only warns", pkg({**ok_apple, "keywords": ok_apple["keywords"] + ",goals"}), "Write",
         "aso/acme/02-metadata/metadata.json", 0, "plural_repeat", "stdout"),
        ("invalid JSON warns, does not block", "{\"locales\": ", "Write", "aso/acme/02-metadata/metadata.json", 0,
         "could not read", "stdout"),
        ("file outside aso/ is ignored", pkg({**ok_apple, "title": "x" * 40}), "Write", "src/metadata.json", 0, "", "silent"),
        ("other file name is ignored", pkg({**ok_apple, "title": "x" * 40}), "Write", "aso/acme/keywords.json", 0, "", "silent"),
        ("non-edit tool is ignored", pkg({**ok_apple, "title": "x" * 40}), "Read", "aso/acme/02-metadata/metadata.json", 0, "", "silent"),
        ("bad hook input fails open", None, "Write", "", 0, "", "silent"),
    ]
    failed, slowest = 0, 0.0
    with tempfile.TemporaryDirectory() as tmp:
        for name, content, tool_name, rel, want_exit, want, where in cases:
            if content is None:
                code, out, err, ms = _run_hook("not json")
            else:
                target = Path(tmp) / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content if isinstance(content, str) else json.dumps(content, ensure_ascii=False),
                                  encoding="utf-8")
                code, out, err, ms = _run_hook({"hook_event_name": "PostToolUse", "tool_name": tool_name,
                                                "tool_input": {"file_path": str(target)}, "tool_response": {}})
            slowest = max(slowest, ms)
            good = code == want_exit
            if where == "stderr":
                good = good and all(w in err for w in want.split("|"))
            elif where == "stdout":
                good = good and want in out and not err.strip()
            elif where == "stderr-empty":
                good = good and not err.strip() and "ERROR" not in out
            elif where == "silent":
                good = good and not out.strip() and not err.strip()
            failed += 0 if good else 1
            print(f"{'PASS' if good else 'FAIL'} {name} (exit {code}, {ms:.0f} ms)"
                  + ("" if good else f"\n  stdout: {out.strip()[:400]}\n  stderr: {err.strip()[:400]}"))
    paths = [("/p/aso/acme/02-metadata/metadata.json", True), ("/p/ASO/metadata-de-DE.json", True),
             ("C:\\p\\aso\\x\\metadata.json", True), ("/p/aso/acme/keywords.json", False),
             ("/p/src/metadata.json", False), ("/p/aso-notes/metadata.json", False), ("metadata.json", False)]
    for path, expect in paths:
        good = is_target(path) == expect
        failed += 0 if good else 1
        print(f"{'PASS' if good else 'FAIL'} is_target {path} -> {expect}")
    total = len(cases) + len(paths)
    print(f"self-test: {total - failed}/{total} passed; slowest hook run {slowest:.0f} ms (budget 500 ms)")
    return 1 if failed or tool is None else 0


def main(argv):
    if not argv:
        return hook_mode()
    if argv == ["--self-test"]:
        return self_test()
    if argv == ["--where"]:
        tool = find_tool()
        print(tool or "aso_tool.py not found")
        return 0 if tool else 1
    print("usage: aso-metadata-lint-hook.py [--self-test | --where]  (no arguments: hook mode, JSON on stdin)",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
