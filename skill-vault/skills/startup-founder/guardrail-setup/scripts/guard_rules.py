#!/usr/bin/env python3
"""Read-only helper for guard rule files (Markdown + frontmatter).

Rule files are read by the guard rule engine hook on every matching event:
    .claude/guard-rules/<name>.md            (current location)
    .claude/hookify.<name>.local.md          (legacy location, still read)

This tool never writes or edits a rule file. Creating, enabling or disabling a
rule is a visible file edit done with the editor tools, so guard hooks and the
permission system see it. Here you only list, validate, test and scaffold.

Subcommands
-----------
    list      [--project-dir DIR]                 table of all rules
    validate  [--project-dir DIR] [FILE ...]      syntax, regex and ReDoS checks
    test      FILE (--text T | --set field=value ...) [--expect match|nomatch]
    scaffold  --name N --event E --action A (--pattern RE | --condition f:op:pattern ...)
              --message TEXT                      print a new rule file to stdout
    selftest

Exit codes: 0 ok, 1 problems found (validate) or expectation failed (test),
2 usage error. Python 3.8+ standard library only; no network.
"""

from __future__ import annotations

import argparse
import glob
import os
import re
import sys
import tempfile

EVENTS = {"bash", "file", "stop", "prompt", "all"}
ACTIONS = {"warn", "ask", "block"}
OPERATORS = {"regex_match", "contains", "equals", "not_contains", "starts_with", "ends_with"}
FIELDS = {
    "bash": {"command"},
    "file": {"file_path", "new_text", "old_text", "content"},
    "prompt": {"user_prompt"},
    "stop": {"transcript", "reason"},
}
DEFAULT_FIELD = {"bash": "command", "file": "new_text"}
NAME_PREFIXES = ("warn-", "ask-", "block-", "require-", "prevent-", "check-")

# A quantified group that itself contains a quantifier: (a+)+, (.*)*, (\w+){2,}
NESTED_QUANTIFIER = re.compile(r"\((?:[^()\\]|\\.)*[+*](?:[^()\\]|\\.)*\)\s*(?:[+*]|\{\d*,\d*\})")


# ------------------------------------------------------------------ parsing


