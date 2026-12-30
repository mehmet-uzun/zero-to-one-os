#!/usr/bin/env python3
"""Merge a settings profile into a Claude Code settings file without loosening it.

Dry run by default: prints every change, the scope warnings and a unified diff,
and writes nothing. --out FILE writes the merged JSON to FILE. --apply rewrites
the target in place after a timestamped backup and prints the rollback command.

Merge rules (same idea as Claude Code's own scope merge):
  objects are merged key by key, arrays get the profile's missing entries
  appended in order, scalars take the profile's value.

Safety rules:
  * a scalar that moves away from its strict value (for example
    sandbox.allowUnsandboxedCommands false -> true) is refused unless
    --allow-loosen is given;
  * keys the chosen scope cannot set are reported as IGNORED, so nobody
    believes a project file pinned something it cannot pin;
  * an invalid target file is never overwritten.

Exit codes: 0 done or nothing to change, 1 refused (loosening or invalid JSON),
2 usage or file error.

Example:
  python3 merge_settings.py --profile ../profiles/user-baseline.json \
      --target ~/.claude/settings.json --scope user
"""
import argparse
import copy
import datetime
import difflib
import json
import os
import sys
import tempfile

SCOPES = ("user", "project", "local", "managed")

# Honored only from user settings, managed settings or the --settings flag.
NOT_FROM_REPOSITORY = {
    "sandbox.filesystem.disabled",
    "sandbox.network.strictAllowlist",
    "sandbox.network.tlsTerminate",
    "sandbox.allowAppleEvents",
    "sandbox.credentials.allowPlaintextInject",
    "sandbox.credentials.awsPairs",
    "sandbox.credentials.sigv4",
}

# Honored only from managed settings.
MANAGED_ONLY = {
    "sandbox.filesystem.allowManagedReadPathsOnly",
    "sandbox.network.allowManagedDomainsOnly",
    "allowManagedPermissionRulesOnly",
    "allowManagedHooksOnly",
    "allowManagedMcpServersOnly",
}

# The strict value of each security scalar. Moving away from it loosens.
STRICT = {
    "sandbox.enabled": True,
    "sandbox.failIfUnavailable": True,
    "sandbox.allowUnsandboxedCommands": False,
    "sandbox.autoAllowBashIfSandboxed": False,
    "sandbox.filesystem.disabled": False,
    "sandbox.network.strictAllowlist": True,
    "sandbox.network.allowAllUnixSockets": False,
    "sandbox.network.allowLocalBinding": False,
    "sandbox.allowAppleEvents": False,
    "sandbox.enableWeakerNestedSandbox": False,
    "sandbox.enableWeakerNetworkIsolation": False,
    "permissions.disableBypassPermissionsMode": "disable",
    "permissions.disableAutoMode": "disable",
    "permissions.blockReadsOutsideWorkingDirectories": True,
    "disableAllHooks": False,
    "skipDangerousModePermissionPrompt": False,
    "enableAllProjectMcpServers": False,
}

# Arrays where a new entry widens access: reported for review, not refused.
WIDENING_ARRAYS = {
    "sandbox.excludedCommands",
    "sandbox.filesystem.allowWrite",
    "sandbox.filesystem.allowRead",
    "sandbox.network.allowedDomains",
    "sandbox.network.allowUnixSockets",
    "sandbox.network.allowMachLookup",
    "permissions.allow",
    "permissions.additionalDirectories",
}

FILESYSTEM_LISTS = {
    "sandbox.filesystem.allowWrite",
    "sandbox.filesystem.denyWrite",
    "sandbox.filesystem.denyRead",
    "sandbox.filesystem.allowRead",
}


def load_json(path, label, missing_ok=False):
    if not os.path.exists(path):
        if missing_ok:
            return None, ""
        raise SystemExit(_fail(2, "%s not found: %s" % (label, path)))
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if not text.strip():
        return {}, text
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SystemExit(_fail(1, "%s is not valid JSON (%s, line %d column %d); nothing written"
                               % (label, exc.msg, exc.lineno, exc.colno)))
    if not isinstance(data, dict):
        raise SystemExit(_fail(1, "%s must be a JSON object; nothing written" % label))
    return data, text


def _fail(code, message):
    print("ERROR: " + message, file=sys.stderr)
    return code


def merge(base, profile, prefix, changes):
    """Merge profile into base in place and record (kind, key, old, new)."""
    for key, value in profile.items():
        dotted = prefix + "." + key if prefix else key
        if key not in base and isinstance(value, dict):
            base[key] = {}
            merge(base[key], value, dotted, changes)
        elif key not in base:
            base[key] = copy.deepcopy(value)
            changes.append(("add", dotted, None, value))
        elif isinstance(base[key], dict) and isinstance(value, dict):
            merge(base[key], value, dotted, changes)
        elif isinstance(base[key], list) and isinstance(value, list):
            added = [item for item in value if item not in base[key]]
            if added:
                base[key].extend(copy.deepcopy(added))
                changes.append(("extend", dotted, None, added))
        elif base[key] != value:
            changes.append(("set", dotted, base[key], value))
            base[key] = copy.deepcopy(value)


def flatten_keys(data, prefix=""):
    for key, value in data.items():
        dotted = prefix + "." + key if prefix else key
        yield dotted, value
        if isinstance(value, dict):
            for item in flatten_keys(value, dotted):
                yield item


