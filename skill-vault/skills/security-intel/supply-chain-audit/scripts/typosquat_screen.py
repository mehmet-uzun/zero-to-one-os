#!/usr/bin/env python3
"""Screen package names for typosquatting before they are installed.

Subcommands
  screen   offline: compare candidate names with popular names (built-in seed
           plus optional --corpus files) and flag near-misses. Exit 1 if any
           name is flagged. Use it on an AI-suggested or tutorial dependency
           list, or on the added lines of a manifest diff.
  mutate   offline: print the squat variants an attacker would register for a
           legitimate name (omission, repetition, adjacent swap, keyboard
           neighbour, delimiter swap, word order, suffixes).
  enrich   ONLINE: fetch registry metadata for triage (age, releases,
           maintainers, install scripts, repository, weekly downloads). This
           sends the package names to the public registry; ask first when the
           names are private.

Examples
  python3 typosquat_screen.py screen --ecosystem pypi --name reqeusts
  git diff origin/main -- package.json | python3 typosquat_screen.py screen --ecosystem npm --stdin
  python3 typosquat_screen.py mutate --name requests
  python3 typosquat_screen.py enrich --ecosystem npm --name loadsh

Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from supply_chain_check import load_corpus, norm_name, squat_target  # noqa: E402

QWERTY_ADJ = {
    "q": "wa", "w": "qeas", "e": "wrsd", "r": "etdf", "t": "ryfg", "y": "tugh", "u": "yihj",
    "i": "uojk", "o": "ipkl", "p": "ol", "a": "qwsz", "s": "awedxz", "d": "serfcx",
    "f": "drtgvc", "g": "ftyhbv", "h": "gyujnb", "j": "huikmn", "k": "jiolm", "l": "kop",
    "z": "asx", "x": "zsdc", "c": "xdfv", "v": "cfgb", "b": "vghn", "n": "bhjm", "m": "njk",
    "0": "9", "1": "2", "2": "13", "3": "24", "4": "35",
}
DELIMS = ["-", "_", ".", ""]
NAME_TOKEN = re.compile(r"^@?[A-Za-z0-9][A-Za-z0-9._/-]*$")


def mutations(name: str) -> set:
    n = name.lower()
    out = set()
    for i in range(len(n)):
        out.add(n[:i] + n[i + 1:])                  # omission
        out.add(n[:i] + n[i] + n[i:])               # repetition
        for repl in QWERTY_ADJ.get(n[i], ""):
            out.add(n[:i] + repl + n[i + 1:])       # keyboard neighbour
    for i in range(len(n) - 1):
        out.add(n[:i] + n[i + 1] + n[i] + n[i + 2:])  # adjacent swap
    for d in DELIMS[:-1]:
        if d in n:
            for d2 in DELIMS:
                out.add(n.replace(d, d2))           # delimiter swap
            parts = n.split(d)
            if len(parts) == 2:
                out.add(d.join(reversed(parts)))    # word order
    for suf in ("js", "py", "lib", "cli", "2", "-ng", "-dev"):
        out.add(n + suf)
        out.add(n + "-" + suf.lstrip("-"))
    out.discard(n)
    return {m for m in out if m}


def names_from_stdin(text: str):
    """Extract candidate package names from free text or the '+' lines of a diff."""
    found = []
    for line in text.splitlines():
        if line.startswith(("+++", "---")):
            continue
        if line.startswith("-"):
            continue
        line = line.lstrip("+").strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r'^"(@?[^"]+)"\s*:\s*"', line)          # package.json entry
        if m:
            found.append(m.group(1))
            continue
        m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)\s*(\[[^\]]*\])?\s*([<>=!~;].*)?$", line)
        if m:                                                 # requirements line or bare name
            found.append(m.group(1))
            continue
        for tok in re.split(r"[\s,]+", line):
            tok = tok.strip("'\"`")
            if NAME_TOKEN.match(tok) and not tok.isdigit():
                found.append(tok)
    skip = {"dependencies", "devdependencies", "peerdependencies", "optionaldependencies",
            "scripts", "name", "version"}
    return [n for n in dict.fromkeys(found) if n.lower() not in skip]


def cmd_screen(args) -> int:
    corpus = load_corpus(args.corpus, use_seed=not args.no_seed).get(args.ecosystem, set())
    names = list(args.name or [])
    if args.stdin:
        names += names_from_stdin(sys.stdin.read())
    flagged = 0
    for cand in dict.fromkeys(names):
        bare = cand.split("/", 1)[1] if cand.startswith("@") and "/" in cand else cand
        if cand.startswith("@"):
            continue  # scoped names belong to their scope owner; verify the scope instead
        hit = squat_target(bare, corpus)
        if hit:
            flagged += 1
            legit, d = hit
            how = "delimiter swap" if d == 0 else f"distance {d}"
            print(f"[FLAG] {cand} -> resembles {legit} ({how})")
        elif args.verbose:
            print(f"[ok]   {cand}")
    print(f"screened {len(set(names))} name(s), flagged {flagged}", file=sys.stderr)
    return 1 if flagged else 0


def cmd_mutate(args) -> int:
    for m in sorted(mutations(args.name)):
        print(m)
    return 0


def http_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "typosquat-screen/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def age_days(iso: str):
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt).days
    except (ValueError, AttributeError):
        return None


def enrich(ecosystem: str, name: str) -> dict:
    q = urllib.parse.quote(name, safe="@")
    try:
        if ecosystem == "npm":
            d = http_json(f"https://registry.npmjs.org/{q.replace('/', '%2F')}")
            latest = d.get("dist-tags", {}).get("latest")
            ver = d.get("versions", {}).get(latest, {})
            scripts = {k: v for k, v in (ver.get("scripts") or {}).items()
                       if k in ("preinstall", "install", "postinstall", "prepare")}
            try:
                dl = http_json(f"https://api.npmjs.org/downloads/point/last-week/{q}").get("downloads")
            except Exception:  # noqa: BLE001
                dl = None
            info = {"name": name, "latest": latest, "created": d.get("time", {}).get("created"),
                    "versions": len(d.get("versions", {})),
                    "maintainers": len(d.get("maintainers", []) or []),
                    "install_scripts": scripts, "repository": (ver.get("repository") or {}),
                    "weekly_downloads": dl}
        elif ecosystem == "pypi":
            d = http_json(f"https://pypi.org/pypi/{q}/json")
            rel = d.get("releases", {}) or {}
            uploads = sorted(f.get("upload_time_iso_8601", "") for files in rel.values() for f in files if f)
            latest_files = d.get("urls", []) or []
            info = {"name": name, "latest": d.get("info", {}).get("version"),
                    "created": uploads[0] if uploads else None, "versions": len(rel),
                    "sdist_only": bool(latest_files) and all(f.get("packagetype") == "sdist" for f in latest_files),
                    "project_urls": d.get("info", {}).get("project_urls") or {},
                    "weekly_downloads": None}
        else:
            return {"name": name, "error": "unsupported ecosystem"}
    except urllib.error.HTTPError as exc:
        return {"name": name, "error": f"HTTP {exc.code} (name may not exist: an unregistered "
                                       "name an AI suggested is a slopsquatting risk, do not register-check by installing)"}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "error": str(exc)}
    flags = []
    age = age_days(info.get("created") or "")
    if age is not None and age < 90:
        flags.append(f"young ({age} days)")
    if info.get("weekly_downloads") is not None and info["weekly_downloads"] < 1000:
        flags.append(f"low downloads ({info['weekly_downloads']}/week)")
    if info.get("install_scripts"):
        flags.append("install scripts: " + ", ".join(info["install_scripts"]))
    if info.get("sdist_only"):
        flags.append("sdist only (build code runs at install)")
    if ecosystem == "npm" and not info.get("repository"):
        flags.append("no repository link")
    if info.get("versions", 0) <= 2:
        flags.append(f"only {info.get('versions')} release(s)")
    info["risk_flags"] = flags
    return info


def cmd_enrich(args) -> int:
    host = "registry.npmjs.org" if args.ecosystem == "npm" else "pypi.org"
    print(f"note: querying {host} for {len(args.name)} name(s)", file=sys.stderr)
    print(json.dumps([enrich(args.ecosystem, n) for n in args.name], indent=2))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Typosquatting screen for package names")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("screen", help="offline near-miss screen")
    s.add_argument("--ecosystem", choices=["npm", "pypi"], required=True)
    s.add_argument("--name", action="append", help="candidate name (repeatable)")
    s.add_argument("--stdin", action="store_true", help="read names or a manifest diff from stdin")
    s.add_argument("--corpus", action="append", default=[], help="popular-name JSON, FILE or npm=FILE / pypi=FILE")
    s.add_argument("--no-seed", action="store_true")
    s.add_argument("-v", "--verbose", action="store_true")
    s.set_defaults(func=cmd_screen)
    m = sub.add_parser("mutate", help="print squat variants of a legitimate name")
    m.add_argument("--name", required=True)
    m.set_defaults(func=cmd_mutate)
    e = sub.add_parser("enrich", help="ONLINE registry metadata for triage")
    e.add_argument("--ecosystem", choices=["npm", "pypi"], required=True)
    e.add_argument("--name", action="append", required=True)
    e.set_defaults(func=cmd_enrich)
    args = p.parse_args(argv)
    if args.cmd == "screen" and not args.name and not args.stdin:
        p.error("screen needs --name or --stdin")
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
