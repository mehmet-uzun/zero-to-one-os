#!/usr/bin/env python3
"""Verify every feature flag in code has a documented owner, type, kill switch and dashboard.

Cross-references flags discovered in source code with a markdown flag registry in
which each flag is a `##` or `###` heading followed by its fields, for example:

  ## new-checkout-flow
  - Owner: payments team
  - Type: release
  - Kill switch: set to 0% when 5xx rate > baseline + 1pp for 5 min (runbook link)
  - Dashboard: <url>
  - Cleanup: remove 7 days after 100%

Reports:
  FAIL  flag in code with no registry entry
  WARN  registry entry missing a required field
  INFO  registry entry whose flag no longer appears in code (archive it)
Use as a pre-merge gate.

Usage:
  python3 kill_switch_audit.py --repo . --flag-doc docs/feature-flags.md
  python3 kill_switch_audit.py --repo . --flag-doc docs/feature-flags.md --format json --func myFlagHelper
Exit: 0 pass, 1 FAIL or WARN, 2 registry missing.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _flags import discover  # noqa: E402

REQUIRED_FIELDS = ("owner", "type", "kill switch", "dashboard")


def split_sections(text):
    sections, current, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r"^#{2,3}\s+`?([\w.\-:]+)`?\s*(\[.*\])?\s*$", line)
        if m:
            if current is not None:
                sections[current] = "\n".join(buf)
            current, buf = m.group(1), []
        else:
            buf.append(line)
    if current is not None:
        sections[current] = "\n".join(buf)
    return sections


def audit(repo, flag_doc, extra_funcs=()):
    if not os.path.isfile(flag_doc):
        return {"error": f"flag registry not found: {flag_doc}"}
    with open(flag_doc, "r", encoding="utf-8") as fh:
        sections = split_sections(fh.read())
    code_flags = discover(repo, extra_funcs)
    documented = set(sections)
    incomplete = []
    for name in sorted(set(code_flags) & documented):
        low = sections[name].lower()
        missing = [f for f in REQUIRED_FIELDS if not re.search(rf"\b{re.escape(f)}\s*:", low)]
        if missing:
            incomplete.append({"flag": name, "missing": missing})
    return {
        "code_flags": {k: v for k, v in sorted(code_flags.items())},
        "undocumented": sorted(set(code_flags) - documented),
        "incomplete": incomplete,
        "orphaned_in_doc": sorted(documented - set(code_flags)),
    }


def render_text(result):
    if "error" in result:
        print(f"ERROR: {result['error']}")
        return
    print(f"Kill switch audit: {len(result['code_flags'])} flag(s) in code")
    for name in result["undocumented"]:
        print(f"FAIL undocumented: {name} ({', '.join(result['code_flags'][name][:3])})")
    for item in result["incomplete"]:
        print(f"WARN incomplete: {item['flag']} missing {', '.join(item['missing'])}")
    for name in result["orphaned_in_doc"]:
        print(f"INFO not in code (archive entry): {name}")
    if not (result["undocumented"] or result["incomplete"]):
        print("PASS: every flag in code has owner, type, kill switch and dashboard")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--flag-doc", required=True, help="markdown flag registry, e.g. docs/feature-flags.md")
    ap.add_argument("--func", action="append", default=[], help="extra flag-evaluation function name (repeatable)")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args()
    result = audit(os.path.abspath(args.repo), args.flag_doc, args.func)
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        render_text(result)
    if "error" in result:
        return 2
    return 1 if result["undocumented"] or result["incomplete"] else 0


if __name__ == "__main__":
    sys.exit(main())
