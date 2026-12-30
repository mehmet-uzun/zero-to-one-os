#!/usr/bin/env python3
"""Merge a hooks/permissions fragment into a settings file without clobbering it.

    merge_settings.py --settings .claude/settings.json --fragment frag.json [--diff]
                      [--remove] [--prefer fragment|existing] [--out PROPOSED.json]
                      [--expect-fingerprint HEX]
    merge_settings.py --settings .claude/settings.json --fingerprint-only

Prints the merged settings JSON to stdout (or writes it to --out) and a summary
to stderr. It never writes the settings file itself: apply the result with the
editor tools (or let the user copy it) so that permission prompts and guard
hooks see the change. --out may not point at the settings file.

Fragment keys:
    hooks         {"Event": [{"matcher": "...", "hooks": [handler, ...]}]}
                  Handlers are appended to the group with the same matcher (and
                  created if missing); identical handlers are not duplicated.
    permissions   {"allow"|"ask"|"deny": [...], "additionalDirectories": [...],
                   "defaultMode": "..."}  Lists are unioned in order.
    env           {"NAME": "value"}
    anything else top-level keys, added when absent.
Conflicting scalar values keep the existing value unless --prefer fragment.

Safe-write support (the helper still never writes the settings file):
    * An unreadable file, invalid JSON or a non-object is an error, never "empty": the
      only input that starts from nothing is a missing, empty or whitespace-only file.
      A UTF-8 byte order mark (PowerShell writes one) is stripped before parsing.
    * The summary prints the base fingerprint (SHA-256 prefix of the settings bytes you
      were shown), the proposed fingerprint (hash of the exact bytes to write) and a
      suggested dated backup path that does not exist yet.
    * --expect-fingerprint HEX refuses (exit 1, nothing proposed) when the settings file
      changed since the diff was shown. After writing, --fingerprint-only on the settings
      file must print the proposed fingerprint: the written bytes are the approved bytes.

--remove deletes what the fragment lists instead: matching handlers (and
emptied groups/events), permission rules, env keys and other keys, each only when
its current value is exactly what the fragment lists. An entry the user changed
since is left alone and reported as kept, so removal never touches what is not ours.
Use it to unfreeze a path or retire a custom hook.

Exit codes: 0 merged, 1 conflicts kept (see summary) or invalid input,
2 usage error. Python 3.8+ standard library only; no network.
"""

from __future__ import annotations

import argparse
import copy
import difflib
import hashlib
import json
import os
import sys
import time


def parse_text(text, label):
    """Settings text to an object. Only empty or whitespace-only text starts from nothing."""
    if text.startswith("\ufeff"):
        text = text[1:]
    if not text.strip():
        return {}
    try:
        value = json.loads(text)
    except ValueError as err:
        raise ValueError("%s is not valid JSON (%s); fix or move it, nothing was proposed" % (label, err))
    if not isinstance(value, dict):
        raise ValueError("%s is not a JSON object; nothing was proposed" % label)
    return value


def read_bytes(path, missing_ok=False):
    if path == "-":
        return sys.stdin.buffer.read()
    if missing_ok and not os.path.exists(path):
        return b""
    with open(path, "rb") as handle:
        return handle.read()


def load(path, missing_ok=False):
    return parse_text(read_bytes(path, missing_ok).decode("utf-8", "strict"), path)


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()[:16]


def backup_path(settings):
    stamp = time.strftime("%Y%m%d-%H%M")
    base = "%s.bak-%s" % (settings, stamp)
    candidate, n = base, 2
    while os.path.exists(candidate):
        candidate = "%s-%d" % (base, n)
        n += 1
    return candidate


def canon(value):
    return json.dumps(value, sort_keys=True)


def merge_hooks(base, frag, log, remove):
    hooks = base.setdefault("hooks", {})
    for event, groups in frag.items():
        target = hooks.setdefault(event, [])
        for group in groups:
            matcher = group.get("matcher", "")
            existing = next((g for g in target if g.get("matcher", "") == matcher), None)
            if remove:
                if existing is None:
                    log.append("absent: %s matcher %r" % (event, matcher))
                    continue
                for handler in group.get("hooks", []):
                    before = len(existing.get("hooks", []))
                    existing["hooks"] = [h for h in existing.get("hooks", []) if canon(h) != canon(handler)]
                    if len(existing["hooks"]) < before:
                        log.append("removed handler: %s %r" % (event, matcher))
                    else:
                        log.append("absent handler: %s %r" % (event, matcher))
                if not existing.get("hooks"):
                    target.remove(existing)
                continue
            if existing is None:
                target.append(copy.deepcopy(group))
                log.append("added group: %s matcher %r (%d handler(s))" % (event, matcher, len(group.get("hooks", []))))
                continue
            present = {canon(h) for h in existing.setdefault("hooks", [])}
            for handler in group.get("hooks", []):
                if canon(handler) in present:
                    log.append("already present: %s %r" % (event, matcher))
                else:
                    existing["hooks"].append(copy.deepcopy(handler))
                    present.add(canon(handler))
                    log.append("added handler: %s %r" % (event, matcher))
        if not target:
            del hooks[event]
    if not hooks:
        del base["hooks"]


