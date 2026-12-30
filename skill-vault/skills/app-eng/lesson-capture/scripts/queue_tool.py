#!/usr/bin/env python3
"""lesson-capture queue helper: resolve the queue, read its own entry format, find the anchor, verify, hash.

The skill still writes with the Edit tool (non-ASCII text never goes through the shell); this helper only
reads, so the anchor, the heading form and the exactly-one check come out the same on every platform.

Queue precedence: LESSON_QUEUE > isolated_dirs[].lessons (cwd under that directory) > queues.lessons >
<cwd>/tasks/lessons.md (only when it exists). An isolated cwd never resolves to a queue outside its own
directory, and a cwd outside every isolated directory never resolves to a queue inside one. A broken
isolation configuration resolves to no queue (fail-closed).

Entry format: the queue's own entries win (heading style, date form, field labels, target line), then the
schema file (queues.lesson_schema), then the packaged references/lesson-schema.md. The date form of the
heading follows the file; with no dated entry it is isolated_dirs[].date_format, then locale.date_format.

Commands (JSON on stdout):
  resolve [--cwd DIR] [--date YYYY-MM-DD]   queue, rejected list, format, today's heading
  detect-format --queue FILE                format of an existing queue (or schema) file
  anchor --queue FILE                       where a new Pending Review entry goes
  verify --queue FILE (--heading LINE | --date D --slug S)   exactly one matching heading
  hash --text TEXT                          sha1 of the normalized text (rejection list key)
  check-rejected --text TEXT [--cwd DIR]    is the normalized text on the rejection list
  check-text --text TEXT [--cwd DIR]        names that must not appear in this queue's entries
  selftest
Exit codes: 0 ok, 1 error (verify: not exactly one), 2 usage, 3 hit (check-rejected, check-text),
5 needs-input (no queue could be resolved). Python 3.9+, standard library only.
"""
import argparse, datetime, hashlib, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE_PY = os.path.normpath(os.path.join(HERE, "..", "..", "..", "scripts", "profile.py"))
PACKAGED_SCHEMA = os.path.normpath(os.path.join(HERE, "..", "references", "lesson-schema.md"))
PENDING = "## Pending Review"
SEP = " · "  # middle dot between date and slug

LABELS = {
    "en": {"rule": "Rule", "why": "Why", "when": "When to apply", "target": "→ Suggested target"},
    "tr": {"rule": "Kural", "why": "Neden", "when": "Ne zaman uygula", "target": "→ önerilen hedef"},
}
SYNONYMS = {
    "rule": ("rule", "kural"),
    "why": ("why", "neden", "reason"),
    "when": ("when to apply", "ne zaman uygula", "ne zaman", "when"),
}
_FIELD_BOLD = re.compile(r"^- \*\*(?P<label>[^*]+?):\*\*(?P<rest>.*)$")
_FIELD_PLAIN = re.compile(r"^- (?P<label>[^\s:*`][^:*`]{0,40}?):(?P<rest>(?:\s.*)?)$")
_HEAD = re.compile(r"^(?P<hashes>#{2,3}) (?P<text>.+?)\s*$")
_DATE_TOKEN = re.compile(r"^(<date>|\d{4}-\d{2}-\d{2}|\d{6}|\d{2}\.\d{2}\.\d{4}|YYYY-MM-DD|DDMMYY|GGAAYY|YYMMDD|DD\.MM\.YYYY|\d{4}-Q\d)$")
_FORMAT_WORDS = {"YYYY-MM-DD": "YYYY-MM-DD", "DDMMYY": "DDMMYY", "GGAAYY": "DDMMYY", "YYMMDD": "YYMMDD", "DD.MM.YYYY": "DD.MM.YYYY"}
_COLON_HEAD = re.compile(r"^(?P<date>\d{4}-\d{2}-\d{2}|\d{6}) (?P<id>[^:]{1,60}): (?P<summary>.+)$")


