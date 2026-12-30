#!/usr/bin/env python3
"""Merge staged opt-outs, bounces and blocks into the shared outreach suppression
list, add a single entry, or verify that entries are present.

Shared data directory: $MASTER_OUTREACH_DIR, else $CLAUDE_CONFIG_DIR/outreach,
else ~/.claude/outreach. The list is suppression.txt in that directory, the
same file the outreach-send-guard hook reads:

  ENTRY<TAB>YYYY-MM-DD<TAB>REASON<TAB>NOTE      ('#' lines are comments)

  ENTRY   email (a +tag is ignored), @domain (covers subdomains) or phone
  REASON  optout | bounce | complaint | customer | competitor | active-deal | manual
          aliases accepted: opt_out, unsubscribe -> optout; bounce_hard,
          hard_bounce, bounce_soft_repeat -> bounce; left_company,
          wrong_contact_left -> manual (note prefixed "left company")

A staged file uses the same line format; date and note may be empty. Lines
without tabs are split on whitespace (entry, date, reason, rest = note).

Usage:
  python3 suppression_add.py --from staged.tsv [--file F] [--dry-run] [--json]
  python3 suppression_add.py --add dana@acme.example --reason optout --note "reply 2026-10-01"
  python3 suppression_add.py --verify dana@acme.example bounce.example
Exit codes: 0 ok (for --verify: every entry is suppressed), 1 input error,
3 --verify found an entry that is not suppressed, 4 some staged lines were
invalid (valid lines were still written; fix and re-run).
Standard library only; no network access. Appends, never rewrites the list.
"""

import argparse
import datetime as dt
import json
import os
import re
import sys

REASONS = ("optout", "bounce", "complaint", "customer", "competitor", "active-deal", "manual")
ALIASES = {
    "opt_out": "optout", "opt-out": "optout", "unsubscribe": "optout", "stop": "optout",
    "bounce_hard": "bounce", "hard_bounce": "bounce", "bounce_soft_repeat": "bounce",
    "soft_bounce_repeat": "bounce",
    "left_company": "manual", "wrong_contact_left": "manual",
    "active_deal": "active-deal",
}
LEFT_COMPANY = {"left_company", "wrong_contact_left"}
EMAIL_RE = re.compile(r"^[a-z0-9._%+'-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}$")
DOMAIN_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*\.[a-z]{2,}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HEADER = "# entry\tdate\treason\tnote  (shared outreach suppression list; one entry per line)\n"


def data_dir():
    env = os.environ.get("MASTER_OUTREACH_DIR")
    if env:
        return os.path.expanduser(env)
    cfg = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return os.path.join(os.path.expanduser(cfg), "outreach")


def norm_email(e):
    e = e.strip().lower()
    local, dom = e.rsplit("@", 1)
    return local.split("+", 1)[0] + "@" + dom


def norm_phone(p):
    plus = p.strip().startswith(("+", "00"))
    digits = re.sub(r"\D", "", p)
    if p.strip().startswith("00"):
        digits = digits[2:]
    return ("+" if plus else "") + digits


def classify_entry(entry):
    """Return (kind, stored_value) or None. Domains are stored as @domain."""
    e = (entry or "").strip().strip("<>").lower()
    e = re.sub(r"^mailto:", "", e)
    if not e:
        return None
    if "@" in e and not e.startswith("@"):
        return ("email", norm_email(e)) if EMAIL_RE.match(e) else None
    if re.fullmatch(r"(?:\+|00)?[\d\s().-]{7,}", e):
        p = norm_phone(e)
        return ("phone", p) if 7 <= len(p.lstrip("+")) <= 15 else None
    d = re.sub(r"^[a-z]+://", "", e.lstrip("@")).split("/")[0].lstrip("*.")
    if d.startswith("www."):
        d = d[4:]
    return ("domain", "@" + d) if DOMAIN_RE.match(d) else None


def phone_match(a, b):
    """Same rule as the send guard: equal digits, or one number ends with the other
    (at least 9 digits), so +90 212 555 0101 matches 0212 555 0101."""
    da, db = a.lstrip("+"), b.lstrip("+")
    if da == db:
        return True
    short, long_ = sorted((da, db), key=len)
    return len(short) >= 9 and long_.endswith(short)


def split_line(line):
    if "\t" in line:
        parts = [p.strip() for p in line.split("\t")]
    elif re.fullmatch(r"(?:\+|00)?[\d\s().-]+", line):
        parts = [line.strip()]  # a phone number written with spaces is one entry
    else:
        tokens = line.split()
        parts = tokens[:3] + ([" ".join(tokens[3:])] if len(tokens) > 3 else [])
    while len(parts) < 4:
        parts.append("")
    return parts[:4]