def _scalar(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    low = value.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    return value


def parse_rule_text(text):
    """Return (frontmatter dict, message body, problems)."""
    problems = []
    if not text.startswith("---"):
        return {}, text, ["file must start with a '---' frontmatter line"]
    lines = text.splitlines()
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return {}, text, ["frontmatter has no closing '---' line"]
    front, body = lines[1:end], "\n".join(lines[end + 1:]).strip()

    data = {}
    key = None
    items = None
    current = None
    for raw in front:
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        stripped = raw.strip()
        if indent == 0 and not stripped.startswith("-"):
            if items is not None and key:
                if current:
                    items.append(current)
                data[key] = items
            items, current = None, None
            if ":" not in stripped:
                problems.append("unreadable frontmatter line: %r" % stripped)
                continue
            key, value = stripped.split(":", 1)
            key = key.strip()
            if value.strip():
                data[key] = _scalar(value)
                key = None
            else:
                items = []
        elif stripped.startswith("-") and items is not None:
            if current:
                items.append(current)
                current = None
            entry = stripped[1:].strip()
            if ":" in entry:
                k, v = entry.split(":", 1)
                current = {k.strip(): _scalar(v)}
            else:
                items.append(_scalar(entry))
        elif current is not None and ":" in stripped:
            k, v = stripped.split(":", 1)
            current[k.strip()] = _scalar(v)
        else:
            problems.append("unreadable frontmatter line: %r" % stripped)
    if items is not None and key:
        if current:
            items.append(current)
        data[key] = items
    return data, body, problems


def conditions_of(rule):
    conditions = rule.get("conditions")
    if isinstance(conditions, list) and conditions:
        return [c for c in conditions if isinstance(c, dict)]
    pattern = rule.get("pattern")
    if isinstance(pattern, str) and pattern:
        field = DEFAULT_FIELD.get(rule.get("event", "all"), "content")
        return [{"field": field, "operator": "regex_match", "pattern": pattern}]
    return []


def validate_rule(path, text):
    """Return (rule dict, list of (level, message))."""
    rule, body, problems = parse_rule_text(text)
    out = [("error", p) for p in problems]
    if not rule:
        return rule, out
    name = rule.get("name")
    if not name or not isinstance(name, str):
        out.append(("error", "missing 'name'"))
    else:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
            out.append(("warn", "name %r is not kebab-case" % name))
        if not name.startswith(NAME_PREFIXES):
            out.append(("note", "name %r: start with a verb prefix (%s)" % (name, ", ".join(NAME_PREFIXES))))
    if "enabled" not in rule:
        out.append(("error", "missing 'enabled' (true or false)"))
    elif not isinstance(rule["enabled"], bool):
        out.append(("error", "'enabled' must be true or false, got %r" % rule["enabled"]))
    event = rule.get("event")
    if event not in EVENTS:
        out.append(("error", "event %r is not one of %s" % (event, ", ".join(sorted(EVENTS)))))
    action = rule.get("action", "warn")
    if action not in ACTIONS:
        out.append(("error", "action %r is not one of %s" % (action, ", ".join(sorted(ACTIONS)))))
    if rule.get("pattern") and rule.get("conditions"):
        out.append(("warn", "both 'pattern' and 'conditions' set; 'conditions' wins and 'pattern' is ignored"))
    conds = conditions_of(rule)
    if not conds:
        out.append(("error", "no 'pattern' and no 'conditions': the rule can never match"))
    for number, cond in enumerate(conds, 1):
        field, op, pattern = cond.get("field"), cond.get("operator", "regex_match"), cond.get("pattern")
        label = "condition %d" % number
        if not field:
            out.append(("error", "%s has no 'field'" % label))
        elif event in FIELDS and field not in FIELDS[event]:
            out.append(("warn", "%s: field %r is not available on %s events (expected %s)"
                        % (label, field, event, ", ".join(sorted(FIELDS[event])))))
        if op not in OPERATORS:
            out.append(("error", "%s: unknown operator %r" % (label, op)))
        if pattern is None or pattern == "":
            out.append(("error", "%s has an empty 'pattern'" % label))
            continue
        pattern = str(pattern)
        if op == "regex_match":
            try:
                compiled = re.compile(pattern, re.IGNORECASE)
            except re.error as err:
                out.append(("error", "%s: invalid regex %r: %s" % (label, pattern, err)))
                continue
            if NESTED_QUANTIFIER.search(pattern):
                out.append(("error", "%s: nested quantifier in %r can hang the hook (ReDoS); rewrite without a quantified group that contains a quantifier" % (label, pattern)))
            if compiled.search("") is not None:
                out.append(("warn", "%s: %r matches the empty string, so it matches every input" % (label, pattern)))
    if not body:
        out.append(("warn", "empty message body: the model gets no reason or alternative"))
    return rule, out


# -------------------------------------------------------------------- files


def rule_files(project_dir):
    base = os.path.join(project_dir, ".claude")
    found = sorted(glob.glob(os.path.join(base, "guard-rules", "*.md")))
    found += sorted(glob.glob(os.path.join(base, "hookify.*.local.md")))
    return found


def read(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


# ----------------------------------------------------------------- commands


def summary_of(rule):
    conds = conditions_of(rule)
    if not conds:
        return "(none)"
    parts = []
    for cond in conds:
        op = cond.get("operator", "regex_match")
        sign = "~" if op == "regex_match" else op
        parts.append("%s %s %s" % (cond.get("field"), sign, cond.get("pattern")))
    return " AND ".join(parts)


def cmd_list(args):
    files = rule_files(args.project_dir)
    if not files:
        print("No guard rules under %s/.claude (guard-rules/*.md or hookify.*.local.md)." % args.project_dir)
        return 0
    rows = []
    enabled = 0
    for path in files:
        rule, body, _ = parse_rule_text(read(path))
        on = rule.get("enabled") is True
        enabled += on
        preview = re.sub(r"\s+", " ", body)[:60]
        rows.append((rule.get("name", "?"), "on" if on else "off", rule.get("event", "?"),
                     rule.get("action", "warn"), summary_of(rule)[:48], os.path.relpath(path, args.project_dir), preview))
    print("| Name | State | Event | Action | Match | File |")
    print("|---|---|---|---|---|---|")
    for row in rows:
        print("| %s | %s | %s | %s | `%s` | %s |" % row[:6])
    print("")
    print("Total: %d rules (%d enabled, %d disabled)" % (len(rows), enabled, len(rows) - enabled))
    for row in rows:
        print("- %s: %s" % (row[0], row[6] or "(no message)"))
    return 0


def cmd_validate(args):
    files = args.files or rule_files(args.project_dir)
    if not files:
        print("No rule files to validate.")
        return 0
    errors = 0
    names = {}
    for path in files:
        try:
            rule, findings = validate_rule(path, read(path))
        except OSError as err:
            print("%s\n  error: %s" % (path, err))
            errors += 1
            continue
        name = rule.get("name")
        if name:
            names.setdefault(name, []).append(path)
        status = "ok" if not findings else ""
        print("%s %s" % (path, status))
        for level, message in findings:
            print("  %s: %s" % (level, message))
            errors += level == "error"
    for name, paths in names.items():
        if len(paths) > 1:
            print("error: rule name %r is used by %d files: %s" % (name, len(paths), ", ".join(paths)))
            errors += 1
    print("")
    print("%d error(s)" % errors)
    return 1 if errors else 0


def evaluate(cond, values):
    field = cond.get("field")
    if field not in values:
        return None
    value, pattern, op = values[field], str(cond.get("pattern", "")), cond.get("operator", "regex_match")
    if op == "regex_match":
        return bool(re.search(pattern, value, re.IGNORECASE))
    if op == "contains":
        return pattern in value
    if op == "equals":
        return pattern == value
    if op == "not_contains":
        return pattern not in value
    if op == "starts_with":
        return value.startswith(pattern)
    if op == "ends_with":
        return value.endswith(pattern)
    return False


def cmd_test(args):
    rule, findings = validate_rule(args.file, read(args.file))
    errs = [m for level, m in findings if level == "error"]
    if errs:
        print("rule has errors, fix them first:")
        for message in errs:
            print("  - %s" % message)
        return 2
    conds = conditions_of(rule)
    values = {}
    if args.text is not None:
        values[conds[0].get("field")] = args.text
    for item in args.set or []:
        if "=" not in item:
            print("--set expects field=value, got %r" % item)
            return 2
        k, v = item.split("=", 1)
        values[k] = v
    overall = True
    for cond in conds:
        result = evaluate(cond, values)
        label = {True: "MATCH", False: "no match", None: "MISSING FIELD"}[result]
        print("  %-13s %s %s %r" % (label, cond.get("field"), cond.get("operator", "regex_match"), cond.get("pattern")))
        overall = overall and bool(result)
    verdict = "MATCH" if overall else "NO MATCH"
    print("%s -> %s (action %s, enabled %s)" % (rule.get("name"), verdict, rule.get("action", "warn"), rule.get("enabled")))
    if args.expect:
        wanted = args.expect == "match"
        if wanted != overall:
            print("expectation failed: wanted %s" % args.expect)
            return 1
    return 0


def cmd_scaffold(args):
    lines = ["---", "name: %s" % args.name, "enabled: true", "event: %s" % args.event, "action: %s" % args.action]
    if args.tool_matcher:
        lines.append("tool_matcher: %s" % args.tool_matcher)
    if args.pattern:
        lines.append("pattern: %s" % args.pattern)
    if args.condition:
        lines.append("conditions:")
        for spec in args.condition:
            parts = spec.split(":", 2)
            if len(parts) != 3:
                sys.stderr.write("--condition expects field:operator:pattern, got %r\n" % spec)
                return 2
            lines += ["  - field: %s" % parts[0], "    operator: %s" % parts[1], "    pattern: %s" % parts[2]]
    lines += ["---", "", args.message.strip(), ""]
    text = "\n".join(lines)
    _, findings = validate_rule("<scaffold>", text)
    errs = [m for level, m in findings if level == "error"]
    if errs:
        for message in errs:
            sys.stderr.write("error: %s\n" % message)
        return 1
    for level, message in findings:
        sys.stderr.write("%s: %s\n" % (level, message))
    sys.stdout.write(text)
    return 0


def run_selftest():
    good = ("---\nname: block-force-push\nenabled: true\nevent: bash\naction: block\n"
            "pattern: git\\s+push\\s+.*(--force|-f\\b)\n---\n\nForce push rewrites shared history. Push a new commit instead.\n")
    multi = ("---\nname: warn-env-api-key\nenabled: true\nevent: file\naction: warn\nconditions:\n"
             "  - field: file_path\n    operator: regex_match\n    pattern: \\.env$\n"
             "  - field: new_text\n    operator: contains\n    pattern: API_KEY\n---\n\nKeep keys out of tracked files.\n")
    redos = "---\nname: warn-bad\nenabled: true\nevent: bash\npattern: (a+)+$\n---\n\nmsg\n"
    broken = "---\nname: x\nenabled: yes\nevent: shell\npattern: ([\n---\n"
    checks = []
    _, f = validate_rule("good", good)
    checks.append(("valid rule has no errors", not [m for l, m in f if l == "error"]))
    rule, f = validate_rule("multi", multi)
    checks.append(("conditions list parsed", len(conditions_of(rule)) == 2))
    checks.append(("multi-condition match", all(evaluate(c, {"file_path": "/p/.env", "new_text": "API_KEY=x"}) for c in conditions_of(rule))))
    _, f = validate_rule("redos", redos)
    checks.append(("nested quantifier rejected", any("ReDoS" in m for l, m in f)))
    _, f = validate_rule("broken", broken)
    errs = [m for l, m in f if l == "error"]
    checks.append(("bad enabled, event and regex reported", len(errs) >= 3))
    rule, _, _ = parse_rule_text(good)
    cond = conditions_of(rule)[0]
    checks.append(("force push matches", evaluate(cond, {"command": "git push origin main --force"})))
    checks.append(("plain push does not match", not evaluate(cond, {"command": "git push origin main"})))
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, ".claude", "guard-rules"))
        with open(os.path.join(tmp, ".claude", "guard-rules", "block-force-push.md"), "w") as h:
            h.write(good)
        with open(os.path.join(tmp, ".claude", "hookify.legacy.local.md"), "w") as h:
            h.write(multi)
        checks.append(("both locations discovered", len(rule_files(tmp)) == 2))
    failed = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print("  %-40s %s" % (name, "ok" if ok else "FAIL"))
    print("selftest %s" % ("FAILED: " + ", ".join(failed) if failed else "passed"))
    return 1 if failed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only helper for guard rule files.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("list")
    p.add_argument("--project-dir", default=os.getcwd())
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("validate")
    p.add_argument("--project-dir", default=os.getcwd())
    p.add_argument("files", nargs="*")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("test")
    p.add_argument("file")
    p.add_argument("--text", help="value for the rule's first condition field")
    p.add_argument("--set", action="append", help="field=value, repeatable")
    p.add_argument("--expect", choices=["match", "nomatch"])
    p.set_defaults(func=cmd_test)

    p = sub.add_parser("scaffold")
    p.add_argument("--name", required=True)
    p.add_argument("--event", required=True, choices=sorted(EVENTS))
    p.add_argument("--action", default="warn", choices=sorted(ACTIONS))
    p.add_argument("--pattern")
    p.add_argument("--condition", action="append", help="field:operator:pattern, repeatable")
    p.add_argument("--tool-matcher", help="limit to tool names, e.g. mcp__github__.*")
    p.add_argument("--message", required=True)
    p.set_defaults(func=cmd_scaffold)

    p = sub.add_parser("selftest")
    p.set_defaults(func=lambda a: run_selftest())

    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
