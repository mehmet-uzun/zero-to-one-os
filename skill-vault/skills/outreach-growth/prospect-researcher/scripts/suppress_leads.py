#!/usr/bin/env python3
"""Clean a prospect lead sheet against suppression layers before any outreach.

Layers, applied in order (the first hit suppresses the row):
  1. malformed_email   an email is present but is not a valid address
  2. personal_domain   free-mail address (lawful-basis risk for B2B outreach)
  3. suppression_list  email or domain in the suppression file (opt-out, bounce,
                       complaint, customer, competitor, manual block)
  4. existing_contact  email already in a CRM or campaign export (--existing)
  5. company_window    another person at the same domain was contacted within
                       --window-days (from --history)
  6. company_dedup     more than --per-domain contacts for one domain in this
                       sheet (highest score kept: Hot > Warm > Cold > Skip, or
                       a numeric score, then input order)
Rows without an email (for example local businesses reached by phone) skip
layers 1, 2 and 4 but still go through domain and phone checks.

Flags (kept rows, informational): no_lineage (missing source_urls or
verified_date), stale (verified more than --stale-days ago), role_address
(info@, sales@ ...).

Shared data directory (the same one the outreach-send-guard hook and the
reply triage recipe use): $MASTER_OUTREACH_DIR, else $CLAUDE_CONFIG_DIR/outreach,
else ~/.claude/outreach.
  suppression.txt  ENTRY<TAB>YYYY-MM-DD<TAB>REASON<TAB>NOTE, '#' comments;
                   ENTRY is an email (+tag ignored), @domain or domain (covers
                   subdomains) or a phone number. A plain list also works.
  lineage.tsv      ADDRESS<TAB>SOURCE_URL<TAB>YYYY-MM-DD[<TAB>LAWFUL_BASIS];
                   --write-lineage appends one row per kept email that has a
                   source URL and verified date, so the send guard can see where
                   each address came from.

Usage:
  python3 suppress_leads.py leads.csv [--suppression FILE] [--existing crm.csv ...]
      [--history contacted.csv] [--window-days 30] [--per-domain 1]
      [--personal-domains extra.txt] [--allow-personal] [--today YYYY-MM-DD]
      [--out kept.csv] [--suppressed-out suppressed.csv] [--log run.json]
      [--write-lineage [--lineage FILE] [--lawful-basis TEXT]] [--dry-run] [--json]
Exit codes: 0 done, 1 input error. Standard library only; no network access.
"""

import argparse
import csv
import datetime as dt
import json
import os
import re
import sys

PERSONAL_DOMAINS = {
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.uk", "yahoo.com.tr",
    "ymail.com", "hotmail.com", "hotmail.co.uk", "hotmail.com.tr", "outlook.com",
    "live.com", "msn.com", "windowslive.com", "icloud.com", "me.com", "mac.com",
    "aol.com", "protonmail.com", "proton.me", "pm.me", "mail.com", "gmx.com",
    "gmx.de", "gmx.net", "web.de", "yandex.com", "yandex.ru", "yandex.com.tr",
    "mail.ru", "tutanota.com", "fastmail.com", "zohomail.com",
}
ROLE_LOCALS = {"info", "hello", "contact", "sales", "support", "admin", "office",
               "team", "hi", "iletisim", "bilgi", "satis", "destek"}
SCORE_RANK = {"hot": 0, "warm": 1, "cold": 2, "skip": 3}
EMAIL_RE = re.compile(r"^[^@\s,;<>]+@[a-z0-9-]+(\.[a-z0-9-]+)+$")
EMAIL_COLS = ("contact_email", "email", "e-mail", "eposta")
DOMAIN_COLS = ("domain", "website", "website_url", "company_domain")


def norm_email(value):
    return (value or "").strip().strip("<>").lower()


def norm_domain(value):
    v = (value or "").strip().lower()
    v = re.sub(r"^[a-z]+://", "", v)
    v = v.split("/")[0].split("?")[0].split(":")[0]
    if v.startswith("www."):
        v = v[4:]
    return v


def email_domain(email):
    return email.split("@", 1)[1] if "@" in email else ""


def read_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        return reader.fieldnames or [], rows


def pick_col(fieldnames, candidates):
    lower = {f.lower().strip(): f for f in fieldnames}
    for c in candidates:
        if c in lower:
            return lower[c]
    return None


def data_dir():
    env = os.environ.get("MASTER_OUTREACH_DIR")
    if env:
        return os.path.expanduser(env)
    cfg = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return os.path.join(os.path.expanduser(cfg), "outreach")


def strip_tag(email):
    local, dom = email.rsplit("@", 1)
    return local.split("+", 1)[0] + "@" + dom