def loosening(changes):
    found = []
    for kind, key, old, new in changes:
        if kind not in ("add", "set"):
            continue
        if key in STRICT and old == STRICT[key] and new != STRICT[key]:
            found.append("%s: %s -> %s" % (key, json.dumps(old), json.dumps(new)))
        if key == "permissions.defaultMode" and new == "bypassPermissions":
            found.append("%s -> %s" % (key, new))
    return found


def scope_warnings(profile, scope):
    warnings = []
    keys = dict(flatten_keys(profile))
    for key in keys:
        if key in MANAGED_ONLY and scope != "managed":
            warnings.append("IGNORED %s: honored only from managed settings" % key)
        if key in NOT_FROM_REPOSITORY and scope in ("project", "local"):
            warnings.append("IGNORED %s: a repository's project or local settings cannot set it" % key)
    if scope in ("project", "local"):
        credentials = profile.get("sandbox", {}).get("credentials", {})
        for group in ("files", "envVars"):
            for entry in credentials.get(group, []) or []:
                if isinstance(entry, dict) and entry.get("mode") == "mask":
                    warnings.append("IGNORED sandbox.credentials.%s mask entry %s: mask is honored only from user, "
                                    "managed or --settings" % (group, entry.get("path") or entry.get("name")))
    if scope == "user":
        for key in FILESYSTEM_LISTS:
            for path in keys.get(key, []) or []:
                if isinstance(path, str) and (path == "." or path.startswith("./")
                                              or not path.startswith(("/", "~"))):
                    warnings.append("CHECK %s entry %r: in user settings a relative path resolves under ~/.claude, "
                                    "not the project" % (key, path))
    return warnings


def review_notes(changes):
    notes = []
    for kind, key, _old, new in changes:
        if kind in ("add", "extend") and key in WIDENING_ARRAYS:
            notes.append("WIDENS %s: %s" % (key, json.dumps(new, ensure_ascii=False)))
        if key == "sandbox.excludedCommands" and isinstance(new, list):
            for entry in new:
                if entry.strip() in ("*", "bash *", "sh *", "zsh *", "python *", "python3 *", "node *", "env *"):
                    notes.append("RISK excludedCommands %r runs arbitrary code outside the sandbox" % entry)
        if key == "sandbox.network.allowUnixSockets" and isinstance(new, list):
            for entry in new:
                if "docker.sock" in str(entry):
                    notes.append("RISK allowUnixSockets %r gives control of the Docker daemon (host access)" % entry)
    return notes


def render(data):
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def write_atomic(path, text):
    directory = os.path.dirname(os.path.abspath(path)) or "."
    handle, temp = tempfile.mkstemp(prefix=".settings-merge-", dir=directory)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(text)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description="Merge a settings profile into a Claude Code settings file.")
    parser.add_argument("--profile", required=True, help="profile JSON to merge in")
    parser.add_argument("--target", required=True, help="settings file to merge into (may not exist yet)")
    parser.add_argument("--scope", required=True, choices=SCOPES, help="which settings scope the target is")
    parser.add_argument("--out", help="write the merged JSON here instead of the target")
    parser.add_argument("--apply", action="store_true", help="rewrite the target in place after a backup")
    parser.add_argument("--allow-loosen", action="store_true", help="accept changes that loosen a security key")
    parser.add_argument("--quiet", action="store_true", help="do not print the diff")
    args = parser.parse_args(argv)

    target = os.path.expanduser(args.target)
    profile, _ = load_json(os.path.expanduser(args.profile), "profile")
    current, _ = load_json(target, "target", missing_ok=True)
    existed = current is not None
    current = current or {}

    merged = copy.deepcopy(current)
    changes = []
    merge(merged, profile, "", changes)

    for warning in scope_warnings(profile, args.scope):
        print(warning)
    for note in review_notes(changes):
        print(note)
    loose = loosening(changes)
    for item in loose:
        print("LOOSENS " + item)

    if not changes:
        print("No change: the target already contains the profile.")
        return 0
    for kind, key, old, new in changes:
        if kind == "set":
            print("CHANGE %s %s -> %s" % (key, json.dumps(old, ensure_ascii=False), json.dumps(new, ensure_ascii=False)))
        else:
            print("%s %s %s" % (kind.upper(), key, json.dumps(new, ensure_ascii=False)))

    if loose and not args.allow_loosen:
        print("REFUSED: the profile loosens a security key. Re-run with --allow-loosen only if the user asked for it.",
              file=sys.stderr)
        return 1

    before, after = render(current) if existed else "", render(merged)
    if not args.quiet:
        sys.stdout.writelines(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                                   fromfile=target + " (normalized)", tofile=target + " (merged)"))

    if args.out:
        write_atomic(os.path.expanduser(args.out), after)
        print("Wrote merged settings to %s" % args.out)
    if args.apply:
        backup = None
        try:
            if existed:
                backup = "%s.bak-%s" % (target, datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
                with open(target, "rb") as src, open(backup, "wb") as dst:
                    dst.write(src.read())
            write_atomic(target, after)
        except PermissionError as exc:
            print("ERROR: cannot write %s (%s). Settings files are protected paths: a sandboxed command cannot change "
                  "them. Run this command yourself in a terminal, or apply the --out file with the editor tool after "
                  "the user approves." % (target, exc.strerror), file=sys.stderr)
            return 2
        print("Applied to %s" % target)
        if backup:
            print("Rollback: cp '%s' '%s'" % (backup, target))
        else:
            print("Rollback: remove %s (it did not exist before)" % target)
    if not args.out and not args.apply:
        print("Dry run: nothing written. Use --out FILE or --apply.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
