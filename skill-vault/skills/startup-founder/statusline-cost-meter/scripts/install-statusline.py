#!/usr/bin/env python3
"""Install or remove the statusline-cost-meter status line in a Claude Code settings file.

Plugins cannot set `statusLine` (only `agent` and `subagentStatusLine` take effect in
plugin settings), so the key has to live in a user or project settings file. This
helper copies the meter to a stable folder and merges one key into the settings
JSON, keeping every other key, with a timestamped backup.

Always run with --dry-run first, show the plan to the user, and run for real only
after an explicit yes.

Usage:
  install-statusline.py [--settings PATH] [--dest DIR] [--refresh SECONDS]
                        [--dry-run] [--force] [--uninstall] [-- METER_ARGS...]

  --settings PATH   settings file to edit (default: ~/.claude/settings.json)
  --dest DIR        where the meter script is copied (default: ~/.claude/statusline)
  --refresh N       add refreshInterval N seconds (re-render while idle; minimum 1)
  --dry-run         print the plan, write nothing
  --force           replace an existing, different statusLine
  --uninstall       remove a statusLine that runs statusline-cost-meter
  -- METER_ARGS     extra meter options, e.g. -- --bridge --cap 100

Exit codes: 0 done or planned, 2 usage or unreadable settings, 3 existing statusLine kept.
"""
import json
import os
import shlex
import shutil
import sys
import time

METER = "statusline-cost-meter.py"


def fail(msg, code=2):
    sys.stderr.write(msg + "\n")
    sys.exit(code)


def parse(argv):
    o = {"settings": "~/.claude/settings.json", "dest": "~/.claude/statusline", "refresh": None,
         "dry-run": False, "force": False, "uninstall": False, "meter_args": []}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--":
            o["meter_args"] = argv[i + 1:]
            break
        if a in ("--dry-run", "--force", "--uninstall"):
            o[a[2:]] = True
        elif a in ("--settings", "--dest", "--refresh"):
            if i + 1 >= len(argv):
                fail("%s needs a value" % a)
            o[a[2:]] = argv[i + 1]
            i += 1
        elif a in ("-h", "--help"):
            print(__doc__)
            sys.exit(0)
        else:
            fail("unknown argument: %s (see --help)" % a)
        i += 1
    if o["refresh"] is not None:
        try:
            o["refresh"] = int(o["refresh"])
        except ValueError:
            fail("--refresh must be a whole number of seconds")
        if o["refresh"] < 1:
            fail("--refresh must be at least 1")
    return o


def load_settings(path):
    if not os.path.exists(path):
        return {}, False
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        fail("cannot read %s as JSON (%s); fix it first, nothing was changed" % (path, e))
    if not isinstance(data, dict):
        fail("%s is not a JSON object; nothing was changed" % path)
    return data, True


def write_settings(path, data, existed):
    backup = None
    if existed:
        backup = "%s.bak-statusline-%s" % (path, time.strftime("%Y%m%d%H%M%S"))
        shutil.copy2(path, backup)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.tmp-%d" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    if existed:
        shutil.copymode(path, tmp)
    os.replace(tmp, path)
    return backup


def show(label, value):
    print("%s: %s" % (label, json.dumps(value, indent=2, ensure_ascii=False) if value is not None else "(none)"))


def main():
    o = parse(sys.argv[1:])
    # Edit the real file behind a symlink (dotfile managers) instead of replacing the link.
    settings = os.path.realpath(os.path.expanduser(o["settings"]))
    data, existed = load_settings(settings)
    current = data.get("statusLine")

    if o["uninstall"]:
        if not current or METER not in str(current.get("command", "") if isinstance(current, dict) else ""):
            print("No statusline-cost-meter statusLine in %s; nothing to do." % settings)
            return
        print("Target file: %s" % settings)
        show("Remove statusLine", current)
        if o["dry-run"]:
            print("Dry run: nothing written.")
            return
        del data["statusLine"]
        backup = write_settings(settings, data, existed)
        print("Removed. Backup: %s" % backup)
        print("Revert: cp %s %s" % (shlex.quote(backup), shlex.quote(settings)))
        return

    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), METER)
    if not os.path.isfile(src):
        fail("meter script not found next to this installer: %s" % src)
    dest_dir = os.path.abspath(os.path.expanduser(o["dest"]))
    dest = os.path.join(dest_dir, METER)
    if os.name == "nt":
        command = 'python "%s"' % dest + "".join(' "%s"' % a for a in o["meter_args"])
    else:
        command = " ".join(["python3", shlex.quote(dest)] + [shlex.quote(a) for a in o["meter_args"]])
    new = {"type": "command", "command": command, "padding": 0}
    if o["refresh"]:
        new["refreshInterval"] = o["refresh"]

    print("Target file: %s%s" % (settings, "" if existed else " (will be created)"))
    print("Copy: %s -> %s" % (src, dest))
    show("Current statusLine", current)
    show("New statusLine", new)
    if current == new:
        print("Already installed with these settings; only the script copy would be refreshed.")
    elif current and not o["force"]:
        print("A different statusLine is already set. Nothing changed. "
              "Rerun with --force to replace it (a backup is kept), or merge by hand.")
        sys.exit(3)
    if o["dry-run"]:
        print("Dry run: nothing written.")
        return

    os.makedirs(dest_dir, mode=0o700, exist_ok=True)
    shutil.copyfile(src, dest)
    os.chmod(dest, 0o755)
    if current == new:
        print("Script refreshed. Settings unchanged.")
        return
    data["statusLine"] = new
    backup = write_settings(settings, data, existed)
    print("Installed. The status line appears on the next render (send a message or wait for refreshInterval).")
    if backup:
        print("Backup: %s" % backup)
        print("Revert: cp %s %s" % (shlex.quote(backup), shlex.quote(settings)))
    else:
        print("Revert: python3 %s --settings %s --uninstall" % (shlex.quote(os.path.abspath(__file__)), shlex.quote(settings)))


if __name__ == "__main__":
    main()