def merge_permissions(base, frag, log, conflicts, remove, prefer):
    perms = base.setdefault("permissions", {})
    for key, value in frag.items():
        if isinstance(value, list):
            current = perms.setdefault(key, [])
            for item in value:
                if remove:
                    if item in current:
                        current.remove(item)
                        log.append("removed %s rule: %s" % (key, item))
                    else:
                        log.append("absent %s rule: %s" % (key, item))
                elif item not in current:
                    current.append(item)
                    log.append("added %s rule: %s" % (key, item))
                    if key == "allow":
                        log.append("NOTE allow widens access without a prompt: confirm %r with the user" % item)
            if not current:
                del perms[key]
        else:
            if remove:
                if perms.get(key) == value:
                    del perms[key]
                    log.append("removed permissions.%s" % key)
                continue
            if key in perms and perms[key] != value:
                if prefer == "fragment":
                    log.append("replaced permissions.%s: %r -> %r" % (key, perms[key], value))
                    perms[key] = value
                else:
                    conflicts.append("permissions.%s: keeping %r, fragment wants %r" % (key, perms[key], value))
            elif key not in perms:
                perms[key] = value
                log.append("set permissions.%s = %r" % (key, value))
    if not perms:
        del base["permissions"]


def merge_scalars(base, frag, prefix, log, conflicts, remove, prefer):
    for key, value in frag.items():
        name = "%s%s" % (prefix, key)
        if remove:
            if key in base and base[key] == value:
                del base[key]
                log.append("removed %s" % name)
            elif key in base:
                log.append("kept %s: current value differs from the fragment, not ours to remove" % name)
            continue
        if key not in base:
            base[key] = copy.deepcopy(value)
            log.append("set %s" % name)
        elif base[key] != value:
            if prefer == "fragment":
                log.append("replaced %s" % name)
                base[key] = copy.deepcopy(value)
            elif key == "statusLine":
                conflicts.append("statusLine: keeping the existing one; chain it instead of replacing it "
                                 "(references/settings-install-safety.md)")
            else:
                conflicts.append("%s: keeping existing value, fragment differs" % name)


def merge(settings, fragment, remove=False, prefer="existing"):
    result = copy.deepcopy(settings)
    log, conflicts = [], []
    for key, value in fragment.items():
        if key == "hooks":
            if not isinstance(value, dict):
                raise ValueError("fragment 'hooks' must be an object keyed by event")
            merge_hooks(result, value, log, remove)
        elif key == "permissions":
            if not isinstance(value, dict):
                raise ValueError("fragment 'permissions' must be an object")
            merge_permissions(result, value, log, conflicts, remove, prefer)
        elif key == "env":
            env = result.setdefault("env", {})
            merge_scalars(env, value, "env.", log, conflicts, remove, prefer)
            if not env:
                del result["env"]
        else:
            merge_scalars(result, {key: value}, "", log, conflicts, remove, prefer)
    return result, log, conflicts


