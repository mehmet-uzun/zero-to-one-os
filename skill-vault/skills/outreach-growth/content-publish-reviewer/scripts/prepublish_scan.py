#!/usr/bin/env python3
"""prepublish_scan.py - read-only deterministic checks on written content before it ships.

Checks (every finding has a check id, severity, file, line, excerpt and message):
  meta         chat or agent leftovers in the body ("Here's the revised draft", "I hope this helps",
               tool names, status lines). The body must hold only what the recipient reads.   FAIL
  placeholder  unfilled placeholders and drafting markers (TODO, TBD, lorem ipsum, [Insert ...],
               XX%). Merge tags such as {{first_name}} are WARN: fine only if the sender fills them.
  render       structure that breaks in the target channel: unclosed code fence, empty link target,
               undefined reference or footnote, body wrapped in a code fence, Markdown or HTML in a
               plain-text channel, over the character or word limit. Heading skips and missing alt
               text are WARN.
  claims       claim inventory: sentences with percentages, money, multipliers, large numbers,
               research cues, superlatives or attributed quotes, each marked sourced or not.
               Unsourced candidates are WARN; the reviewer decides against the source pack.
  consistency  with two or more files: the same labelled figure with different values.      WARN

Code fences and inline code are never scanned. Blockquotes and quoted spans are exempt from the
meta check, so a piece that quotes a leftover as an example does not fail on it.

Exit codes: 0 no FAIL finding, 1 at least one FAIL, 2 usage or I/O error. Nothing is modified.

Usage:
  python3 prepublish_scan.py draft.md
  python3 prepublish_scan.py --channel email --json reply.txt
  python3 prepublish_scan.py --channel social --max-chars 280 post.txt
  python3 prepublish_scan.py landing.md email.md ad.txt        # adds cross-file consistency
  cat draft.md | python3 prepublish_scan.py -
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

CHANNELS = ("markdown", "doc", "html", "email", "plain", "sms", "social")
PLAIN_CHANNELS = ("email", "plain", "sms", "social")
SEVERITY_ORDER = {"FAIL": 0, "WARN": 1, "INFO": 2}

# ---------------------------------------------------------------- patterns

I = re.IGNORECASE

META_PATTERNS = [
    (re.compile(r"^\s*(?:sure|certainly|absolutely|of course)\s*[!,.:]\s*(?:here|I(?:'ll|’ll| will| can|'ve|’ve| have)\b|"
                r"below|let me|$)", I), "chatbot opener"),
    (re.compile(r"\bhere(?:'s|’s| is| are)\s+(?:the|a|an|your|my)\s+(?:(?:revised|updated|polished|rewritten|cleaned[- ]up|"
                r"shorter|longer|edited|improved|translated|draft)\s+)?(?:draft|version|rewrite|translation|options?|variants?)\b", I),
     "'here is the draft' framing"),
    (re.compile(r"\bI(?:'ve|’ve| have)\s+(?:drafted|written|prepared|created|revised|updated|rewritten|tightened|shortened|"
                r"polished|kept|added|removed|adjusted)\s+(?:(?:the|a|an|this|your|it|some|two|three|several)\s+)?(?:\w+\s+){0,2}?"
                r"(?:draft|version|email|reply|copy|section|paragraph|intro|headline|subject line|options?|changes?)\b", I),
     "author narrates its own edits"),
    (re.compile(r"\bdraft\s+(?:saved|created|ready|attached)\b", I), "status line"),
    (re.compile(r"\b(?:I hope this helps|hope this helps|let me know if you(?:'d|’d| would)?\s+(?:like|want|need)|"
                r"feel free to (?:adjust|edit|tweak|modify|change)|would you like me to|happy to (?:adjust|revise|tweak))\b", I),
     "assistant sign-off"),
    (re.compile(r"\b(?:as an AI|as a(?:n AI)? language model|I(?:'m|’m| am) an AI)\b", I), "model self-reference"),
    (re.compile(r"\b(?:below|above) is (?:the|a|an|your|my) (?:\w+\s+){0,2}?(?:draft|version|rewrite|translation)\b", I),
     "'below is the draft' framing"),
    (re.compile(r"^\s*(?:note|editor(?:'s|’s)? note|N\.B\.)\s*:\s*(?:I\b|I've|this draft|the draft|this version)", I),
     "note to the requester left in the body"),
    (re.compile(r"\b(?:word|character) count\s*:\s*\d+", I), "word or character count line"),
    (re.compile(r"\[(?:auto-triggered|tool[ _]call|function[ _]call)\]", I), "tool or trigger marker"),
    # Turkish
    (re.compile(r"\bişte\s+(?:\w+\s+){0,2}?(?:taslak|metin|e-?posta|yazı|gönderi|yanıt|çeviri)\w*", I),
     "'işte taslak' framing"),
    (re.compile(r"\bumarım\s+(?:işinize yarar|işine yarar|yardımcı olur|faydalı olur)\b", I), "assistant sign-off"),
    (re.compile(r"\b(?:isterseniz|istersen)\s+(?:\w+\s+){0,3}?(?:değiştirebilirim|düzenleyebilirim|uyarlayabilirim|"
                r"güncelleyebilirim|yazabilirim|kısaltabilirim)\b", I), "assistant offer"),
    (re.compile(r"\btaslak\s+(?:hazırlandı|oluşturuldu|kaydedildi|hazır)\b", I), "status line"),
    (re.compile(r"\bbir yapay zek[aâ] (?:olarak|modeli olarak)\b", I), "model self-reference"),
    (re.compile(r"\b(?:aşağıda|aşağıdaki)\s+(?:\w+\s+){0,2}?(?:taslağı|taslak|metni|e-?postayı|"
                r"yazıyı|çeviriyi)\s+(?:bulabilirsiniz|yer alıyor)\b", I),
     "'aşağıda bulabilirsiniz' framing"),
]

TOOL_NAME_RE = re.compile(r"\b(?:get|send|draft|create|update|fetch|discard|list|search)_[a-z][a-z_]{2,}\b")

PLACEHOLDER_FAIL = [
    (re.compile(r"\b(?:TODO|TBD|TKTK|FIXME|XXX)\b"), "drafting marker"),
    (re.compile(r"\blorem ipsum\b", I), "filler text"),
    (re.compile(r"(?<![-*+] )\[(?:insert|add|your|company|client|customer|name|first name|last name|link|url|date|number|"
                r"stat|statistic|quote|placeholder|todo|tbd|x{1,3})\b[^\]\n]{0,60}\](?![(\[:])", I), "bracket placeholder"),
    (re.compile(r"\[(?:buraya|ekle|adınız|ad soyad|isim|şirket|firma|müşteri|tarih|bağlantı|link|sayı|"
                r"istatistik|alıntı)\b[^\]\n]{0,60}\](?![(\[:])", I), "bracket placeholder"),
    (re.compile(r"<(?:insert|your|add)[ _-][^>\n]{1,40}>", I), "angle-bracket placeholder"),
    (re.compile(r"(?<![\w$])(?:X{1,3}(?:[.,]X+)?\s?%|%\s?X{1,3}\b|\$\s?X{1,3}\b)"), "placeholder figure"),
]
PLACEHOLDER_WARN = [
    (re.compile(r"\{\{\s*[\w.\- ]+\s*\}\}"), "template variable (fine only if the sending tool fills it)"),
    (re.compile(r"(?<![\w{])\{[A-Z][A-Z0-9_]{1,}\}(?!\})|(?<!\w)%[A-Z][A-Z0-9_]{2,}%"), "merge tag (fine only if the sending tool fills it)"),
    (re.compile(r"\?\?\?"), "open question marker"),
]

FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE_RE = re.compile(r"(`+)(?:(?!\1).)+?\1")
QUOTED_SPAN_RE = re.compile(r"\"[^\"\n]{1,300}\"|“[^”\n]{1,300}”|«[^»\n]{1,300}»|„[^“”\n]{1,300}[“”]")
HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+\S")
HR_RE = re.compile(r"^\s{0,3}([-*_])(?:\s*\1){2,}\s*$")
BOLD_RE = re.compile(r"\*\*[^*\n]+\*\*|(?<!\w)__[^_\n]+__(?!\w)")
MD_LINK_RE = re.compile(r"(?<!!)\[[^\]\n]+\]\([^)\s]+(?:\s+\"[^\"]*\")?\)")
TABLE_RE = re.compile(r"^\s*\|.*\|\s*$")
HTML_TAG_RE = re.compile(r"</?(?:div|span|br|p|b|i|u|strong|em|a|ul|ol|li|table|tr|td|h[1-6]|img|font)\b[^>]*>", I)
EMPTY_LINK_TARGET_RE = re.compile(r"(?<!!)\[[^\]\n]+\]\(\s*\)")
EMPTY_LINK_TEXT_RE = re.compile(r"(?<!!)\[\s*\]\([^)\n]+\)")
HASH_LINK_RE = re.compile(r"(?<!!)\[[^\]\n]+\]\(#\)")
IMAGE_RE = re.compile(r"!\[([^\]\n]*)\]\(")
REF_LINK_RE = re.compile(r"(?<![!\]\\])\[([^\]\n^]+)\]\[([^\]\n]*)\]")
REF_DEF_RE = re.compile(r"^\s{0,3}\[([^\]\n^]+)\]:\s*\S")
FOOTNOTE_REF_RE = re.compile(r"\[\^([^\]\n]+)\](?!:)")
FOOTNOTE_DEF_RE = re.compile(r"^\s{0,3}\[\^([^\]\n]+)\]:")

CLAIM_SIGNALS = [
    ("percent", re.compile(r"\d+(?:[.,]\d+)?\s?%|%\s?\d+(?:[.,]\d+)?|\b\d+(?:[.,]\d+)?\s?(?:percent|per cent|yüzde)\b", I)),
    ("money", re.compile(r"[$€£₺¥]\s?\d|\b\d[\d.,]*\s?(?:USD|EUR|GBP|TRY|TL|dollars?|euros?|lira)\b", I)),
    ("multiplier", re.compile(r"\b\d+(?:[.,]\d+)?\s?x\b|\b\d+(?:[.,]\d+)?\s+times\s+(?:faster|more|higher|better|greater|less|"
                              r"lower|cheaper|as)\b|\b\d+(?:[.,]\d+)?\s+kat\b", I)),
    ("large number", re.compile(r"\b\d{1,3}(?:[.,]\d{3})+\b|\b\d+(?:[.,]\d+)?(?:k|m|bn)\b|"
                                r"\b\d+(?:[.,]\d+)?\s?(?:thousand|million|billion|bin|milyon|milyar)\b", I)),
    ("ratio", re.compile(r"\b\d+\s+(?:out of|in|of every)\s+\d+\b|\b\d+\s+kişiden\s+\d+\b", I)),
    ("research cue", re.compile(r"\b(?:stud(?:y|ies)|research|surveys?|data|reports?|experts?|scientists?|analysts?)\s+"
                                r"(?:show|shows|showed|found|finds|suggest|suggests|say|says|indicate|indicates|prove|proves)\b|"
                                r"\b(?:araştırma(?:lar)?|çalışma(?:lar)?|uzmanlar|veriler|anketler?)\s+"
                                r"(?:gösteriyor|ortaya koyuyor|diyor|belirtiyor|kanıtlıyor)\b", I)),
    ("superlative", re.compile(r"\b(?:the (?:only|best|largest|biggest|fastest|leading|cheapest)|#1|number one|first-ever|"
                               r"world(?:'s|’s) (?:first|leading|largest|best)|guaranteed|proven|clinically)\b|"
                               r"\b(?:dünyanın (?:ilk|en)|en (?:iyi|büyük|hızlı|ucuz|çok tercih edilen)|"
                               r"lider|kanıtlanmış|garantili|1 numaralı)\b", I)),
    ("attributed quote", re.compile(r"[\"“][^\"”\n]{20,}[\"”]\s*,?\s*(?:said|says|according|wrote|dedi|diyor|söyledi)\b", I)),
]

SOURCE_MARKERS = re.compile(
    r"\]\(https?://|https?://\S+|\[\^[^\]\n]+\]|\[(?:source|sources|citation|ref|via|kaynak)\b[^\]\n]*\]|"
    r"\[\d+(?:\s*[,–-]\s*\d+)*\]|\([A-Z][\w'’\-]+(?: et al\.)?,? (?:19|20)\d{2}[a-z]?\)|"
    r"\((?:source|kaynak)\s*:[^)\n]+\)|\baccording to (?:the )?[A-ZÇĞİÖŞÜ][\w'’\-]+|"
    r"\bper [A-Z][\w'’\-]+|\b[A-ZÇĞİÖŞÜ][\w\-]+['’](?:[ae]|ya|ye|na|ne) göre\b")

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+(?=[\"“(\[]?[A-Z0-9ÇĞİÖŞÜ])")

FIGURE_RE = re.compile(r"(?:[$€£₺¥]\s?)?\d[\d.,]*(?:\s?(?:%|x\b|k\b|m\b|bn\b|USD|EUR|TL))?|%\s?\d[\d.,]*")
WORD_RE = re.compile(r"[A-Za-zÀ-ɏİığĞşŞ]+")
STOPWORDS = set("""a an the of to in on at for by with from and or but is are was were be been our your their its this that
these those it we you they as than then up down over under about into per by more less only just also very all any
bir ve ile de da bu şu o için gibi daha çok en her olan olarak ise ya veya ama fakat""".split())

# ---------------------------------------------------------------- helpers


class Doc:
    def __init__(self, name: str, text: str):
        self.name = name
        self.text = text
        self.lines = text.splitlines()
        self.fm_end = self._frontmatter_end()
        self.in_code, self.unclosed_fence = self._code_lines()
        self.masked = [self._mask_inline(i, line) for i, line in enumerate(self.lines)]

    def _frontmatter_end(self) -> int:
        if self.lines and self.lines[0].strip() == "---":
            for i in range(1, len(self.lines)):
                if self.lines[i].strip() in ("---", "..."):
                    return i + 1
        return 0

    def _code_lines(self):
        flags = [False] * len(self.lines)
        open_fence = None
        open_line = None
        for i, line in enumerate(self.lines):
            m = FENCE_RE.match(line)
            if open_fence is None:
                if m:
                    open_fence = m.group(1)
                    open_line = i
                    flags[i] = True
            else:
                flags[i] = True
                if m and m.group(1)[0] == open_fence[0] and len(m.group(1)) >= len(open_fence) and not m.group(2).strip():
                    open_fence = None
        return flags, (open_line if open_fence is not None else None)

    def _mask_inline(self, i: int, line: str) -> str:
        if self.in_code[i]:
            return ""
        return INLINE_CODE_RE.sub(lambda m: " " * len(m.group(0)), line)

    def body_lines(self):
        """(index, masked line) for prose lines: no front matter, no code."""
        for i, line in enumerate(self.masked):
            if i < self.fm_end or self.in_code[i]:
                continue
            yield i, line


def excerpt(text: str, start: int = 0, end: int | None = None, width: int = 90) -> str:
    if end is None:
        end = len(text)
    lo = max(0, start - 25)
    hi = min(len(text), max(end, start) + 45)
    snippet = text[lo:hi].strip()
    if len(snippet) > width:
        snippet = snippet[: width - 3] + "..."
    return snippet


def finding(findings, check, severity, doc, line_no, text, message, start=0, end=None):
    findings.append({
        "check": check,
        "severity": severity,
        "file": doc.name,
        "line": line_no + 1,
        "excerpt": excerpt(text, start, end),
        "message": message,
    })


# ---------------------------------------------------------------- checks


def check_meta(doc: Doc, findings):
    for i, line in doc.body_lines():
        if re.match(r"^\s*>", line):
            continue
        scan = QUOTED_SPAN_RE.sub(lambda m: " " * len(m.group(0)), line)
        for rx, label in META_PATTERNS:
            m = rx.search(scan)
            if m:
                finding(findings, "meta", "FAIL", doc, i, doc.lines[i], f"chat or agent leftover in the body: {label}", m.start(), m.end())
                break
        else:
            m = TOOL_NAME_RE.search(scan)
            if m:
                finding(findings, "meta", "WARN", doc, i, doc.lines[i], "tool or function name in prose; confirm it is meant for the reader", m.start(), m.end())


def check_placeholders(doc: Doc, findings):
    for i, line in enumerate(doc.masked):
        if doc.in_code[i]:
            continue
        hit = False
        for rx, label in PLACEHOLDER_FAIL:
            m = rx.search(line)
            if m:
                finding(findings, "placeholder", "FAIL", doc, i, doc.lines[i], f"unfilled {label}", m.start(), m.end())
                hit = True
                break
        if hit:
            continue
        for rx, label in PLACEHOLDER_WARN:
            m = rx.search(line)
            if m:
                finding(findings, "placeholder", "WARN", doc, i, doc.lines[i], label, m.start(), m.end())
                break


def check_render(doc: Doc, channel: str, findings, max_chars: int | None, max_words: int | None):
    if doc.unclosed_fence is not None:
        finding(findings, "render", "FAIL", doc, doc.unclosed_fence, doc.lines[doc.unclosed_fence],
                "code fence is never closed; everything after it renders as code")

    nonempty = [i for i, line in enumerate(doc.lines) if line.strip() and i >= doc.fm_end]
    if len(nonempty) >= 2 and FENCE_RE.match(doc.lines[nonempty[0]]) and FENCE_RE.match(doc.lines[nonempty[-1]]) \
            and doc.in_code[nonempty[0]] and doc.in_code[nonempty[-1]] and all(doc.in_code[j] for j in nonempty):
        finding(findings, "render", "FAIL", doc, nonempty[0], doc.lines[nonempty[0]],
                "the whole body is wrapped in a code fence; the reader sees a code block")

    ref_defs = set()
    foot_defs = set()
    for i, line in doc.body_lines():
        m = REF_DEF_RE.match(line)
        if m:
            ref_defs.add(m.group(1).strip().lower())
        m = FOOTNOTE_DEF_RE.match(line)
        if m:
            foot_defs.add(m.group(1).strip().lower())

    last_level = 0
    h1_count = 0
    plain = channel in PLAIN_CHANNELS
    for i, line in doc.body_lines():
        raw = doc.lines[i]
        for m in EMPTY_LINK_TARGET_RE.finditer(line):
            finding(findings, "render", "FAIL", doc, i, raw, "link with an empty target", m.start(), m.end())
        for m in EMPTY_LINK_TEXT_RE.finditer(line):
            finding(findings, "render", "WARN", doc, i, raw, "link with empty text", m.start(), m.end())
        for m in HASH_LINK_RE.finditer(line):
            finding(findings, "render", "WARN", doc, i, raw, "link target is '#', a placeholder", m.start(), m.end())
        for m in REF_LINK_RE.finditer(line):
            label = (m.group(2) or m.group(1)).strip().lower()
            if label not in ref_defs:
                sev = "WARN" if label.isdigit() else "FAIL"  # [1][2] is often a citation style, not a link
                finding(findings, "render", sev, doc, i, raw, f"reference link [{label}] has no definition", m.start(), m.end())
        if not FOOTNOTE_DEF_RE.match(line):
            for m in FOOTNOTE_REF_RE.finditer(line):
                if m.group(1).strip().lower() not in foot_defs:
                    finding(findings, "render", "FAIL", doc, i, raw, f"footnote [^{m.group(1)}] has no definition", m.start(), m.end())
        for m in IMAGE_RE.finditer(line):
            if not m.group(1).strip():
                finding(findings, "render", "WARN", doc, i, raw, "image without alt text", m.start(), m.end())

        hm = HEADING_RE.match(line)
        if hm and not plain:
            level = len(hm.group(1))
            if level == 1:
                h1_count += 1
                if h1_count == 2:
                    finding(findings, "render", "WARN", doc, i, raw, "second H1; a page normally has one")
            if last_level and level > last_level + 1:
                finding(findings, "render", "WARN", doc, i, raw, f"heading jumps from H{last_level} to H{level}")
            last_level = level

        if plain:
            reasons = []
            if hm:
                reasons.append("Markdown heading")
            if BOLD_RE.search(line):
                reasons.append("Markdown bold")
            if HR_RE.match(line):
                reasons.append("horizontal rule or separator")
            if MD_LINK_RE.search(line):
                reasons.append("Markdown link syntax")
            if TABLE_RE.match(line):
                reasons.append("Markdown table")
            if HTML_TAG_RE.search(line):
                reasons.append("HTML tag")
            if reasons:
                finding(findings, "render", "FAIL", doc, i, raw,
                        f"{', '.join(reasons)} in the {channel} channel shows as literal characters")

    visible = "\n".join(doc.lines[doc.fm_end:])
    if max_chars is not None and len(visible.strip()) > max_chars:
        findings.append({"check": "render", "severity": "FAIL", "file": doc.name, "line": 1,
                         "excerpt": f"{len(visible.strip())} characters",
                         "message": f"over the {max_chars}-character limit"})
    if max_words is not None:
        words = len(re.findall(r"\S+", visible))
        if words > max_words:
            findings.append({"check": "render", "severity": "FAIL", "file": doc.name, "line": 1,
                             "excerpt": f"{words} words", "message": f"over the {max_words}-word limit"})


def paragraphs(doc: Doc):
    """Yield (first line index, [(line index, masked text)]) for prose paragraphs."""
    block = []
    for i, line in doc.body_lines():
        if not line.strip() or REF_DEF_RE.match(line) or FOOTNOTE_DEF_RE.match(line):
            if block:
                yield block
            block = []
            continue
        block.append((i, line))
    if block:
        yield block


def check_claims(doc: Doc, findings, claims):
    for block in paragraphs(doc):
        para_text = " ".join(t for _, t in block)
        para_sourced = bool(SOURCE_MARKERS.search(para_text))
        for li, line in block:
            if HEADING_RE.match(line):
                pieces = [line]
            else:
                pieces = SENTENCE_SPLIT_RE.split(line)
            for sentence in pieces:
                signals = [name for name, rx in CLAIM_SIGNALS if rx.search(sentence)]
                if not signals:
                    continue
                if SOURCE_MARKERS.search(sentence):
                    status = "sourced"
                elif para_sourced:
                    status = "source in paragraph"
                else:
                    status = "unsourced"
                claims.append({"file": doc.name, "line": li + 1, "signals": signals, "status": status,
                               "sentence": excerpt(sentence.strip(), 0, None, 160)})
                if status == "unsourced":
                    finding(findings, "claims", "WARN", doc, li, sentence.strip(),
                            f"claim candidate ({', '.join(signals)}) with no source marker; map it to the source pack")


def figure_keys(doc: Doc):
    """Map context label -> set of figures. Label = two content words before the figure."""
    table = defaultdict(set)
    for _, line in doc.body_lines():
        for m in FIGURE_RE.finditer(line):
            value = m.group(0).strip()
            digits = re.sub(r"\D", "", value)
            if not digits or (len(digits) == 4 and digits.startswith(("19", "20")) and not re.search(r"[%$€£₺¥.,]", value)):
                continue  # skip bare years
            if len(digits) == 1 and not re.search(r"[%$€£₺¥x]", value):
                continue  # skip small counts
            before = [w.lower() for w in WORD_RE.findall(line[: m.start()])]
            content = [w for w in before if w not in STOPWORDS and len(w) > 2][-2:]
            if len(content) < 2:
                continue
            norm = value.replace(" ", "").replace(",", ".").rstrip(".")
            table[" ".join(content)].add(norm)
    return table


def check_consistency(docs, findings):
    if len(docs) < 2:
        return
    per_doc = {doc.name: figure_keys(doc) for doc in docs}
    labels = set()
    for table in per_doc.values():
        labels.update(table)
    for label in sorted(labels):
        present = {name: vals for name, table in per_doc.items() for lab, vals in table.items() if lab == label}
        if len(present) < 2:
            continue
        all_vals = [v for vals in present.values() for v in vals]
        if len(set(all_vals)) > 1:
            detail = "; ".join(f"{name}: {', '.join(sorted(vals))}" for name, vals in present.items())
            findings.append({"check": "consistency", "severity": "WARN", "file": ", ".join(present), "line": 0,
                             "excerpt": f"'{label}' -> {detail}",
                             "message": "same label with different figures across files; confirm both are meant"})


# ---------------------------------------------------------------- main


def load(paths):
    docs = []
    for p in paths:
        if p == "-":
            docs.append(Doc("<stdin>", sys.stdin.read()))
            continue
        path = Path(p)
        if not path.is_file():
            raise FileNotFoundError(p)
        docs.append(Doc(str(path), path.read_text(encoding="utf-8", errors="replace")))
    return docs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Read-only pre-publish checks: meta leftovers, placeholders, render, claim inventory, cross-file consistency.")
    ap.add_argument("files", nargs="+", help="draft files, or - for stdin")
    ap.add_argument("--channel", choices=CHANNELS, default="markdown",
                    help="target channel; email, plain, sms and social flag Markdown and HTML as literal characters (default: markdown)")
    ap.add_argument("--max-chars", type=int, help="fail when the visible text is longer than this")
    ap.add_argument("--max-words", type=int, help="fail when the text has more words than this")
    ap.add_argument("--checks", default="meta,placeholder,render,claims,consistency",
                    help="comma-separated subset of checks to run")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)

    try:
        docs = load(args.files)
    except (OSError, UnicodeError) as exc:
        print(f"prepublish_scan: cannot read {exc}", file=sys.stderr)
        return 2

    wanted = {c.strip() for c in args.checks.split(",") if c.strip()}
    findings, claims = [], []
    for doc in docs:
        if "meta" in wanted:
            check_meta(doc, findings)
        if "placeholder" in wanted:
            check_placeholders(doc, findings)
        if "render" in wanted:
            check_render(doc, args.channel, findings, args.max_chars, args.max_words)
        if "claims" in wanted:
            check_claims(doc, findings, claims)
    if "consistency" in wanted:
        check_consistency(docs, findings)

    findings.sort(key=lambda f: (SEVERITY_ORDER[f["severity"]], f["file"], f["line"]))
    summary = {s: sum(1 for f in findings if f["severity"] == s) for s in ("FAIL", "WARN", "INFO")}
    summary["claims"] = len(claims)
    summary["unsourced_claims"] = sum(1 for c in claims if c["status"] == "unsourced")
    result = {"tool": "prepublish_scan", "channel": args.channel, "checks": sorted(wanted),
              "files": [d.name for d in docs], "summary": summary, "findings": findings, "claims": claims}

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"prepublish_scan: {len(docs)} file(s), channel {args.channel}: "
              f"FAIL {summary['FAIL']}, WARN {summary['WARN']}, claims {summary['claims']} "
              f"({summary['unsourced_claims']} unsourced)")
        for f in findings:
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"{f['severity']:4} {f['check']:<11} {loc}  {f['message']}\n      > {f['excerpt']}")
        if claims:
            print("\nClaim inventory:")
            for c in claims:
                print(f"  {c['file']}:{c['line']} [{', '.join(c['signals'])}] {c['status']}: {c['sentence']}")
    return 1 if summary["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
