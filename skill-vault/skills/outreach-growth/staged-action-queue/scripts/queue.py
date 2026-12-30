#!/usr/bin/env python3
"""File-based approval queue helper. Standard library only.

Usage:
  queue.py [--root .agents/queue] new <slug> [--days-valid 3] [--due-days 14]
  queue.py [--root ...] list
  queue.py [--root ...] move <id> <pending|approved|applied|closed|rejected>
  queue.py [--root ...] due [--today YYYY-MM-DD]
  queue.py [--root ...] stale [--days 3] [--today YYYY-MM-DD]
  queue.py released <channel> <action> [--file .agents/RELEASES.md] [--today YYYY-MM-DD] [--owners a,b]
      exit 0 and the row's caps when a human released that channel and action today; exit 1 (held) otherwise.
      action must be one of publish, post, send, submit, spend, delete; on LinkedIn only publish and post.
"""
import argparse, datetime, os, re, sys

STATES = ["pending", "approved", "applied", "closed", "rejected"]


def parse_front(path):
    meta = {}
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return meta
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    return meta


def packets(root):
    for st in STATES:
        d = os.path.join(root, st)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.endswith(".md"):
                yield st, os.path.join(d, f), parse_front(os.path.join(d, f))


def today_of(a):
    return datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()


def cmd_new(a):
    t = today_of(a)
    slug = re.sub(r"[^a-z0-9]+", "-", a.slug.lower()).strip("-")
    pid = f"{t.strftime('%Y%m%d')}-{slug}"
    d = os.path.join(a.root, "pending")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, pid + ".md")
    if any(os.path.exists(os.path.join(a.root, s, pid + ".md")) for s in STATES):
        sys.exit(f"packet exists: {pid}")
    body = f"""---
id: {pid}
status: pending
created: {t}
expires: {t + datetime.timedelta(days=a.days_valid)}
action:
tier: 2
due: {t + datetime.timedelta(days=a.due_days)}
metric:
source:
baseline:
threshold:
---

## What

## Target and read-only evidence

## Preview or diff

## Rollback

## Risk

## Caps and allowlist

## Measurement plan

## Approval
approved_by:
approved_at:
note:

## Apply log
applied_at:
read_back:

## Result
measured_at:
value:
verdict:
lesson candidate:
"""
    open(p, "w", encoding="utf-8").write(body)
    print(p)


def cmd_list(a):
    bad = 0
    for st, path, meta in packets(a.root):
        flag = ""
        if meta.get("status") and meta["status"] != st:
            flag = f"  MISMATCH(status={meta['status']})"
            bad += 1
        print(f"{st:9} {meta.get('id', os.path.basename(path)):40} due={meta.get('due', '-')} expires={meta.get('expires', '-')}{flag}")
    sys.exit(1 if bad else 0)


def cmd_move(a):
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.id) or a.id.startswith("."):
        sys.exit(f"invalid packet id: {a.id!r}")
    src = None
    for st in STATES:
        p = os.path.join(a.root, st, a.id + ".md")
        if os.path.exists(p):
            src = p
            break
    if not src:
        sys.exit(f"not found: {a.id}")
    dst_dir = os.path.join(a.root, a.state)
    os.makedirs(dst_dir, exist_ok=True)
    text = open(src, encoding="utf-8").read()
    text = re.sub(r"^status:.*$", f"status: {a.state}", text, count=1, flags=re.M)
    dst = os.path.join(dst_dir, a.id + ".md")
    open(dst, "w", encoding="utf-8").write(text)
    if os.path.abspath(src) != os.path.abspath(dst):
        os.remove(src)
    print(dst)


def cmd_due(a):
    t = today_of(a)
    for st, path, meta in packets(a.root):
        if st == "applied" and meta.get("due") and datetime.date.fromisoformat(meta["due"]) <= t:
            print(f"{meta.get('id')}  metric={meta.get('metric')}  source={meta.get('source')}  baseline={meta.get('baseline')}  threshold={meta.get('threshold')}")


def cmd_stale(a):
    t = today_of(a)
    for st, path, meta in packets(a.root):
        if st == "pending" and meta.get("created"):
            age = (t - datetime.date.fromisoformat(meta["created"])).days
            if age >= a.days:
                print(f"{meta.get('id')}  waiting {age} days")


# The only verbs a release row may name. Anything else (comment, dm, invite, react, ...) is held.
RELEASE_ACTIONS = ("publish", "post", "send", "submit", "spend", "delete")
# Platforms that flag automated engagement: an allowlist, not a deny list, so a synonym or a plural
# (comments, dm, inmail, invite, endorse) can never slip through. On these channels a file can release
# only publishing of the owner's own posts; every engagement action is handled per item, by hand.
ENGAGEMENT_LOCKED = (
    # (name, channel substrings, channel prefixes, verbs a file may release)
    ("linkedin", ("linkedin", "lnkd"), ("li-", "li_", "li."), ("publish", "post")),
)


def locked_platform(channel):
    # Separators are dropped before the substring test, so linked-in, linked_in or "linked in" stay locked.
    squashed = re.sub(r"[\s._-]+", "", channel)
    for name, subs, prefixes, allowed in ENGAGEMENT_LOCKED:
        if channel == "li" or any(s in channel or s in squashed for s in subs) or channel.startswith(prefixes):
            return name, allowed
    return None, None