def load_profile_module():
    spec = importlib.util.spec_from_file_location("am_profile", PROFILE_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = load_profile_module()


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


# ---- format detection -------------------------------------------------------------------------------------
def parse_entries(text):
    """[{level, heading, line, pending, fields: [(label, rest)], style}] for every ## / ### heading."""
    out, in_pending, cur = [], False, None
    lines = text.splitlines()
    for i, raw in enumerate(lines, 1):
        line = raw[2:] if raw.startswith("> ") else (raw[1:] if raw == ">" else raw)
        m = _HEAD.match(line)
        if m:
            level, head = len(m.group("hashes")), m.group("text")
            if level == 2:
                in_pending = head.strip().lower() == "pending review"
                if in_pending:
                    cur = None
                    continue
            cur = {"level": level, "heading": head, "line": i, "pending": in_pending and level == 3, "fields": [], "bold": None}
            out.append(cur)
            continue
        if cur is None or cur.get("closed"):
            continue
        if not line.strip():
            cur["closed"] = bool(cur["fields"])  # an entry's fields are one contiguous list
            continue
        fb = _FIELD_BOLD.match(line)
        fp = None if fb else _FIELD_PLAIN.match(line)
        f = fb or fp
        if f:
            cur["fields"].append((f.group("label").strip(), f.group("rest").strip()))
            if cur["bold"] is None:
                cur["bold"] = bool(fb)
    return out


def heading_style(head):
    """("dated-dot", date, slug) | ("dated-colon", date, id) | ("title", None, head)."""
    if SEP in head:
        d, s = head.split(SEP, 1)
        if _DATE_TOKEN.match(d.strip()) and s.strip():
            return "dated-dot", d.strip(), s.strip()
    m = _COLON_HEAD.match(head)
    if m:
        return "dated-colon", m.group("date"), m.group("id")
    return "title", None, head


def _role(label):
    low = label.lower().strip()
    if low.startswith("→") or "target" in low or "hedef" in low:
        return "target"
    for role, words in SYNONYMS.items():
        if low in words:
            return role
    return None


def _lang_labels(lang):
    return dict(LABELS.get((lang or "en").split("-")[0], LABELS["en"]))


def detect(text, lang="en", fallback_date=None):
    """Format of a queue or schema text, or None when it has no usable entry."""
    entries = parse_entries(text or "")
    pend = [e for e in entries if e["pending"]]
    pool = pend or [e for e in entries if e["fields"]]
    if not pool:
        return None
    styles = [heading_style(e["heading"]) for e in pool]
    counts = {}
    for s in styles:
        counts[s[0]] = counts.get(s[0], 0) + 1
    style = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    words = [s[1] for s in styles if s[1] and s[1] in _FORMAT_WORDS]
    stamps = [s[1] for s in styles if s[1] and s[1] not in _FORMAT_WORDS]
    date_format = _FORMAT_WORDS[words[0]] if words else None
    if not date_format and stamps:
        date_format = P.detect_date_format(stamps)
    if not date_format and any(heading_style(e["heading"])[1] for e in entries):
        stamps = [heading_style(e["heading"])[1] for e in entries if heading_style(e["heading"])[1]]
        date_format = P.detect_date_format(stamps)
    ambiguous = False
    if not date_format and stamps and all(re.match(r"^\d{6}$", x) for x in stamps if x not in _FORMAT_WORDS):
        # six digits valid both ways: the hint decides (isolated_dirs[].date_format, then locale.date_format); never guessed
        if fallback_date in ("DDMMYY", "YYMMDD"):
            date_format = fallback_date
        else:
            ambiguous = True
    tmpl = max(pool, key=lambda e: len(e["fields"]))
    labels, fields = _lang_labels(lang), [f[0] for f in tmpl["fields"]]
    seen = set()
    for pos, label in enumerate(fields):
        role = _role(label)
        if role is None and pos < 3 and not any(_role(x) for x in fields):
            role = ("rule", "why", "when")[pos]
        if role and role not in seen:
            labels[role] = label
            seen.add(role)
    target_example = None
    for e in pool:
        for label, rest in e["fields"]:
            if _role(label) == "target":
                b = e["bold"] if e["bold"] is not None else True
                target_example = ("- **%s:** %s" % (label, rest)) if b else ("- %s: %s" % (label, rest))
                break
        if target_example:
            break
    level = pend[0]["level"] if pend else 3
    return {"heading_level": level, "heading_style": style, "date_format": date_format or fallback_date,
            "field_style": "bold" if tmpl["bold"] in (True, None) else "plain", "fields": fields, "labels": labels,
            "has_target": "target" in seen, "target_example": target_example, "date_ambiguous": ambiguous,
            "heading_example": "#" * level + " " + pool[0]["heading"]}


def format_for(queue, lang, fallback_date, schema_file=None):
    """The queue's own format, then the schema file, then the packaged schema; with the source named."""
    for src, path in (("queue", queue), ("schema", schema_file), ("packaged", PACKAGED_SCHEMA)):
        if not path:
            continue
        t = _read(path)
        if t is None:
            continue
        f = detect(t, lang, fallback_date)
        if f:
            f["source"], f["source_path"] = src, path
            if src != "queue" and f["date_format"] not in _FORMAT_WORDS.values():
                f["date_format"] = fallback_date
            return f
    labels = _lang_labels(lang)
    return {"heading_level": 3, "heading_style": "dated-dot", "date_format": fallback_date, "field_style": "bold",
            "fields": [labels["rule"], labels["why"], labels["when"], labels["target"]], "labels": labels,
            "has_target": True, "target_example": None, "heading_example": None, "source": "builtin", "source_path": None}


def heading_for(fmt, date_text, slug):
    lvl = "#" * int(fmt.get("heading_level") or 3)
    if fmt["heading_style"] == "dated-dot":
        return "%s %s%s%s" % (lvl, date_text, SEP, slug)
    if fmt["heading_style"] == "dated-colon":
        return "%s %s %s: <one-line summary>" % (lvl, date_text, slug)
    return "%s <pattern title>" % lvl


# ---- anchor and verify ------------------------------------------------------------------------------------
def anchor(text):
    lines = (text or "").splitlines()
    idx = next((i for i, l in enumerate(lines) if l.strip() == PENDING), None)
    if idx is None:
        return {"mode": "add-section", "anchor": None, "line": None, "unique": None,
                "instruction": "append '%s' and then the entry at the end of the file" % PENDING}
    for j in range(idx + 1, len(lines)):
        if lines[j].startswith("## "):
            n = sum(1 for l in lines if l == lines[j])
            ctx = lines[j] if n == 1 else "\n".join(lines[j:j + 2])
            return {"mode": "before-anchor", "anchor": lines[j], "line": j + 1, "unique": n == 1, "old_string": ctx,
                    "instruction": "Edit: old_string = the anchor, new_string = entry + blank line + the anchor"}
    return {"mode": "append-end", "anchor": None, "line": len(lines) + 1, "unique": None,
            "instruction": "append the entry at the end of the file (Pending Review is the last section)"}


def count_heading(text, heading=None, date=None, slug=None):
    lines = (text or "").splitlines()
    if heading is not None:
        return sum(1 for l in lines if l.rstrip() == heading.rstrip())
    rx = re.compile(r"^#{2,3} " + re.escape(date) + re.escape(SEP) + re.escape(slug) + r"\s*$")
    return sum(1 for l in lines if rx.match(l))


# ---- hashing ------------------------------------------------------------------------------------------------
def normalize(text):
    return re.sub(r"\s+", " ", str(text).strip().lower())


def text_hash(text):
    return hashlib.sha1(normalize(text).encode("utf-8")).hexdigest()


# ---- resolve ------------------------------------------------------------------------------------------------
def _isolated_item(cwd, prof, state):
    """(matching isolated_dirs item or {}, the isolated dir) for cwd, or (None, None). Item paths are already
    expanded by profile.load."""
    for d in state.get("dirs") or []:
        if P.under_any(cwd, [d]):
            for it in prof.get("isolated_dirs") or []:
                p = it.get("path") if isinstance(it, dict) else None
                if isinstance(p, str) and p.strip() and P.under_any(d, [p]) and P.under_any(p, [d]):
                    return it, d
            return {}, d
    return None, None


def resolve(cwd=None, date=None, env=None):
    e = os.environ if env is None else env
    cwd = os.path.abspath(cwd or os.getcwd())
    prof = P.load(e)
    state = P.isolation_state(e)
    lang = (prof.get("locale") or {}).get("lang") or "en"
    out = {"cwd": cwd, "queue": None, "rejected": None, "isolated": False, "isolated_dir": None, "reason": None,
           "lang": lang, "promote_command": (prof.get("learning") or {}).get("promote_command") or "/z2o-commands:learning-review",
           "no_em_dash": bool((prof.get("locale") or {}).get("no_em_dash")), "profile": prof["_meta"]["exists"]}
    if state.get("error"):
        out["reason"] = "isolation-error: " + str(state["error"])
        return out, 5
    item, idir = _isolated_item(cwd, prof, state)
    env_q = P._expand(e.get("LESSON_QUEUE"), e) if e.get("LESSON_QUEUE") else None
    date_fmt = (prof.get("locale") or {}).get("date_format") or "YYYY-MM-DD"
    queue, label = None, None
    if idir:
        out["isolated"], out["isolated_dir"] = True, idir
        if item and item.get("date_format"):
            date_fmt = item["date_format"]
        label = item.get("target_label") if item else None
        cand = env_q or (item.get("lessons") if item else None)
        if not cand:
            out["reason"] = "isolated-no-queue: this directory has no lesson queue of its own (isolated_dirs[].lessons)"
            return out, 5
        if not P.under_any(cand, [idir]):
            out["reason"] = "cross-write refused: the queue of an isolated directory must sit inside it"
            return out, 5
        queue = cand
    else:
        cand = env_q or (prof.get("queues") or {}).get("lessons")
        if not cand:
            local = os.path.join(cwd, "tasks", "lessons.md")
            cand = local if os.path.isfile(local) else None
        if not cand:
            out["reason"] = "no-queue"
            return out, 5
        if P.is_isolated(cand, state):
            out["reason"] = "cross-write refused: the queue sits inside an isolated directory"
            return out, 5
        queue = cand
    queue = os.path.abspath(queue)
    rej = e.get("LESSON_REJECTED") or (None if idir else (prof.get("queues") or {}).get("lessons_rejected"))
    rej = os.path.abspath(P._expand(rej, e)) if rej else os.path.join(os.path.dirname(queue), "lessons-rejected.jsonl")
    schema = (prof.get("queues") or {}).get("lesson_schema") if not idir else None
    fmt = format_for(queue, lang, date_fmt, schema)
    if label:
        fmt["labels"]["target"] = label
    d = datetime.date.fromisoformat(date) if date else datetime.date.today()
    today = P.format_date(d, fmt["date_format"])
    text = _read(queue)
    out.update(queue=queue, rejected=rej, exists=text is not None, schema_file=schema if schema and os.path.isfile(schema) else PACKAGED_SCHEMA,
               format=fmt, date=d.isoformat(), today=today, heading=heading_for(fmt, today, "<kebab-slug>"),
               has_pending_section=bool(text and any(l.strip() == PENDING for l in text.splitlines())))
    if fmt.get("date_ambiguous"):
        out["warning"] = ("the queue's six-digit dates read both as DDMMYY and YYMMDD: set locale.date_format (or "
                          "isolated_dirs[].date_format) to DDMMYY or YYMMDD, or ask the user which one the file uses")
    if text is None:
        out["reason"] = "queue file does not exist: ask the user before creating it"
        return out, 5
    return out, 0


def check_text(text, cwd=None, env=None):
    """Names that must not appear in an entry for this queue: other organizations and other isolated dirs."""
    e = os.environ if env is None else env
    cwd = os.path.abspath(cwd or os.getcwd())
    prof = P.load(e)
    state = P.isolation_state(e)
    if state.get("error"):
        return ["isolation-error"]
    _item, idir = _isolated_item(cwd, prof, state)
    hits = []
    if idir:
        low = P._norm(text)
        for b in prof.get("brands") or []:
            own = b.get("isolated_dir")
            if own and P.under_any(own, [idir]):
                continue
            for n in [b.get("name")] + list(b.get("aliases") or []):
                if n and re.search(r"(?<![\w])" + re.escape(P._norm(n)) + r"(?![\w])", low):
                    hits.append(n)
        others = [d for d in state.get("dirs") or [] if d != idir]
        hs = sorted({P.name_hash(os.path.basename(d.rstrip(os.sep))) for d in others})
        if P.name_hit(text, hs):
            hits.append("another isolated directory")
    elif P.name_hit(text, state.get("name_hashes") or []):
        hits.append("an isolated directory")
    return hits


def rejected_has(text, cwd=None, env=None):
    res, _rc = resolve(cwd, None, env)
    path = res.get("rejected")
    h = text_hash(text)
    if not path or not os.path.isfile(path):
        return False, h, path
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                if json.loads(line).get("hash") == h:
                    return True, h, path
            except (ValueError, AttributeError):
                continue
    return False, h, path


# ---- CLI --------------------------------------------------------------------------------------------------
def _print(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def selftest():
    import tempfile
    t = ("# Lessons\n\n## 2026-01-02 · old-rule\n- **Rule:** a\n- **Why:** b\n- **When to apply:** c\n\n"
         "## Pending Review\n\n### 2026-02-03 · new-rule\n- **Rule:** x\n- **Why:** y\n- **When to apply:** z\n"
         "- **→ Suggested target:** rule a.md\n\n## 2026-03-04 · later\n- **Rule:** q\n")
    f = detect(t)
    assert f["heading_style"] == "dated-dot" and f["date_format"] == "YYYY-MM-DD", f
    assert f["labels"]["target"] == "→ Suggested target", f
    a = anchor(t)
    assert a["mode"] == "before-anchor" and a["anchor"].startswith("## 2026-03-04"), a
    assert count_heading(t, date="2026-02-03", slug="new-rule") == 1
    assert text_hash("A  b\n") == text_hash("a b")
    with tempfile.TemporaryDirectory() as d:
        q = os.path.join(d, "lessons.md")
        with open(q, "w", encoding="utf-8") as fh:
            fh.write(t)
        env = {"HOME": d, "LESSON_QUEUE": q, "AM_PROFILE": os.path.join(d, "none.json")}
        res, rc = resolve(d, "2026-04-05", env)
        assert rc == 0 and res["today"] == "2026-04-05", res
    print("selftest ok")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    r = sub.add_parser("resolve"); r.add_argument("--cwd"); r.add_argument("--date")
    d = sub.add_parser("detect-format"); d.add_argument("--queue", required=True); d.add_argument("--lang", default=None)
    a = sub.add_parser("anchor"); a.add_argument("--queue", required=True)
    v = sub.add_parser("verify"); v.add_argument("--queue", required=True); v.add_argument("--heading")
    v.add_argument("--date"); v.add_argument("--slug")
    h = sub.add_parser("hash"); h.add_argument("--text", required=True)
    c = sub.add_parser("check-rejected"); c.add_argument("--text", required=True); c.add_argument("--cwd")
    t = sub.add_parser("check-text"); t.add_argument("--text", required=True); t.add_argument("--cwd")
    sub.add_parser("selftest")
    ns = ap.parse_args(argv)
    try:
        if ns.cmd == "resolve":
            if ns.date and not re.match(r"^\d{4}-\d{2}-\d{2}$", ns.date):
                print("--date must be YYYY-MM-DD", file=sys.stderr)
                return 2
            res, rc = resolve(ns.cwd, ns.date)
            _print(res)
            return rc
        if ns.cmd == "detect-format":
            lang = ns.lang or (P.load().get("locale") or {}).get("lang") or "en"
            _print(detect(_read(ns.queue) or "", lang) or {"source": None, "reason": "no entry with fields"})
            return 0
        if ns.cmd == "anchor":
            t_ = _read(ns.queue)
            if t_ is None:
                _print({"mode": None, "reason": "queue file does not exist"})
                return 5
            _print(anchor(t_))
            return 0
        if ns.cmd == "verify":
            if not ns.heading and not (ns.date and ns.slug):
                print("verify needs --heading or --date and --slug", file=sys.stderr)
                return 2
            n = count_heading(_read(ns.queue) or "", ns.heading, ns.date, ns.slug)
            _print({"count": n, "ok": n == 1})
            return 0 if n == 1 else 1
        if ns.cmd == "hash":
            _print({"hash": text_hash(ns.text), "normalized": normalize(ns.text)})
            return 0
        if ns.cmd == "check-rejected":
            hit, hsh, path = rejected_has(ns.text, ns.cwd)
            _print({"rejected": hit, "hash": hsh, "list": path})
            return 3 if hit else 0
        if ns.cmd == "check-text":
            hits = check_text(ns.text, ns.cwd)
            _print({"hits": hits})
            return 3 if hits else 0
        if ns.cmd == "selftest":
            return selftest()
        ap.print_help()
        return 2
    except Exception as exc:  # report, never a traceback in the skill's context
        print("queue_tool: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