def norm_phone(value):
    v = (value or "").strip()
    digits = re.sub(r"\D", "", v)
    if v.startswith("00"):
        digits = digits[2:]
    return digits


def split_list_line(line):
    if "\t" in line:
        return [p.strip() for p in line.split("\t")]
    if re.fullmatch(r"(?:\+|00)?[\d\s().-]+", line):
        return [line.strip()]  # a phone number written with spaces is one entry (as in the send guard)
    return line.split()


def list_lines(path):
    if not path or not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return [l.strip() for l in fh if l.strip() and not l.strip().startswith("#")]


def load_suppression(path):
    """Return (emails, domains, phones) dicts mapping value -> reason."""
    emails, domains, phones = {}, {}, {}
    for line in list_lines(path):
        parts = split_list_line(line)
        entry = parts[0].strip().strip("<>").lower()
        reason = parts[2].lower() if len(parts) > 2 and parts[2] else "suppressed"
        if "@" in entry and not entry.startswith("@"):
            if EMAIL_RE.match(entry):
                emails.setdefault(strip_tag(entry), reason)
        elif re.fullmatch(r"(?:\+|00)?[\d\s().-]{7,}", entry):
            phones.setdefault(norm_phone(entry), reason)
        else:
            d = norm_domain(entry.lstrip("@").lstrip("*."))
            if d and "." in d:
                domains.setdefault(d, reason)
    return emails, domains, phones


def phone_hit(phone, phones):
    """Exact digits, or one number ending with the other (at least 9 digits), so
    +90 212 555 0101 matches 0212 555 0101."""
    if len(phone) < 7:
        return None
    for value in phones:
        if value == phone:
            return value
        short, long_ = sorted((value, phone), key=len)
        if len(short) >= 9 and long_.endswith(short.lstrip("0")):
            return value
    return None


def domain_hit(domain, domains):
    parts = domain.split(".")
    for i in range(len(parts) - 1):
        d = ".".join(parts[i:])
        if d in domains:
            return d
    return None


def load_existing(paths):
    found = set()
    for path in paths or []:
        fieldnames, rows = read_csv(path)
        col = pick_col(fieldnames, EMAIL_COLS)
        for row in rows:
            if col:
                e = norm_email(row.get(col))
                if "@" in e:
                    found.add(e)
            else:
                for v in row.values():
                    e = norm_email(v)
                    if "@" in e:
                        found.add(e)
    return found


def parse_date(value):
    v = (value or "").strip()[:10]
    try:
        return dt.date.fromisoformat(v)
    except ValueError:
        return None


def load_history(path):
    hist = []
    if not path or not os.path.exists(path):
        return hist
    fieldnames, rows = read_csv(path)
    ecol = pick_col(fieldnames, EMAIL_COLS)
    dcol = pick_col(fieldnames, DOMAIN_COLS)
    tcol = pick_col(fieldnames, ("contacted_at", "date", "sent_at", "enrolled_at"))
    for row in rows:
        email = norm_email(row.get(ecol)) if ecol else ""
        domain = norm_domain(row.get(dcol)) if dcol else email_domain(email)
        when = parse_date(row.get(tcol)) if tcol else None
        if domain and when:
            hist.append((email, domain, when))
    return hist


def rank(row, score_col):
    if not score_col:
        return 0
    raw = (row.get(score_col) or "").strip().lower()
    if raw in SCORE_RANK:
        return SCORE_RANK[raw]
    try:
        return -float(raw)
    except ValueError:
        return 5