RELEASE_COLS = ["channel", "action", "since", "expires", "caps", "approved_by"]
# approved_by values that mean "nobody signed yet": a dash-only cell or a placeholder word is held like an empty one.
UNSIGNED = {"tbd", "tba", "todo", "pending", "none", "null", "nobody", "n/a", "na", "?"}
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
UNESCAPED_PIPE = re.compile(r"(?<!\\)\|")


def unsigned(value):
    v = (value or "").strip().lower()
    return not v or v in UNSIGNED or re.fullmatch(r"[-\u2010-\u2015_.*?\s]+", v) is not None


def table_cells(line):
    """GFM row cells: outer pipes dropped, an escaped pipe (\\|) stays inside its cell."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip().replace("\\|", "|") for c in UNESCAPED_PIPE.split(s)]


def release_rows(path):
    """Rows of the table under the '## Releases' heading; any other section (examples) is ignored.

    Lines inside an HTML comment or a fenced code block are not read (not as rows, not as headings).
    A comment or fence left open at the end of the file makes the whole file unreadable: every row is held.
    """
    rows, section, cols = [], None, None
    try:
        lines = open(path, encoding="utf-8-sig").read().splitlines()
    except OSError:
        return rows
    fence, in_comment = None, False
    for raw in lines:
        if fence:
            m = FENCE.match(raw)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not raw.strip().strip(fence[0]):
                fence = None
            continue
        line, kept = raw, ""
        while True:  # drop <!-- ... --> spans, possibly across lines
            if in_comment:
                end = line.find("-->")
                if end < 0:
                    line = ""
                    break
                line, in_comment = line[end + 3:], False
                continue
            start = line.find("<!--")
            if start < 0:
                kept += line
                break
            kept, line, in_comment = kept + line[:start], line[start + 4:], True
        line = kept
        if not line.strip():
            continue
        m = FENCE.match(line)
        if m:
            fence = m.group(1)
            continue
        if line.startswith("#"):
            section = line.lstrip("#").strip().lower()
            cols = None
            continue
        if section != "releases" or not line.strip().startswith("|"):
            continue
        cells = table_cells(line)
        if cols is None:
            cols = [c.lower().replace(" ", "_") for c in cells]
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        row = dict(zip(cols, cells))
        if len(cells) != len(cols):
            row["_bad"] = "row has %d cells, the header has %d" % (len(cells), len(cols))
        rows.append(row)
    if fence or in_comment:
        return []
    return rows


def cmd_released(a):
    t = today_of(a)
    ch, act = a.channel.strip().lower(), a.action.strip().lower()
    platform, allowed = locked_platform(ch)
    if platform and act not in allowed:
        print(f"held: {ch} {act} is never released by file on {platform} (only {', '.join(allowed)}); stage a packet per item")
        sys.exit(1)
    if act not in RELEASE_ACTIONS:
        print(f"held: {ch} {act} (unknown action; a release names one of {', '.join(RELEASE_ACTIONS)})")
        sys.exit(1)
    owners = {o.strip().lower() for o in (a.owners or "").split(",") if o.strip()}
    reason = "no release row"
    for r in release_rows(a.file):
        if r.get("channel", "").strip().lower() != ch or r.get("action", "").strip().lower() != act:
            continue
        if r.get("_bad"):
            reason = r["_bad"]
            continue
        if unsigned(r.get("approved_by")):
            reason = "row has no approved_by"
            continue
        if owners and r["approved_by"].strip().lower() not in owners:
            reason = "approved_by is not a listed owner"
            continue
        try:
            since = datetime.date.fromisoformat(r.get("since", ""))
            exp = datetime.date.fromisoformat(r["expires"]) if r.get("expires") else None
        except ValueError:
            reason = "row has an unreadable date"
            continue
        if since > t:
            reason = f"release starts {since}"
            continue
        if exp and exp < t:
            reason = f"release expired {exp}"
            continue
        print(f"released: {ch} {act} since={since} expires={exp or '-'} caps={r.get('caps') or '-'} approved_by={r['approved_by']}")
        sys.exit(0)
    print(f"held: {ch} {act} ({reason})")
    sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".agents/queue")
    sp = ap.add_subparsers(dest="cmd", required=True)
    n = sp.add_parser("new"); n.add_argument("slug"); n.add_argument("--days-valid", type=int, default=3); n.add_argument("--due-days", type=int, default=14); n.add_argument("--today")
    sp.add_parser("list")
    m = sp.add_parser("move"); m.add_argument("id"); m.add_argument("state", choices=STATES)
    d = sp.add_parser("due"); d.add_argument("--today")
    s = sp.add_parser("stale"); s.add_argument("--days", type=int, default=3); s.add_argument("--today")
    r = sp.add_parser("released"); r.add_argument("channel"); r.add_argument("action")
    r.add_argument("--file", default=".agents/RELEASES.md"); r.add_argument("--today")
    r.add_argument("--owners", help="comma-separated names allowed in approved_by; any other name is held")
    a = ap.parse_args()
    {"new": cmd_new, "list": cmd_list, "move": cmd_move, "due": cmd_due, "stale": cmd_stale,
     "released": cmd_released}[a.cmd](a)


if __name__ == "__main__":
    main()