def read_lines(path):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return [l.strip() for l in fh if l.strip() and not l.strip().startswith("#")]


class Book:
    def __init__(self, lines):
        self.emails, self.domains, self.phones = set(), set(), set()
        for line in lines:
            got = classify_entry(split_line(line)[0])
            if got:
                self.add(*got)

    def add(self, kind, value):
        {"email": self.emails, "domain": self.domains, "phone": self.phones}[kind].add(value)

    def covers(self, kind, value):
        if kind == "phone":
            return any(phone_match(value, p) for p in self.phones)
        if kind == "email":
            if value in self.emails:
                return True
            dom = value.rsplit("@", 1)[1]
        else:
            dom = value[1:]
        parts = dom.split(".")
        return any("@" + ".".join(parts[i:]) in self.domains for i in range(len(parts) - 1))


def parse_reason(raw):
    r = (raw or "").strip().lower() or "manual"
    canonical = ALIASES.get(r, r)
    return canonical if canonical in REASONS else None, r in LEFT_COMPANY


def main(argv=None):
    ap = argparse.ArgumentParser(description="Maintain the shared outreach suppression list.")
    ap.add_argument("--file", default=os.path.join(data_dir(), "suppression.txt"))
    ap.add_argument("--from", dest="from_file", help="staged file in the list's line format")
    ap.add_argument("--add", help="single email, @domain or phone to add")
    ap.add_argument("--reason", default="optout")
    ap.add_argument("--note", default="")
    ap.add_argument("--verify", nargs="+", help="exit 0 only if every entry is suppressed")
    ap.add_argument("--today", help="YYYY-MM-DD (default: today)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    try:
        today = (dt.date.fromisoformat(args.today) if args.today else dt.date.today()).isoformat()
        book = Book(read_lines(args.file))
        if args.verify:
            report = {}
            for entry in args.verify:
                got = classify_entry(entry)
                report[entry] = bool(got) and book.covers(*got)
            if args.json:
                print(json.dumps({"file": args.file, "suppressed": report}, ensure_ascii=False))
            else:
                for entry, hit in report.items():
                    print(f"{entry}: {'suppressed' if hit else 'NOT suppressed'}")
            return 0 if all(report.values()) else 3
        staged = []
        if args.add:
            staged.append((args.add, "", args.reason, args.note))
        if args.from_file:
            staged += [tuple(split_line(l)) for l in read_lines(args.from_file)]
        if not staged:
            raise ValueError("nothing to do: use --from, --add or --verify")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    added, present, errors = [], [], []
    for entry, date, reason_raw, note in staged:
        got = classify_entry(entry)
        if not got:
            errors.append(f"not an email, @domain or phone: {entry}")
            continue
        reason, left = parse_reason(reason_raw)
        if not reason:
            errors.append(f"unknown reason '{reason_raw}' for {entry}; use one of {', '.join(REASONS)}")
            continue
        if book.covers(*got):
            present.append(got[1])
            continue
        if date and not DATE_RE.match(date):
            errors.append(f"bad date '{date}' for {entry}; use YYYY-MM-DD")
            continue
        note = re.sub(r"[\t\r\n]+", " ", note or "")[:200]
        if left and not note.lower().startswith("left company"):
            note = ("left company; " + note).strip("; ")
        book.add(*got)
        added.append({"entry": got[1], "date": date or today, "reason": reason, "note": note})

    if added and not args.dry_run:
        try:
            folder = os.path.dirname(os.path.abspath(args.file))
            os.makedirs(folder, mode=0o700, exist_ok=True)
            new = not os.path.exists(args.file)
            fd = os.open(args.file, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as fh:
                if new:
                    fh.write(HEADER)
                for a in added:
                    fh.write(f"{a['entry']}\t{a['date']}\t{a['reason']}\t{a['note']}\n")
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1

    result = {"file": args.file, "added": [a["entry"] for a in added], "already_covered": present,
              "errors": errors, "dry_run": args.dry_run}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        verb = "would add" if args.dry_run else "added"
        print(f"{verb}: {len(added)}  already covered: {len(present)}  errors: {len(errors)}  -> {args.file}")
        for a in added:
            print(f"  + {a['entry']} ({a['reason']}) {a['note']}")
        for e in errors:
            print(f"  ! {e}")
    return 4 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