def process(rows, fieldnames, opts):
    ecol = pick_col(fieldnames, EMAIL_COLS)
    dcol = pick_col(fieldnames, DOMAIN_COLS)
    scol = pick_col(fieldnames, ("score", "demand_fit", "demand_fit_score"))
    srccol = pick_col(fieldnames, ("source_urls", "sources", "source"))
    vcol = pick_col(fieldnames, ("verified_date", "last_verified", "date"))
    sup_emails, sup_domains, sup_phones = opts["suppression"]
    pcol = pick_col(fieldnames, ("phone", "telefon", "contact_phone"))
    personal = opts["personal_domains"]
    window = dt.timedelta(days=opts["window_days"])
    stale = dt.timedelta(days=opts["stale_days"])
    today = opts["today"]

    order = sorted(range(len(rows)), key=lambda i: (rank(rows[i], scol), i))
    per_domain = {}
    decisions = [None] * len(rows)
    for i in order:
        row = rows[i]
        email = norm_email(row.get(ecol)) if ecol else ""
        domain = norm_domain(row.get(dcol)) if dcol and row.get(dcol) else email_domain(email)
        hit = None
        if email and not EMAIL_RE.match(email):
            hit = ("malformed_email", f"not a valid address: {email}")
        elif email and email_domain(email) in personal and not opts["allow_personal"]:
            hit = ("personal_domain", f"free-mail domain {email_domain(email)}")
        elif email and strip_tag(email) in sup_emails:
            hit = ("suppression_list", f"email suppressed ({sup_emails[strip_tag(email)]})")
        elif domain and domain_hit(domain, sup_domains):
            d = domain_hit(domain, sup_domains)
            hit = ("suppression_list", f"domain {d} suppressed ({sup_domains[d]})")
        elif email and domain_hit(email_domain(email), sup_domains):
            d = domain_hit(email_domain(email), sup_domains)
            hit = ("suppression_list", f"domain {d} suppressed ({sup_domains[d]})")
        elif pcol and phone_hit(norm_phone(row.get(pcol)), sup_phones):
            hit = ("suppression_list",
                   f"phone suppressed ({sup_phones[phone_hit(norm_phone(row.get(pcol)), sup_phones)]})")
        elif email and email in opts["existing"]:
            hit = ("existing_contact", "already in a CRM or campaign export")
        else:
            for h_email, h_domain, when in opts["history"]:
                if h_domain == domain and h_email != email and today - when <= window and when <= today:
                    hit = ("company_window",
                           f"{domain} contacted on {when.isoformat()} (window {opts['window_days']} days)")
                    break
        if not hit and domain:
            count = per_domain.get(domain, 0)
            if count >= opts["per_domain"]:
                hit = ("company_dedup", f"already {count} contact(s) for {domain} in this sheet")
            else:
                per_domain[domain] = count + 1
        flags = []
        if not hit:
            if (srccol is None or not (row.get(srccol) or "").strip()) or \
               (vcol is None or not (row.get(vcol) or "").strip()):
                flags.append("no_lineage")
            vdate = parse_date(row.get(vcol)) if vcol else None
            if vdate and today - vdate > stale:
                flags.append("stale")
            if email and email.split("@")[0] in ROLE_LOCALS:
                flags.append("role_address")
        decisions[i] = {"index": i, "email": email, "domain": domain,
                        "suppressed_by": hit[0] if hit else "", "reason": hit[1] if hit else "",
                        "flags": flags}
    return decisions


def write_lineage(path, kept_rows, fieldnames, default_basis):
    """Append ADDRESS, first source URL, verified date and lawful basis for kept emails."""
    ecol = pick_col(fieldnames, EMAIL_COLS)
    srccol = pick_col(fieldnames, ("source_urls", "sources", "source"))
    vcol = pick_col(fieldnames, ("verified_date", "last_verified", "date"))
    bcol = pick_col(fieldnames, ("lawful_basis", "legal_basis"))
    if not (ecol and srccol and vcol):
        return 0
    known = set()
    for line in list_lines(path):
        entry = split_list_line(line)[0].lower()
        if "@" in entry and not entry.startswith("@"):
            known.add(strip_tag(entry))
    new_lines = []
    for row in kept_rows:
        email = norm_email(row.get(ecol))
        if not EMAIL_RE.match(email) or strip_tag(email) in known:
            continue
        urls = re.findall(r"https?://[^\s,;|]+", row.get(srccol) or "")
        vdate = parse_date(row.get(vcol))
        if not urls or not vdate:
            continue
        basis = re.sub(r"[\t\r\n]+", " ", (row.get(bcol) if bcol else "") or default_basis).strip()
        new_lines.append("\t".join([strip_tag(email), urls[0], vdate.isoformat()] + ([basis] if basis else [])))
        known.add(strip_tag(email))
    if new_lines:
        os.makedirs(os.path.dirname(os.path.abspath(path)), mode=0o700, exist_ok=True)
        is_new = not os.path.exists(path)
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as fh:
            if is_new:
                fh.write("# address\tsource_url\tdate\tlawful_basis  (shared outreach lineage)\n")
            fh.write("\n".join(new_lines) + "\n")
    return len(new_lines)


