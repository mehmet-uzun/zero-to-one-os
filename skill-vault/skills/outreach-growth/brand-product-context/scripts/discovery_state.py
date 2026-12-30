#!/usr/bin/env python3
"""discovery_state.py: checkpoint manager for the brand discovery interview.

Keeps state.json for a resumable, multi-session interview and copies module
skeletons from ../templates/discovery/. Validates every path it touches:
the output directory must resolve inside the project root, participant names
are restricted to letters, digits and hyphens, module names to a fixed list.

Usage:
  discovery_state.py init     --dir DIR --brand NAME [--participants a,b] [--root ROOT]
  discovery_state.py status   --dir DIR [--json]
  discovery_state.py start    --dir DIR --module M [--participant P]
  discovery_state.py complete --dir DIR --module M [--participant P]
  discovery_state.py skip     --dir DIR --module M
  discovery_state.py path     --dir DIR --module M [--participant P]
  discovery_state.py validate --dir DIR

Exit codes: 0 ok, 1 validation problem, 2 usage error.
Standard library only.
"""
import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

MODULES = [
    "10_purpose-why.md",
    "20_positioning.md",
    "30_audience-niche.md",
    "40_personality-archetype.md",
    "50_voice-tone.md",
    "60_narrative-story.md",
    "70_founder-tension.md",
    "90_SYNTHESIS.md",
]
PARTICIPANT_RE = re.compile(r"^[A-Za-z0-9-]{1,40}$")
TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates" / "discovery"
STATE_KEYS = {
    "session", "brand", "outputPath", "participants", "completedModules",
    "skippedModules", "inProgressModule", "nextModule", "founderProgress", "lastUpdated",
}


class StateError(Exception):
    pass


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "brand"


def resolve_dir(raw, root):
    if ".." in Path(raw).parts:
        raise StateError(f"'..' segments are not allowed in --dir: {raw}")
    root_path = Path(root).resolve()
    path = Path(raw)
    if not path.is_absolute():
        path = root_path / path
    path = path.resolve()
    try:
        path.relative_to(root_path)
    except ValueError:
        raise StateError(f"--dir must be inside the project root {root_path}: {path}")
    return path


def check_module(module):
    if module not in MODULES:
        raise StateError(f"unknown module '{module}'. Allowed: {', '.join(MODULES)}")
    return module


def check_participant(name):
    if not PARTICIPANT_RE.match(name or ""):
        raise StateError(f"invalid participant '{name}': use letters, digits and hyphens (1-40 chars)")
    return name


def next_after(module, done, skipped):
    start = MODULES.index(module) + 1 if module else 0
    for candidate in MODULES[start:]:
        if candidate not in done and candidate not in skipped:
            return candidate
    for candidate in MODULES:
        if candidate not in done and candidate not in skipped:
            return candidate
    return None