def selftest():
    base = {"model": "x", "permissions": {"deny": ["Read(./.env)"]},
            "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "a"}]}]}}
    frag = {"permissions": {"deny": ["Read(./.env)", "Edit(/legacy/**)"], "allow": ["Bash(npm test)"]},
            "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "a"},
                                                                   {"type": "command", "command": "b"}]}],
                      "Stop": [{"hooks": [{"type": "command", "command": "c"}]}]},
            "env": {"GUARD_PROFILE": "strict"}, "model": "y"}
    merged, log, conflicts = merge(base, frag)
    checks = [
        ("existing keys kept", merged["model"] == "x" and merged["permissions"]["deny"][0] == "Read(./.env)"),
        ("rules unioned without duplicates", merged["permissions"]["deny"] == ["Read(./.env)", "Edit(/legacy/**)"]),
        ("handler appended once", [h["command"] for h in merged["hooks"]["PreToolUse"][0]["hooks"]] == ["a", "b"]),
        ("new event added", "Stop" in merged["hooks"]),
        ("conflict reported", any("model" in c for c in conflicts)),
        ("input not mutated", base["permissions"]["deny"] == ["Read(./.env)"]),
    ]
    again, _, _ = merge(merged, frag)
    checks.append(("idempotent", canon(again) == canon(merged)))
    removed, _, _ = merge(merged, {"permissions": {"deny": ["Edit(/legacy/**)"]},
                                   "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "c"}]}]}}, remove=True)
    checks.append(("remove drops rule and empty event", "Stop" not in removed["hooks"] and removed["permissions"]["deny"] == ["Read(./.env)"]))
    checks.append(("byte order mark stripped", parse_text("\ufeff{\"a\": 1}", "t") == {"a": 1}))
    checks.append(("empty and blank text start empty", parse_text("", "t") == {} and parse_text(" \n", "t") == {}))
    for label, bad in (("invalid JSON refused", "{oops"), ("non-object refused", "[1]")):
        try:
            parse_text(bad, "t")
            refused = False
        except ValueError:
            refused = True
        checks.append((label, refused))
    mine = {"env": {"GUARD_PROFILE": "strict"}, "statusLine": {"type": "command", "command": "ours"}}
    changed = {"env": {"GUARD_PROFILE": "minimal"}, "statusLine": {"type": "command", "command": "theirs"}}
    kept, klog, _ = merge(changed, mine, remove=True)
    checks.append(("remove leaves entries the user changed", kept == changed and any("kept" in l for l in klog)))
    gone, _, _ = merge(mine, mine, remove=True)
    checks.append(("remove drops entries that still match", gone == {}))
    _, _, sconf = merge({"statusLine": {"type": "command", "command": "theirs"}}, {"statusLine": {"type": "command", "command": "ours"}})
    checks.append(("statusLine conflict says chain, not replace", any("chain" in c for c in sconf)))
    checks.append(("fingerprint is stable and byte exact", fingerprint(b"{}") == fingerprint(b"{}") != fingerprint(b"{ }")))
    checks.append(("backup path is dated", ".bak-" in backup_path("settings.json")))
    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print("  %-44s %s" % (name, "ok" if ok else "FAIL"))
    print("selftest %s" % ("FAILED: " + ", ".join(failed) if failed else "passed"))
    return 1 if failed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Merge a fragment into settings JSON without clobbering it.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("--settings", help="existing settings file (may not exist yet)")
    parser.add_argument("--fragment", help="fragment JSON file, or - for stdin")
    parser.add_argument("--remove", action="store_true", help="remove what the fragment lists")
    parser.add_argument("--prefer", choices=["existing", "fragment"], default="existing")
    parser.add_argument("--diff", action="store_true", help="print a unified diff to stderr")
    parser.add_argument("--out", help="write the proposed result here instead of stdout")
    parser.add_argument("--expect-fingerprint", help="refuse when the settings bytes changed since this fingerprint")
    parser.add_argument("--fingerprint-only", action="store_true", help="print the fingerprint of --settings and exit")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        return selftest()
    if args.fingerprint_only:
        if not args.settings:
            parser.error("--settings is required")
        try:
            sys.stdout.write(fingerprint(read_bytes(args.settings, missing_ok=True)) + "\n")
        except OSError as err:
            sys.stderr.write("error: %s\n" % err)
            return 1
        return 0
    if not args.settings or not args.fragment:
        parser.error("--settings and --fragment are required")
    if args.out and os.path.exists(args.settings) and os.path.exists(args.out) and os.path.samefile(args.out, args.settings):
        sys.stderr.write("refusing to write the settings file directly; write it with the editor tools so the change is visible\n")
        return 2
    if args.out and os.path.abspath(args.out) == os.path.abspath(args.settings):
        sys.stderr.write("refusing to write the settings file directly; write it with the editor tools so the change is visible\n")
        return 2
    try:
        raw = read_bytes(args.settings, missing_ok=True)
        base_fp = fingerprint(raw)
        if args.expect_fingerprint and args.expect_fingerprint != base_fp:
            sys.stderr.write("error: %s changed since the diff was shown (fingerprint %s, expected %s); "
                             "nothing proposed, review a fresh diff\n" % (args.settings, base_fp, args.expect_fingerprint))
            return 1
        settings = parse_text(raw.decode("utf-8", "strict"), args.settings)
        fragment = load(args.fragment)
        merged, log, conflicts = merge(settings, fragment, args.remove, args.prefer)
    except (OSError, ValueError) as err:
        sys.stderr.write("error: %s\n" % err)
        return 1

    text = json.dumps(merged, indent=2, ensure_ascii=False) + "\n"
    json.loads(text)  # the result must round-trip
    sys.stderr.write("  base fingerprint %s (%s)\n" % (base_fp, "file absent or empty" if not raw.strip() else "settings bytes shown"))
    sys.stderr.write("  proposed fingerprint %s (the exact bytes to write; check with --fingerprint-only afterwards)\n"
                     % fingerprint(text.encode("utf-8")))
    sys.stderr.write("  suggested backup %s (copy the current file there before writing, never over an existing backup)\n"
                     % backup_path(args.settings))
    for line in log:
        sys.stderr.write("  %s\n" % line)
    for line in conflicts:
        sys.stderr.write("  CONFLICT %s\n" % line)
    if args.diff:
        before = json.dumps(settings, indent=2, ensure_ascii=False) + "\n" if settings else ""
        sys.stderr.writelines(difflib.unified_diff(before.splitlines(True), text.splitlines(True),
                                                   fromfile=args.settings, tofile=args.settings + " (proposed)"))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text)
        sys.stderr.write("proposed settings written to %s\n" % args.out)
    else:
        sys.stdout.write(text)
    return 1 if conflicts else 0


if __name__ == "__main__":
    sys.exit(main())