def write_csv(path, fieldnames, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Apply suppression layers to a prospect CSV.")
    ap.add_argument("leads", help="lead sheet CSV")
    ap.add_argument("--suppression", default=os.path.join(data_dir(), "suppression.txt"),
                    help="shared suppression list (default: <data dir>/suppression.txt)")
    ap.add_argument("--existing", action="append", default=[], help="CRM or campaign export CSV (repeatable)")
    ap.add_argument("--history", help="CSV of past contacts: email, domain, contacted_at")
    ap.add_argument("--window-days", type=int, default=30)
    ap.add_argument("--per-domain", type=int, default=1)
    ap.add_argument("--stale-days", type=int, default=180)
    ap.add_argument("--personal-domains", help="text file with extra free-mail domains, one per line")
    ap.add_argument("--allow-personal", action="store_true", help="flag instead of suppress free-mail")
    ap.add_argument("--today", help="YYYY-MM-DD, for reproducible runs (default: today)")
    ap.add_argument("--out")
    ap.add_argument("--suppressed-out")
    ap.add_argument("--log", help="write a JSON run log")
    ap.add_argument("--write-lineage", action="store_true",
                    help="append source lineage of kept emails to the shared lineage.tsv")
    ap.add_argument("--lineage", default=os.path.join(data_dir(), "lineage.tsv"))
    ap.add_argument("--lawful-basis", default="", help="default basis when the sheet has no lawful_basis column")
    ap.add_argument("--dry-run", action="store_true", help="print the summary, write no files")
    ap.add_argument("--json", action="store_true", help="print the summary as JSON")
    args = ap.parse_args(argv)

    try:
        fieldnames, rows = read_csv(args.leads)
        if not fieldnames:
            raise ValueError("lead sheet has no header row")
        personal = set(PERSONAL_DOMAINS)
        if args.personal_domains:
            with open(args.personal_domains, "r", encoding="utf-8") as fh:
                personal |= {norm_domain(l) for l in fh if l.strip() and not l.startswith("#")}
        today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
        opts = {
            "suppression": load_suppression(args.suppression),
            "existing": load_existing(args.existing),
            "history": load_history(args.history),
            "window_days": args.window_days,
            "per_domain": max(1, args.per_domain),
            "stale_days": args.stale_days,
            "personal_domains": personal,
            "allow_personal": args.allow_personal,
            "today": today,
        }
    except (OSError, ValueError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    decisions = process(rows, fieldnames, opts)
    kept, dropped = [], []
    for d in decisions:
        row = dict(rows[d["index"]])
        if d["suppressed_by"]:
            row["suppressed_by"], row["suppression_reason"] = d["suppressed_by"], d["reason"]
            dropped.append(row)
        else:
            row["suppression_flags"] = ";".join(d["flags"])
            kept.append(row)

    by_layer = {}
    for d in decisions:
        if d["suppressed_by"]:
            by_layer[d["suppressed_by"]] = by_layer.get(d["suppressed_by"], 0) + 1
    flag_counts = {}
    for d in decisions:
        for f in d["flags"]:
            flag_counts[f] = flag_counts.get(f, 0) + 1
    summary = {
        "input_rows": len(rows),
        "kept": len(kept),
        "suppressed": len(dropped),
        "suppressed_by_layer": by_layer,
        "flags_on_kept": flag_counts,
        "suppression_file": args.suppression if os.path.exists(args.suppression) else None,
        "today": today.isoformat(),
        "dry_run": args.dry_run,
    }

    base = os.path.splitext(args.leads)[0]
    out = args.out or base + ".kept.csv"
    sup_out = args.suppressed_out or base + ".suppressed.csv"
    if not args.dry_run:
        write_csv(out, list(fieldnames) + ["suppression_flags"], kept)
        write_csv(sup_out, list(fieldnames) + ["suppressed_by", "suppression_reason"], dropped)
        summary["kept_file"], summary["suppressed_file"] = out, sup_out
        if args.write_lineage:
            try:
                summary["lineage_rows_added"] = write_lineage(args.lineage, kept, fieldnames,
                                                              args.lawful_basis)
                summary["lineage_file"] = args.lineage
            except OSError as exc:
                print(f"error: lineage not written: {exc}", file=sys.stderr)
                return 1
        if args.log:
            log = dict(summary, decisions=decisions)
            os.makedirs(os.path.dirname(os.path.abspath(args.log)), exist_ok=True)
            with open(args.log, "w", encoding="utf-8") as fh:
                json.dump(log, fh, ensure_ascii=False, indent=2)
            summary["log_file"] = args.log

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        if summary["suppression_file"] is None:
            print(f"note: suppression file not found ({args.suppression}); layer 3 checked nothing")
        print(f"rows: {summary['input_rows']}  kept: {summary['kept']}  suppressed: {summary['suppressed']}")
        for layer, n in sorted(by_layer.items()):
            print(f"  suppressed by {layer}: {n}")
        for flag, n in sorted(flag_counts.items()):
            print(f"  flagged {flag}: {n}")
        if not args.dry_run:
            print(f"kept -> {out}\nsuppressed -> {sup_out}")
            if "lineage_file" in summary:
                print(f"lineage rows added: {summary['lineage_rows_added']} -> {summary['lineage_file']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
