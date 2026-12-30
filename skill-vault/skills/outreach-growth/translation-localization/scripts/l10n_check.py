#!/usr/bin/env python3
"""l10n_check.py - read-only checks for translation and localization work.

Subcommands
  keys   Compare a source locale file with target locale files (JSON; YAML when PyYAML is
         installed). Reports missing, extra, empty, type-mismatched and possibly untranslated keys,
         placeholder and tag mismatches, plural categories, source changes since a baseline, glossary
         and do-not-translate terms, length expansion. Prints a worklist for translation.
  pair   Compare a source document with its translation (Markdown or plain text): heading
         sequence, byte-identical code blocks, table shapes, list item counts, link targets, inline
         code, placeholders and tags, e-mail addresses, numbers, glossary and do-not-translate terms.
  brief  Change-based update of an existing translation pair. Given the source as it was when the
         translation was last confirmed, the current source and the current translation, maps the
         change at the narrowest granularity that aligns (code-only, units, sections, document) and
         prints each changed unit with its three versions. --apply-mechanical writes the updated
         translation when the change is confined to code blocks.

Severity: ERROR (blocks), WARN (review), INFO. Exit codes: 0 no ERROR, 1 at least one ERROR,
2 usage or I/O error. Only `brief --apply-mechanical --out PATH` writes a file.

Glossary file (CSV with header): source,target,dnt,note   dnt = yes|true|1 for do-not-translate.

Examples
  python3 l10n_check.py keys --source locales/en.json --target locales/tr.json --target-locale tr
  python3 l10n_check.py keys --source en.json --target de.json --baseline en.old.json --json
  python3 l10n_check.py pair --source guide.md --target guide.tr.md --glossary glossary.csv
  python3 l10n_check.py brief --confirmed old.md --current guide.md --counterpart guide.tr.md
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

# CLDR cardinal plural categories (CLDR 48, read from Intl.PluralRules). "other" is always required.
PLURALS = {
    "ar": ["zero", "one", "two", "few", "many", "other"], "bg": ["one", "other"], "ca": ["one", "many", "other"],
    "cs": ["one", "few", "many", "other"], "da": ["one", "other"], "de": ["one", "other"], "el": ["one", "other"],
    "en": ["one", "other"], "es": ["one", "many", "other"], "et": ["one", "other"], "fa": ["one", "other"],
    "fi": ["one", "other"], "fr": ["one", "many", "other"], "he": ["one", "two", "other"], "hi": ["one", "other"],
    "hr": ["one", "few", "other"], "hu": ["one", "other"], "id": ["other"], "it": ["one", "many", "other"],
    "ja": ["other"], "ko": ["other"], "lt": ["one", "few", "many", "other"], "lv": ["zero", "one", "other"],
    "ms": ["other"], "nb": ["one", "other"], "nl": ["one", "other"], "pl": ["one", "few", "many", "other"],
    "pt": ["one", "many", "other"], "ro": ["one", "few", "other"], "ru": ["one", "few", "many", "other"],
    "sk": ["one", "few", "many", "other"], "sl": ["one", "two", "few", "other"], "sr": ["one", "few", "other"],
    "sv": ["one", "other"], "th": ["other"], "tr": ["one", "other"], "uk": ["one", "few", "many", "other"],
    "vi": ["other"], "zh": ["other"],
}
PLURAL_SUFFIXES = ("zero", "one", "two", "few", "many", "other")
PLURAL_KEY_RE = re.compile(r"^(?P<base>.+?)(?:_|\.)(?P<cat>zero|one|two|few|many|other)$")

PLACEHOLDER_RES = [
    re.compile(r"\{\{\s*[-\w.]+\s*\}\}"),                       # {{name}} mustache, i18next
    re.compile(r"\$\{[\w.]+\}"),                                # ${name}
    re.compile(r"%\{[\w.]+\}"),                                 # %{name} ruby
    re.compile(r"%\([\w]+\)[sdifr]"),                           # %(name)s python
    re.compile(r"%(?:\d+\$)?[-+0#]*\d*(?:\.\d+)?(?:l|ll|h)?[sdifuxXeEgGc@]"),  # printf, %1$s, %@ (no space flag: "50% discount")
    re.compile(r"\{\s*\w+\s*,\s*(?:plural|select|selectordinal|number|date|time)\b"),  # ICU argument head
    re.compile(r"(?<!\{)\{\s*[\w.]+\s*\}(?!\})"),               # {name} {0}
    re.compile(r"</?\d+>|<\d+/>"),                              # <0>...</0> indexed tags
    re.compile(r"</?[a-zA-Z][\w-]*(?:\s[^<>]*)?/?>"),           # HTML or XML tags
]
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")
HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+\S")
LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+")
TABLE_RE = re.compile(r"^\s*\|")
HR_RE = re.compile(r"^\s{0,3}([-*_])(?:\s*\1){2,}\s*$")
DEF_RE = re.compile(r"^\s{0,3}\[[^\]\n]+\]:\s")
INLINE_CODE_RE = re.compile(r"(`+)((?:(?!\1).)+?)\1")
LINK_TARGET_RE = re.compile(r"\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
BARE_URL_RE = re.compile(r"(?<![(<\w])https?://[^\s)>\]]+")
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
IMAGE_RE = re.compile(r"!\[[^\]\n]*\]\(")
DIGITS_RE = re.compile(r"\d+")
TR_SUFFIX_RE = re.compile(r"(\{\{?\s*[\w.]+\s*\}?\}|%(?:\d+\$)?[sd@]|%\{[\w.]+\}|\$\{[\w.]+\})['’][a-zçğıöşü]+")

SEV_ORDER = {"ERROR": 0, "WARN": 1, "INFO": 2}


class UsageError(Exception):
    pass


def add(findings, sev, check, where, message, **extra):
    item = {"severity": sev, "check": check, "where": where, "message": message}
    item.update(extra)
    findings.append(item)


# ---------------------------------------------------------------- shared helpers


def placeholders(text: str) -> Counter:
    found = Counter()
    spans = []
    for rx in PLACEHOLDER_RES:
        for m in rx.finditer(text):
            if any(m.start() < e and m.end() > s for s, e in spans):
                continue
            spans.append((m.start(), m.end()))
            token = re.sub(r"\s+", "", m.group(0))
            if token.startswith("<") and not re.match(r"</?\d", token):
                token = re.sub(r"^(</?[a-zA-Z][\w-]*).*?(/?>)$", r"\1\2", token)  # keep tag name only
            found[token] += 1
    return found


def counter_diff(src: Counter, tgt: Counter):
    missing = src - tgt
    extra = tgt - src
    return sorted(missing.elements()), sorted(extra.elements())


def load_glossary(path):
    if not path:
        return []
    rows = []
    with open(path, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            src = (row.get("source") or "").strip()
            if not src:
                continue
            rows.append({
                "source": src,
                "target": (row.get("target") or "").strip(),
                "dnt": (row.get("dnt") or "").strip().lower() in ("yes", "true", "1", "y", "x"),
            })
    return rows


def term_count(text: str, term: str, case_sensitive: bool) -> int:
    flags = 0 if case_sensitive else re.IGNORECASE
    return len(re.findall(r"(?<!\w)" + re.escape(term), text, flags))


def glossary_findings(src_text, tgt_text, glossary, where, findings):
    for row in glossary:
        n_src = term_count(src_text, row["source"], False)
        if not n_src:
            continue
        if row["dnt"]:
            n_tgt = term_count(tgt_text, row["source"], True)
            if n_tgt < n_src:
                add(findings, "ERROR", "dnt", where,
                    f"do-not-translate term '{row['source']}' appears {n_src}x in source, {n_tgt}x verbatim in target")
        elif row["target"]:
            # prefix match lets agglutinative languages add suffixes to the glossary term
            if term_count(tgt_text, row["target"], False) == 0:
                add(findings, "WARN", "glossary", where,
                    f"source term '{row['source']}' present but glossary rendering '{row['target']}' not found in target")


def locale_base(tag):
    if not tag:
        return None
    tag = tag.replace("_", "-")
    if tag in PLURALS:
        return tag
    return tag.split("-")[0].lower()


# ---------------------------------------------------------------- keys


def load_locale(path: str):
    p = Path(path)
    if not p.is_file():
        raise UsageError(f"not a file: {path}")
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() in (".yaml", ".yml"):
        try:
            import yaml  # type: ignore
        except ImportError as exc:
            raise UsageError("YAML locale files need PyYAML (pip install pyyaml); JSON works without it") from exc
        return yaml.safe_load(text), []
    duplicates = []

    def hook(pairs):
        seen = {}
        for k, v in pairs:
            if k in seen:
                duplicates.append(k)
            seen[k] = v
        return seen
    try:
        return json.loads(text, object_pairs_hook=hook), duplicates
    except json.JSONDecodeError as exc:
        raise UsageError(f"{path}: invalid JSON: {exc}") from exc


LOCALE_KEY_RE = re.compile(r"^[a-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})*$")


def unwrap(data):
    if isinstance(data, dict) and len(data) == 1:
        (k, v), = data.items()
        base = re.split(r"[-_]", str(k))[0].lower()
        if LOCALE_KEY_RE.match(str(k)) and isinstance(v, dict) and (base in PLURALS or len(base) == 2):
            return v, k
    return data, None


def flatten(data, prefix=""):
    out = {}
    if isinstance(data, dict):
        for k, v in data.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, (dict, list)) and v:
                out.update(flatten(v, key))
            else:
                out[key] = v
    elif isinstance(data, list):
        for i, v in enumerate(data):
            key = f"{prefix}[{i}]"
            if isinstance(v, (dict, list)) and v:
                out.update(flatten(v, key))
            else:
                out[key] = v
    else:
        out[prefix] = data
    return out


def looks_untranslatable(value: str, glossary) -> bool:
    stripped = value.strip()
    if len(stripped) < 4 or not re.search(r"[A-Za-zÀ-ɏ]", stripped):
        return True
    if re.fullmatch(r"[A-Z0-9_\-+./ ]+", stripped):  # acronyms, codes
        return True
    if re.fullmatch(r"https?://\S+|[\w.+-]+@[\w.-]+", stripped):
        return True
    dnt = {row["source"].lower() for row in glossary if row["dnt"]}
    return stripped.lower() in dnt


def cmd_keys(args) -> dict:
    glossary = load_glossary(args.glossary)
    src_raw, src_dups = load_locale(args.source)
    src_data, src_root = unwrap(src_raw)
    src = flatten(src_data)
    base = {}
    if args.baseline:
        base_raw, _ = load_locale(args.baseline)
        base = flatten(unwrap(base_raw)[0])
    findings, worklist = [], []
    for k in src_dups:
        add(findings, "WARN", "duplicate", f"{args.source}:{k}", "duplicate key in source; the last value wins")

    for target_path in args.target:
        tgt_raw, tgt_dups = load_locale(target_path)
        tgt_data, tgt_root = unwrap(tgt_raw)
        tgt = flatten(tgt_data)
        loc = locale_base(args.target_locale or tgt_root)
        for k in tgt_dups:
            add(findings, "WARN", "duplicate", f"{target_path}:{k}", "duplicate key in target; the last value wins")

        def work(key, reason):
            worklist.append({"target": target_path, "key": key, "reason": reason,
                             "source": src.get(key), "current": tgt.get(key)})

        for key, sval in src.items():
            where = f"{target_path}:{key}"
            if key not in tgt:
                pm = PLURAL_KEY_RE.match(key)
                if pm and loc in PLURALS and pm.group("cat") not in PLURALS[loc]:
                    continue  # category never selected in this locale (e.g. _one in ja)
                if sval not in ("", None):
                    add(findings, "ERROR", "missing", where, "key missing in target")
                    work(key, "missing")
                continue
            tval = tgt[key]
            if type(sval) is not type(tval) and not (sval is None or tval is None):
                add(findings, "ERROR", "type", where, f"type differs: source {type(sval).__name__}, target {type(tval).__name__}")
                continue
            if not isinstance(sval, str):
                continue
            if sval.strip() and not (tval or "").strip():
                add(findings, "ERROR", "empty", where, "target value is empty")
                work(key, "empty")
                continue
            if tval == sval and not looks_untranslatable(sval, glossary):
                add(findings, "WARN", "identical", where, "target equals source; untranslated or intentionally kept?")
                work(key, "identical to source")
            missing, extra = counter_diff(placeholders(sval), placeholders(tval))
            if missing or extra:
                add(findings, "ERROR", "placeholder", where,
                    f"placeholder or tag mismatch; missing {missing or '-'}, extra {extra or '-'}")
                work(key, "placeholder mismatch")
            if re.search(r"\{\s*\w+\s*,\s*(?:plural|select|selectordinal)\b", sval) and not re.search(r"\bother\s*\{", tval):
                add(findings, "ERROR", "plural", where, "ICU plural or select message without an 'other' branch")
            if args.baseline and key in base and base[key] != sval:
                add(findings, "WARN", "source-changed", where, "source text changed since baseline; review this translation")
                work(key, "source changed")
            if args.max_expansion and len(sval) >= 4 and len(tval) > args.max_expansion * len(sval):
                add(findings, "WARN", "length", where,
                    f"target is {len(tval) / len(sval):.1f}x the source length (limit {args.max_expansion}x)")
            if loc == "tr":
                for m in TR_SUFFIX_RE.finditer(tval):
                    add(findings, "WARN", "tr-suffix", where,
                        f"suffix '{m.group(0)}' attached to a runtime value; vowel harmony depends on the value, rephrase")
            glossary_findings(sval, tval, glossary, where, findings)

        for key in tgt:
            if key not in src and not PLURAL_KEY_RE.match(key):
                add(findings, "WARN", "extra", f"{target_path}:{key}", "key not in source (orphan)")

        # plural groups (i18next suffix style key_one/key_other, or nested key.one/key.other)
        groups = {}
        for key in set(src) | set(tgt):
            m = PLURAL_KEY_RE.match(key)
            if m:
                groups.setdefault(m.group("base"), set())
        for base_key in sorted(groups):
            src_cats = {c for c in PLURAL_SUFFIXES if f"{base_key}_{c}" in src or f"{base_key}.{c}" in src}
            tgt_cats = {c for c in PLURAL_SUFFIXES if f"{base_key}_{c}" in tgt or f"{base_key}.{c}" in tgt}
            if not src_cats:
                continue
            where = f"{target_path}:{base_key}"
            if "other" not in tgt_cats:
                add(findings, "ERROR", "plural", where, f"plural group lacks 'other' (has {sorted(tgt_cats) or 'none'})")
                work(base_key, "plural other missing")
            if loc in PLURALS:
                need = set(PLURALS[loc])
                lacking = sorted(need - tgt_cats, key=PLURAL_SUFFIXES.index)
                surplus = sorted(tgt_cats - need, key=PLURAL_SUFFIXES.index)
                if lacking:
                    add(findings, "WARN", "plural", where, f"locale '{loc}' uses {PLURALS[loc]}; missing {lacking}")
                if surplus:
                    add(findings, "INFO", "plural", where, f"categories {surplus} are never selected in '{loc}'")
            elif loc:
                add(findings, "INFO", "plural", where, f"no plural table for '{loc}'; check its CLDR categories")
    return {"mode": "keys", "source": args.source, "targets": args.target, "findings": findings, "worklist": worklist}


# ---------------------------------------------------------------- markdown structure


def split_blocks(text: str):
    """Units in document order: (kind, start_line, end_line, text). Line numbers are 1-based."""
    lines = text.splitlines()
    units = []
    i = 0
    n = len(lines)

    def emit(kind, start, end):
        units.append((kind, start + 1, end + 1, "\n".join(lines[start:end + 1])))

    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        m = FENCE_RE.match(line)
        if m:
            fence = m.group(1)
            j = i + 1
            while j < n:
                c = FENCE_RE.match(lines[j])
                if c and c.group(1)[0] == fence[0] and len(c.group(1)) >= len(fence) and not c.group(2).strip():
                    break
                j += 1
            emit("code", i, min(j, n - 1))
            i = j + 1
            continue
        h = HEADING_RE.match(line)
        if h:
            emit(f"heading:{len(h.group(1))}", i, i)
            i += 1
            continue
        if HR_RE.match(line):
            emit("hr", i, i)
            i += 1
            continue
        if TABLE_RE.match(line):
            emit("table-row", i, i)
            i += 1
            continue
        if DEF_RE.match(line):
            emit("definition", i, i)
            i += 1
            continue
        lm = LIST_RE.match(line)
        if lm:
            kind = "ordered-item" if lm.group(2)[0].isdigit() else "bullet-item"
            j = i + 1
            while j < n and lines[j].strip() and not LIST_RE.match(lines[j]) and not FENCE_RE.match(lines[j]) \
                    and not HEADING_RE.match(lines[j]):
                j += 1  # continuation lines of the same item
            emit(kind, i, j - 1)
            i = j
            continue
        if line.lstrip().startswith(">"):
            j = i
            while j < n and lines[j].lstrip().startswith(">"):
                j += 1
            emit("blockquote", i, j - 1)
            i = j
            continue
        j = i + 1
        while j < n and lines[j].strip() and not (FENCE_RE.match(lines[j]) or HEADING_RE.match(lines[j]) or
                                                  LIST_RE.match(lines[j]) or TABLE_RE.match(lines[j]) or HR_RE.match(lines[j])):
            j += 1
        emit("paragraph", i, j - 1)
        i = j
    return units


def split_sections(text: str):
    lines = text.splitlines()
    starts = []
    in_code = False
    fence = ""
    for i, line in enumerate(lines):
        m = FENCE_RE.match(line)
        if m:
            if not in_code:
                in_code, fence = True, m.group(1)
            elif m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                in_code = False
            continue
        if not in_code:
            h = HEADING_RE.match(line)
            if h:
                starts.append((i, len(h.group(1))))
    sections = []
    first = starts[0][0] if starts else len(lines)
    if any(l.strip() for l in lines[:first]):
        sections.append(("preamble", 1, first, "\n".join(lines[:first])))
    for idx, (start, depth) in enumerate(starts):
        end = starts[idx + 1][0] if idx + 1 < len(starts) else len(lines)
        sections.append((f"section:{depth}", start + 1, end, "\n".join(lines[start:end])))
    return sections


def prose_only(text: str) -> str:
    """Text with fenced code removed and inline code masked."""
    out = []
    for kind, _, _, body in split_blocks(text):
        if kind == "code":
            continue
        out.append(INLINE_CODE_RE.sub(" ", body))
    return "\n".join(out)


def strip_frontmatter(text: str):
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() in ("---", "..."):
                keys = [re.match(r"^([\w-]+)\s*:", l).group(1) for l in lines[1:i] if re.match(r"^([\w-]+)\s*:", l)]
                return "\n".join(lines[i + 1:]), keys
    return text, None


def cmd_pair(args) -> dict:
    glossary = load_glossary(args.glossary)
    try:
        src_text = Path(args.source).read_text(encoding="utf-8")
        tgt_text = Path(args.target).read_text(encoding="utf-8")
    except OSError as exc:
        raise UsageError(str(exc)) from exc
    findings = []
    src_body, src_fm = strip_frontmatter(src_text)
    tgt_body, tgt_fm = strip_frontmatter(tgt_text)
    if src_fm is not None or tgt_fm is not None:
        if (src_fm or []) != (tgt_fm or []):
            add(findings, "ERROR", "frontmatter", args.target, f"front matter keys differ: {src_fm} vs {tgt_fm}")

    su, tu = split_blocks(src_body), split_blocks(tgt_body)
    s_head = [k for k, *_ in su if k.startswith("heading")]
    t_head = [k for k, *_ in tu if k.startswith("heading")]
    if s_head != t_head:
        add(findings, "ERROR", "headings", args.target, f"heading sequence differs: {len(s_head)} vs {len(t_head)} headings",
            source=[k.split(':')[1] for k in s_head], target=[k.split(':')[1] for k in t_head])
    s_code = [b for k, _, _, b in su if k == "code"]
    t_code = [b for k, _, _, b in tu if k == "code"]
    if len(s_code) != len(t_code):
        add(findings, "ERROR", "code", args.target, f"code block count differs: {len(s_code)} vs {len(t_code)}")
    else:
        for idx, (a, b) in enumerate(zip(s_code, t_code)):
            if a != b:
                add(findings, "ERROR", "code", args.target, f"code block {idx + 1} is not byte-identical to the source")

    def table_shapes(units):
        shapes, rows = [], []
        prev_end = None
        for kind, start, end, body in units:
            if kind == "table-row":
                if prev_end is not None and start == prev_end + 1 and rows:
                    rows.append(body)
                else:
                    if rows:
                        shapes.append(rows)
                    rows = [body]
                prev_end = end
            else:
                if rows:
                    shapes.append(rows)
                    rows = []
                prev_end = None
        if rows:
            shapes.append(rows)
        return [(len(t), max(r.strip().strip("|").count("|") + 1 for r in t)) for t in shapes]
    s_tab, t_tab = table_shapes(su), table_shapes(tu)
    if s_tab != t_tab:
        add(findings, "ERROR", "tables", args.target, f"table shapes (rows, columns) differ: {s_tab} vs {t_tab}")
    for kind in ("bullet-item", "ordered-item"):
        a = sum(1 for k, *_ in su if k == kind)
        b = sum(1 for k, *_ in tu if k == kind)
        if a != b:
            add(findings, "WARN", "lists", args.target, f"{kind} count differs: {a} vs {b}")
    a, b = len(IMAGE_RE.findall(src_body)), len(IMAGE_RE.findall(tgt_body))
    if a != b:
        add(findings, "WARN", "images", args.target, f"image count differs: {a} vs {b}")

    sp, tp = prose_only(src_body), prose_only(tgt_body)
    s_links = Counter(LINK_TARGET_RE.findall(sp) + BARE_URL_RE.findall(sp))
    t_links = Counter(LINK_TARGET_RE.findall(tp) + BARE_URL_RE.findall(tp))
    missing, extra = counter_diff(s_links, t_links)
    if missing or extra:
        sev = "ERROR" if sum(s_links.values()) != sum(t_links.values()) else "WARN"
        add(findings, sev, "links", args.target,
            f"link targets differ; missing {missing or '-'}, extra {extra or '-'} (list intentional locale-specific targets in the delivery notes)")
    s_inline = Counter(m.group(2) for m in INLINE_CODE_RE.finditer(src_body))
    t_inline = Counter(m.group(2) for m in INLINE_CODE_RE.finditer(tgt_body))
    missing, extra = counter_diff(s_inline, t_inline)
    if missing or extra:
        add(findings, "ERROR", "inline-code", args.target, f"inline code not verbatim; missing {missing or '-'}, extra {extra or '-'}")
    missing, extra = counter_diff(placeholders(sp), placeholders(tp))
    if missing or extra:
        add(findings, "ERROR", "placeholder", args.target, f"placeholder or tag mismatch; missing {missing or '-'}, extra {extra or '-'}")
    missing, extra = counter_diff(Counter(EMAIL_RE.findall(sp)), Counter(EMAIL_RE.findall(tp)))
    if missing or extra:
        add(findings, "ERROR", "email", args.target, f"e-mail addresses differ; missing {missing or '-'}, extra {extra or '-'}")

    def numbers(text):
        text = LINK_TARGET_RE.sub(" ", text)
        text = BARE_URL_RE.sub(" ", text)
        text = re.sub(r"^\s*\d+[.)]\s", " ", text, flags=re.MULTILINE)  # ordered list markers
        return Counter(int(d) for d in DIGITS_RE.findall(text))
    missing, extra = counter_diff(numbers(sp), numbers(tp))
    if missing or extra:
        add(findings, "WARN", "numbers", args.target,
            f"digit groups differ; missing {missing[:12] or '-'}, extra {extra[:12] or '-'} "
            "(expected after date, time or currency reformatting; check each)")
    loc = locale_base(args.target_locale)
    if loc == "tr":
        for m in TR_SUFFIX_RE.finditer(tp):
            add(findings, "WARN", "tr-suffix", args.target, f"suffix '{m.group(0)}' attached to a runtime value; rephrase")
    glossary_findings(sp, tp, glossary, args.target, findings)
    ratio = round(len(tp) / max(1, len(sp)), 2)
    add(findings, "INFO", "length", args.target, f"target prose is {ratio}x the source length")
    return {"mode": "pair", "source": args.source, "target": args.target, "findings": findings}


# ---------------------------------------------------------------- brief


def aligned(a, b):
    return bool(a) and len(a) == len(b) and all(x[0] == y[0] for x, y in zip(a, b))


def mechanical_update(confirmed: str, current: str, counterpart: str):
    cu, nu, tu = split_blocks(confirmed), split_blocks(current), split_blocks(counterpart)
    c_code = [u for u in cu if u[0] == "code"]
    n_code = [u for u in nu if u[0] == "code"]
    t_code = [u for u in tu if u[0] == "code"]
    if not c_code or not (len(c_code) == len(n_code) == len(t_code)):
        return None
    mask = lambda units: [("code", "") if u[0] == "code" else (u[0], u[3]) for u in units]
    if mask(cu) != mask(nu):
        return None
    if any(a[3] != b[3] for a, b in zip(c_code, t_code)):
        return None
    changed = [i for i, (a, b) in enumerate(zip(c_code, n_code)) if a[3] != b[3]]
    if not changed:
        return None
    lines = counterpart.splitlines()
    for i in sorted(changed, reverse=True):
        _, start, end, _ = t_code[i]
        lines[start - 1:end] = n_code[i][3].splitlines()
    return "\n".join(lines) + "\n"


def cmd_brief(args) -> dict:
    try:
        confirmed = Path(args.confirmed).read_text(encoding="utf-8")
        current = Path(args.current).read_text(encoding="utf-8")
        counterpart = Path(args.counterpart).read_text(encoding="utf-8")
        confirmed_counterpart = Path(args.confirmed_counterpart).read_text(encoding="utf-8") if args.confirmed_counterpart else None
    except OSError as exc:
        raise UsageError(str(exc)) from exc
    result = {"mode": "brief", "confirmed": args.confirmed, "current": args.current, "counterpart": args.counterpart,
              "findings": []}
    if confirmed == current:
        result.update(scope="none", reason="source unchanged since the confirmed state")
        return result
    if confirmed_counterpart is not None and confirmed_counterpart != counterpart:
        result.update(scope="document", reason="both sides changed since the pair was last confirmed; "
                      "reconcile each divergence by hand and decide which side owns it")
        return result
    updated = mechanical_update(confirmed, current, counterpart)
    if updated is not None:
        result.update(scope="mechanical", reason="change confined to code blocks; splice them, no translation needed")
        if args.apply_mechanical:
            if not args.out:
                raise UsageError("--apply-mechanical needs --out PATH")
            Path(args.out).write_text(updated, encoding="utf-8")
            result["written"] = args.out
        return result
    for name, splitter in (("units", split_blocks), ("sections", split_sections)):
        c, n, t = splitter(confirmed), splitter(current), splitter(counterpart)
        if not (aligned(c, n) and aligned(c, t)):
            continue
        changed = [i for i, (a, b) in enumerate(zip(c, n)) if a[3] != b[3]]
        result.update(scope=name, changes=[{
            "index": i, "kind": c[i][0],
            "confirmed_source": {"lines": [c[i][1], c[i][2]], "text": c[i][3]},
            "current_source": {"lines": [n[i][1], n[i][2]], "text": n[i][3]},
            "counterpart": {"lines": [t[i][1], t[i][2]], "text": t[i][3]},
        } for i in changed])
        return result
    result.update(scope="document", reason="neither units nor heading sections align one to one across the confirmed "
                  "source, current source and counterpart; update the whole document by hand")
    return result


# ---------------------------------------------------------------- output


RULES_DIGEST = [
    "Edit only what the change requires; keep the reviewed wording of everything else.",
    "Nothing added, nothing dropped: the counterpart states exactly what the new source states.",
    "Code blocks byte-identical; inline code, placeholders, tags and URLs verbatim.",
    "Structure mirrors the source: heading depths and order, list items, table rows and columns.",
    "Terms follow the glossary; an unlisted term is kept and listed as pending, never invented inline.",
]


def render_text(result) -> str:
    out = []
    mode = result["mode"]
    if mode == "brief":
        out.append(f"Update brief: {result['current']} -> {result['counterpart']}")
        out.append(f"Scope: {result.get('scope')}" + (f" ({result['reason']})" if result.get("reason") else ""))
        if result.get("written"):
            out.append(f"Wrote updated counterpart: {result['written']}")
        for ch in result.get("changes", []):
            out.append(f"\n## Changed {result['scope'][:-1]} {ch['index'] + 1} ({ch['kind']})")
            for label in ("confirmed_source", "current_source", "counterpart"):
                part = ch[label]
                out.append(f"--- {label.replace('_', ' ')} (lines {part['lines'][0]}-{part['lines'][1]})")
                out.append(part["text"])
        if result.get("scope") in ("units", "sections"):
            out.append("\nRules:")
            out.extend(f"- {r}" for r in RULES_DIGEST)
        return "\n".join(out)
    counts = Counter(f["severity"] for f in result["findings"])
    out.append(f"l10n_check {mode}: ERROR {counts.get('ERROR', 0)}, WARN {counts.get('WARN', 0)}, INFO {counts.get('INFO', 0)}")
    for f in sorted(result["findings"], key=lambda x: (SEV_ORDER[x["severity"]], x["where"])):
        out.append(f"{f['severity']:5} {f['check']:<14} {f['where']}  {f['message']}")
    if result.get("worklist"):
        out.append(f"\nWorklist ({len(result['worklist'])} items):")
        for w in result["worklist"]:
            out.append(f"  {w['target']} {w['key']} [{w['reason']}] source: {json.dumps(w['source'], ensure_ascii=False)[:100]}")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Read-only translation and localization checks.")
    sub = ap.add_subparsers(dest="mode", required=True)

    k = sub.add_parser("keys", help="compare locale files (JSON, or YAML with PyYAML)")
    k.add_argument("--source", required=True)
    k.add_argument("--target", required=True, action="append", help="repeatable")
    k.add_argument("--baseline", help="earlier version of the source file, to list source changes")
    k.add_argument("--target-locale", help="BCP 47 tag of the targets, e.g. tr, de-DE (default: wrapper key if present)")
    k.add_argument("--glossary", help="CSV with columns source,target,dnt")
    k.add_argument("--max-expansion", type=float, help="warn when target length exceeds this multiple of the source")
    k.add_argument("--json", action="store_true")

    p = sub.add_parser("pair", help="compare a document with its translation")
    p.add_argument("--source", required=True)
    p.add_argument("--target", required=True)
    p.add_argument("--target-locale")
    p.add_argument("--glossary")
    p.add_argument("--json", action="store_true")

    b = sub.add_parser("brief", help="map a source change onto an existing translation")
    b.add_argument("--confirmed", required=True, help="source as it was when the translation was last confirmed")
    b.add_argument("--current", required=True, help="current source")
    b.add_argument("--counterpart", required=True, help="current translation")
    b.add_argument("--confirmed-counterpart", help="translation as it was when last confirmed (detects edits on both sides)")
    b.add_argument("--apply-mechanical", action="store_true", help="write the spliced translation when only code blocks changed")
    b.add_argument("--out", help="output path for --apply-mechanical")
    b.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    try:
        result = {"keys": cmd_keys, "pair": cmd_pair, "brief": cmd_brief}[args.mode](args)
    except UsageError as exc:
        print(f"l10n_check: {exc}", file=sys.stderr)
        return 2
    except (OSError, UnicodeError, csv.Error) as exc:
        print(f"l10n_check: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render_text(result))
    return 1 if any(f["severity"] == "ERROR" for f in result.get("findings", [])) else 0


if __name__ == "__main__":
    sys.exit(main())