def load(directory):
    state_file = directory / "state.json"
    if not state_file.exists():
        raise StateError(f"no state.json in {directory}; run init first")
    try:
        return json.loads(state_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise StateError(f"state.json is not valid JSON: {exc}")


def save(directory, state):
    state["lastUpdated"] = now_iso()
    tmp = directory / "state.json.tmp"
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(directory / "state.json")


def module_path(directory, module, participant=None):
    check_module(module)
    if participant:
        check_participant(participant)
        return directory / "founders" / participant / module
    return directory / "modules" / module


def cmd_init(args):
    directory = resolve_dir(args.dir, args.root)
    if (directory / "state.json").exists():
        raise StateError(f"state.json already exists in {directory}; use status")
    participants = [p.strip() for p in (args.participants or "").split(",") if p.strip()]
    for p in participants:
        check_participant(p)
    (directory / "modules").mkdir(parents=True, exist_ok=True)
    (directory / "founders").mkdir(parents=True, exist_ok=True)
    state = {
        "session": f"{slugify(args.brand)}-brand-{datetime.now(timezone.utc):%Y-%m}",
        "brand": args.brand,
        "outputPath": str(directory),
        "participants": participants,
        "completedModules": [],
        "skippedModules": [],
        "inProgressModule": None,
        "nextModule": MODULES[0],
        "founderProgress": {p: [] for p in participants},
        "lastUpdated": "",
    }
    save(directory, state)
    print(f"Initialized {directory / 'state.json'}. Next: {MODULES[0]}")


def cmd_status(args):
    directory = resolve_dir(args.dir, args.root)
    state = load(directory)
    if args.json:
        print(json.dumps(state, indent=2, ensure_ascii=False))
        return
    done = state.get("completedModules", [])
    print(f"Brand: {state.get('brand')}  Session: {state.get('session')}")
    print(f"In progress: {state.get('inProgressModule') or '-'}")
    print(f"Completed ({len(done)}/{len(MODULES)}): {', '.join(done) or '-'}")
    print(f"Skipped: {', '.join(state.get('skippedModules', [])) or '-'}")
    print(f"Next: {state.get('nextModule') or '-'}")
    progress = state.get("founderProgress") or {}
    for name, modules in progress.items():
        print(f"  {name}: {', '.join(modules) or '-'}")
    current = state.get("inProgressModule")
    if current and progress:
        waiting = [n for n, mods in progress.items() if current not in mods]
        if waiting:
            print(f"Reconciliation for {current} waits on: {', '.join(waiting)}")
        else:
            print(f"All founders finished {current}: write the reconciliation into modules/{current}")


def cmd_start(args):
    directory = resolve_dir(args.dir, args.root)
    state = load(directory)
    target = module_path(directory, args.module, args.participant)
    if args.participant and args.participant not in state.get("participants", []):
        raise StateError(f"participant '{args.participant}' is not in state.json participants")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        template = TEMPLATE_DIR / args.module
        if template.exists():
            shutil.copyfile(template, target)
        else:
            target.write_text(f"# {args.module}\n\n## Raw\n\n## Synthesis\n", encoding="utf-8")
    state["inProgressModule"] = args.module
    if args.module in state.get("skippedModules", []):
        state["skippedModules"].remove(args.module)
    save(directory, state)
    print(target)


def cmd_complete(args):
    directory = resolve_dir(args.dir, args.root)
    state = load(directory)
    module = check_module(args.module)
    if args.participant:
        check_participant(args.participant)
        progress = state.setdefault("founderProgress", {})
        if args.participant not in progress:
            raise StateError(f"participant '{args.participant}' is not in state.json participants")
        if module not in progress[args.participant]:
            progress[args.participant].append(module)
        save(directory, state)
        print(f"Module {module} saved for {args.participant}. State updated.")
        return
    done = state.setdefault("completedModules", [])
    if module not in done:
        done.append(module)
    skipped = state.setdefault("skippedModules", [])
    if module in skipped:
        skipped.remove(module)
    if state.get("inProgressModule") == module:
        state["inProgressModule"] = None
    if module == "90_SYNTHESIS.md":
        state["nextModule"] = None
        save(directory, state)
        print("Brandbook complete. All modules saved.")
        return
    state["nextModule"] = next_after(module, done, skipped)
    save(directory, state)
    print(f"Module {module} saved. State updated. Next: {state['nextModule'] or '-'}")


def cmd_skip(args):
    directory = resolve_dir(args.dir, args.root)
    state = load(directory)
    module = check_module(args.module)
    skipped = state.setdefault("skippedModules", [])
    if module not in skipped and module not in state.get("completedModules", []):
        skipped.append(module)
    if state.get("inProgressModule") == module:
        state["inProgressModule"] = None
    state["nextModule"] = next_after(module, state.get("completedModules", []), skipped)
    save(directory, state)
    print(f"Skipped {module}. Next: {state['nextModule'] or '-'}")


def cmd_path(args):
    directory = resolve_dir(args.dir, args.root)
    print(module_path(directory, args.module, args.participant))


def cmd_validate(args):
    directory = resolve_dir(args.dir, args.root)
    state = load(directory)
    problems = []
    missing = STATE_KEYS - set(state)
    if missing:
        problems.append(f"missing keys: {', '.join(sorted(missing))}")
    for key in ("completedModules", "skippedModules"):
        for module in state.get(key, []) or []:
            if module not in MODULES:
                problems.append(f"{key} has unknown module {module}")
    for key in ("inProgressModule", "nextModule"):
        value = state.get(key)
        if value is not None and value not in MODULES:
            problems.append(f"{key} has unknown module {value}")
    for name in state.get("participants", []) or []:
        if not PARTICIPANT_RE.match(str(name)):
            problems.append(f"invalid participant name {name}")
    output_path = state.get("outputPath")
    if output_path and Path(output_path).resolve() != directory:
        problems.append(f"outputPath {output_path} does not match --dir {directory}")
    for module in state.get("completedModules", []) or []:
        if module in MODULES and not (directory / "modules" / module).exists():
            problems.append(f"completed module file missing: modules/{module}")
    founders_dir = directory / "founders"
    if founders_dir.exists():
        for child in founders_dir.iterdir():
            if child.is_dir() and not PARTICIPANT_RE.match(child.name):
                problems.append(f"unexpected folder in founders/: {child.name}")
    if problems:
        for p in problems:
            print(f"FAIL {p}")
        sys.exit(1)
    print("OK state.json valid")


def build_parser():
    parser = argparse.ArgumentParser(description="Brand discovery interview checkpoint manager.")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p, module=False, participant=False):
        p.add_argument("--dir", required=True, help="brand discovery directory, inside the project root")
        p.add_argument("--root", default=".", help="project root (default: current directory)")
        if module:
            p.add_argument("--module", required=True, choices=MODULES)
        if participant:
            p.add_argument("--participant", help="founder name for multi-founder mode")

    p = sub.add_parser("init", help="create state.json")
    common(p)
    p.add_argument("--brand", required=True)
    p.add_argument("--participants", default="")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("status", help="show progress")
    common(p)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("start", help="mark a module in progress and create its file")
    common(p, module=True, participant=True)
    p.set_defaults(func=cmd_start)

    p = sub.add_parser("complete", help="mark a module completed")
    common(p, module=True, participant=True)
    p.set_defaults(func=cmd_complete)

    p = sub.add_parser("skip", help="record a skipped module")
    common(p, module=True)
    p.set_defaults(func=cmd_skip)

    p = sub.add_parser("path", help="print the validated file path of a module")
    common(p, module=True, participant=True)
    p.set_defaults(func=cmd_path)

    p = sub.add_parser("validate", help="validate state.json and layout")
    common(p)
    p.set_defaults(func=cmd_validate)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
    except StateError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
