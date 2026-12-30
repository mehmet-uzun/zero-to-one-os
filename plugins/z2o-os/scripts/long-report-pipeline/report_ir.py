#!/usr/bin/env python3
"""Chapter IR tooling for the long-report-pipeline workflow (python3 stdlib only).

Commands:
  outline  <template.md>                     template -> JSON chapter list
  validate <chapter.json|dir>... [options]   structural, budget and source checks (exit 1 on errors)
  repair   <chapter.json> [--out F]          fix JSON syntax and normalize shorthand, then re-validate
  status   <run_dir>                         which planned chapters are done, invalid or missing
  stitch   <run_dir> [--out ir.json]         merge chapters into one document IR
  render   <ir.json> --format md,html,pdf,docx [--out DIR]
  selftest                                   run the built-in tests

Run directory: meta.json (title, sources...), plan.json (chapters + budget), chapters/*.json.
Chapter IR: {chapterId, title, anchor, order, blocks[], sources[]?}. Block types: heading, paragraph,
list, table, blockquote, quote, callout, kpiGrid, code, math, figure, hr, toc.
"""
from __future__ import annotations

import argparse
import datetime
import html as htmllib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as xesc

IR_VERSION = "1.0"
INLINE_MARKS = ["bold", "italic", "underline", "strike", "code", "link", "highlight", "subscript", "superscript", "math"]
MARK_ALIASES = {"strong": "bold", "b": "bold", "em": "italic", "i": "italic", "u": "underline", "s": "strike",
                "del": "strike", "mono": "code", "a": "link", "sub": "subscript", "sup": "superscript"}
BLOCK_TYPES = ["heading", "paragraph", "list", "table", "blockquote", "quote", "callout", "kpiGrid", "code",
               "math", "figure", "hr", "toc"]
TONES = {"info", "warning", "success", "danger"}
CJK = "\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af"
WORD_RE = re.compile(r"[^\W_]+(?:['\u2019-][^\W_]+)*|[%s]" % CJK)
NUM_CLAIM_RE = re.compile(
    r"(?:[$\u20ac\u00a3]\s?\d)|(?:\d+(?:[.,]\d+)?\s?(?:%|percent|x\b|\u00d7|k\b|m\b|bn\b|million|billion|trillion|"
    r"usd|eur|gbp|try|tl\b|\u20ac|\$|\u00a3))", re.I)
SAFE_URL_RE = re.compile(r"^(https?://|mailto:|#|[A-Za-z0-9_./-]+$)")


def words(text: str) -> int:
    return len(WORD_RE.findall(text or ""))


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return s or "section"


# ---------------------------------------------------------------- loading and repair

def strip_fences(text: str) -> str:
    t = text.strip().lstrip("\ufeff")
    m = re.match(r"^```[a-zA-Z]*\s*\n(.*?)\n?```\s*$", t, re.S)
    if m:
        t = m.group(1)
    return t.strip()


def _balance(text: str) -> str:
    stack, out, in_str, esc = [], [], False, False
    for ch in text:
        out.append(ch)
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]" and stack and stack[-1] == ch:
            stack.pop()
    if in_str:
        out.append('"')
    return "".join(out) + "".join(reversed(stack))


def parse_json_lenient(text: str):
    """Parse JSON; on failure apply syntax repairs (fences, prose around JSON, trailing commas, balance)."""
    t = strip_fences(text)
    try:
        return json.loads(t), []
    except ValueError:
        pass
    notes = []
    start = min([i for i in (t.find("{"), t.find("[")) if i >= 0] or [0])
    t2 = t[start:]
    end = max(t2.rfind("}"), t2.rfind("]"))
    if end >= 0 and end < len(t2) - 1:
        t2 = t2[:end + 1]
    for attempt in range(3):
        cand = re.sub(r",\s*([}\]])", r"\1", t2)
        cand = re.sub(r"\}\s*\{", "},{", cand)
        cand = re.sub(r"\]\s*\[", "],[", cand)
        if attempt >= 1:
            cand = _balance(cand)
        if attempt == 2:
            try:
                import json_repair  # optional
                cand = json_repair.repair_json(t2)
                notes.append("json_repair")
            except Exception:
                pass
        try:
            data = json.loads(cand)
            notes.append("syntax repaired")
            return data, notes
        except ValueError:
            t2 = cand
    raise ValueError("JSON cannot be repaired")


def inline_markdown(text: str) -> list:
    """Convert light markdown (**b**, *i*, `c`, [t](u)) into inline runs."""
    runs, pos = [], 0
    pat = re.compile(r"\*\*(.+?)\*\*|(?<![*\w])\*([^*\n]+?)\*(?!\w)|`([^`\n]+)`|\[([^\]]+)\]\(([^)\s]+)\)")
    for m in pat.finditer(text):
        if m.start() > pos:
            runs.append({"text": text[pos:m.start()]})
        if m.group(1) is not None:
            runs.append({"text": m.group(1), "marks": [{"type": "bold"}]})
        elif m.group(2) is not None:
            runs.append({"text": m.group(2), "marks": [{"type": "italic"}]})
        elif m.group(3) is not None:
            runs.append({"text": m.group(3), "marks": [{"type": "code"}]})
        else:
            runs.append({"text": m.group(4), "marks": [{"type": "link", "href": m.group(5)}]})
        pos = m.end()
    if pos < len(text):
        runs.append({"text": text[pos:]})
    return runs or [{"text": text}]


def _norm_runs(inlines) -> list:
    if isinstance(inlines, str):
        return inline_markdown(inlines)
    out = []
    for run in inlines if isinstance(inlines, list) else []:
        if isinstance(run, str):
            out.extend(inline_markdown(run))
            continue
        if not isinstance(run, dict):
            continue
        marks = []
        for mk in run.get("marks") or []:
            if isinstance(mk, str):
                mk = {"type": mk}
            if not isinstance(mk, dict):
                continue
            t = MARK_ALIASES.get(str(mk.get("type")).lower(), str(mk.get("type")).lower())
            if t in INLINE_MARKS:
                mk = dict(mk, type=t)
                marks.append(mk)
        r = dict(run)
        r["text"] = "" if r.get("text") is None else str(r["text"])
        if marks:
            r["marks"] = marks
        else:
            r.pop("marks", None)
        out.append(r)
    return out


def _para(text) -> dict:
    return {"type": "paragraph", "inlines": _norm_runs(text)}


def _cell(c) -> dict:
    if isinstance(c, dict) and isinstance(c.get("blocks"), list):
        c = dict(c)
        c["blocks"] = [normalize_block(b) for b in c["blocks"]] or [_para("")]
        return c
    if isinstance(c, dict) and ("text" in c or "inlines" in c):
        return {"blocks": [_para(c.get("inlines", c.get("text")))]}
    return {"blocks": [_para("" if c is None else str(c))]}


def normalize_block(b):
    """Coerce common shorthand into canonical blocks. Unknown block types are left for the validator."""
    if isinstance(b, str):
        return _para(b)
    if not isinstance(b, dict):
        return b
    b = dict(b)
    t = b.get("type") or ("paragraph" if ("text" in b or "inlines" in b) else None)
    if t is None:
        return b
    t = {"para": "paragraph", "p": "paragraph", "ul": "list", "ol": "list", "bullets": "list", "h": "heading",
         "kpi": "kpiGrid", "pullquote": "blockquote"}.get(t, t)
    b["type"] = t
    if t == "heading":
        b["level"] = int(b["level"]) if str(b.get("level", "")).isdigit() else 2
        b["text"] = str(b.get("text", ""))
        b.setdefault("anchor", slugify(b["text"]))
    elif t == "paragraph":
        b["inlines"] = _norm_runs(b.pop("inlines", b.pop("text", "")))
    elif t == "list":
        lt = b.get("listType") or ("ordered" if b.get("ordered") else "bullet")
        b["listType"] = {"numbered": "ordered", "unordered": "bullet", "checklist": "task"}.get(lt, lt)
        items = []
        for it in b.get("items") or []:
            if isinstance(it, (str, dict)) and not (isinstance(it, dict) and "type" not in it and "text" not in it):
                it = [it]
            items.append([normalize_block(x) for x in (it if isinstance(it, list) else [it])])
        b["items"] = items
    elif t == "table":
        rows = []
        cols = b.pop("columns", None) or b.pop("header", None)
        if cols:
            rows.append({"cells": [dict(_cell(c), header=True) for c in cols]})
        for r in b.get("rows") or []:
            cells = r.get("cells") if isinstance(r, dict) else r
            row = {"cells": [_cell(c) for c in (cells or [])]}
            if isinstance(r, dict) and r.get("sources"):
                row["sources"] = r["sources"]
            rows.append(row)
        b["rows"] = rows
    elif t in ("blockquote", "quote", "callout"):
        if "text" in b and "blocks" not in b:
            b["blocks"] = [_para(b.pop("text"))]
        b["blocks"] = [normalize_block(x) for x in b.get("blocks") or []]
        if t == "callout":
            b.setdefault("tone", "info")
    elif t == "kpiGrid":
        b["items"] = [dict(it, value=str(it.get("value"))) if isinstance(it, dict) and it.get("value") is not None else it
                      for it in b.get("items") or []]
    return b


def _is_metadata_paragraph(b) -> bool:
    if not isinstance(b, dict) or b.get("type") != "paragraph" or len(b.get("inlines") or []) != 1:
        return False
    txt = str(b["inlines"][0].get("text", "")).strip()
    return txt.startswith("{") and txt.endswith("}") and any(
        k in txt for k in ('"xrefs"', '"widgets"', '"footnotes"', '"metadata"', '"sectionBudgets"'))


def normalize_chapter(ch) -> dict:
    if isinstance(ch, dict) and isinstance(ch.get("chapter"), dict):
        ch = ch["chapter"]
    if not isinstance(ch, dict):
        return ch
    ch = dict(ch)
    if "title" in ch:
        ch.setdefault("anchor", slugify(ch["title"]))
    blocks = [normalize_block(b) for b in ch.get("blocks") or []]
    ch["blocks"] = [b for b in blocks if not _is_metadata_paragraph(b)]
    return ch


# ---------------------------------------------------------------- validation

class Checker:
    def __init__(self, source_ids=None, source_text=None, require_sources=False):
        self.errors, self.warnings = [], []
        self.source_ids = set(source_ids or [])
        self.source_text = source_text or {}
        self.require_sources = require_sources
        self.words = 0

    def err(self, msg):
        self.errors.append(msg)

    def claim(self, path, text, covered):
        if covered or not NUM_CLAIM_RE.search(text or ""):
            return
        msg = "%s: numeric claim without sources: %s" % (path, (text or "").strip()[:60])
        (self.errors if self.require_sources else self.warnings).append(msg)

    def check_sources(self, path, b):
        for sid in b.get("sources") or []:
            if sid not in self.source_ids:
                self.err("%s.sources: unknown source id %r" % (path, sid))

    def runs(self, runs, path):
        if not isinstance(runs, list) or not runs:
            self.err("%s must be a non-empty array" % path)
            return ""
        text = ""
        for i, r in enumerate(runs):
            if not isinstance(r, dict) or "text" not in r:
                self.err("%s[%d] must be an object with text" % (path, i))
                continue
            text += str(r["text"])
            for j, mk in enumerate(r.get("marks") or []):
                if not isinstance(mk, dict) or mk.get("type") not in INLINE_MARKS:
                    self.err("%s[%d].marks[%d].type unsupported: %s" % (path, i, j, mk.get("type") if isinstance(mk, dict) else mk))
        return text

    def block(self, b, path, covered=False, count=True):
        if not isinstance(b, dict):
            self.err("%s must be an object" % path)
            return ""
        t = b.get("type")
        if t not in BLOCK_TYPES:
            self.err("%s.type unsupported: %s" % (path, t))
            return ""
        self.check_sources(path, b)
        covered = covered or bool(b.get("sources"))
        text = ""
        if t == "heading":
            if not isinstance(b.get("level"), int) or not 1 <= b["level"] <= 6:
                self.err("%s.level must be an integer 1-6" % path)
            for k in ("text", "anchor"):
                if not b.get(k):
                    self.err("%s.%s missing" % (path, k))
        elif t == "paragraph":
            text = self.runs(b.get("inlines"), path + ".inlines")
            if b.get("align") not in (None, "left", "center", "right", "justify"):
                self.err("%s.align invalid" % path)
            self.claim(path, text, covered)
        elif t == "list":
            if b.get("listType") not in ("ordered", "bullet", "task"):
                self.err("%s.listType must be ordered, bullet or task" % path)
            items = b.get("items")
            if not isinstance(items, list) or not items:
                self.err("%s.items must be a non-empty array" % path)
            else:
                for i, it in enumerate(items):
                    if not isinstance(it, list) or not it:
                        self.err("%s.items[%d] must be an array of blocks" % (path, i))
                        continue
                    for j, sb in enumerate(it):
                        text += self.block(sb, "%s.items[%d][%d]" % (path, i, j), covered, count) + " "
        elif t == "table":
            rows = b.get("rows")
            if not isinstance(rows, list) or not rows:
                self.err("%s.rows must be a non-empty array" % path)
            else:
                for r, row in enumerate(rows):
                    cells = row.get("cells") if isinstance(row, dict) else None
                    if not isinstance(cells, list) or not cells:
                        self.err("%s.rows[%d].cells must be a non-empty array" % (path, r))
                        continue
                    rcov = covered or bool(row.get("sources"))
                    if row.get("sources"):
                        self.check_sources("%s.rows[%d]" % (path, r), row)
                    for c, cell in enumerate(cells):
                        cb = cell.get("blocks") if isinstance(cell, dict) else None
                        if not isinstance(cb, list) or not cb:
                            self.err("%s.rows[%d].cells[%d].blocks must be a non-empty array" % (path, r, c))
                            continue
                        hdr = cell.get("header") or (r == 0 and all(isinstance(x, dict) and x.get("header") for x in cells))
                        for k, sb in enumerate(cb):
                            text += self.block(sb, "%s.rows[%d].cells[%d].blocks[%d]" % (path, r, c, k),
                                               rcov or bool(hdr), count) + " "
        elif t in ("blockquote", "quote", "callout"):
            inner = b.get("blocks")
            if t == "callout" and b.get("tone") not in TONES:
                self.err("%s.tone must be one of %s" % (path, sorted(TONES)))
            if not isinstance(inner, list) or not inner:
                self.err("%s.blocks must be a non-empty array" % path)
            else:
                for i, sb in enumerate(inner):
                    if t in ("blockquote", "quote") and isinstance(sb, dict) and sb.get("type") != "paragraph":
                        self.err("%s.blocks[%d] only paragraph blocks are allowed inside %s" % (path, i, t))
                        continue
                    text += self.block(sb, "%s.blocks[%d]" % (path, i), covered or t == "quote", count) + " "
            if t == "quote":
                sid = b.get("source")
                if not sid:
                    self.err("%s.source missing (a quote must name its source id)" % path)
                elif sid not in self.source_ids:
                    self.err("%s.source unknown source id %r" % (path, sid))
                else:
                    for i, sb in enumerate(inner or []):
                        for j, r in enumerate(sb.get("inlines") or [] if isinstance(sb, dict) else []):
                            for mk in r.get("marks") or [] if isinstance(r, dict) else []:
                                if isinstance(mk, dict) and mk.get("type") not in ("bold", "italic"):
                                    self.err("%s.blocks[%d].inlines[%d]: only bold and italic marks inside a quote" % (path, i, j))
                    src = self.source_text.get(sid)
                    if src is not None and re.sub(r"\s+", " ", text).strip().lower() not in re.sub(r"\s+", " ", src).lower():
                        self.err("%s: quote text not found in source %r" % (path, sid))
        elif t == "kpiGrid":
            items = b.get("items")
            if not isinstance(items, list) or not items:
                self.err("%s.items must be a non-empty array" % path)
            else:
                for i, it in enumerate(items):
                    if not isinstance(it, dict) or "label" not in it or "value" not in it:
                        self.err("%s.items[%d] needs label and value" % (path, i))
                        continue
                    self.check_sources("%s.items[%d]" % (path, i), it)
                    if not (covered or it.get("sources")):
                        msg = "%s.items[%d]: KPI %r has no sources" % (path, i, it.get("label"))
                        (self.errors if self.require_sources else self.warnings).append(msg)
                    text += "%s %s %s " % (it.get("label"), it.get("value"), it.get("unit", ""))
        elif t == "code":
            if "content" not in b:
                self.err("%s.content missing" % path)
            return ""
        elif t == "math":
            if "latex" not in b:
                self.err("%s.latex missing" % path)
        elif t == "figure":
            img = b.get("img")
            if not isinstance(img, dict) or not img.get("src"):
                self.err("%s.img.src missing" % path)
            elif re.match(r"^(?:[a-z][a-z0-9+.-]*:)?//|^data:|^javascript:", str(img["src"]), re.I):
                self.warnings.append("%s.img.src is remote or inline; renderers only embed local files" % path)
        if count and t in ("paragraph", "list", "table", "blockquote", "quote", "callout", "kpiGrid"):
            if t in ("paragraph", "kpiGrid"):
                self.words += words(text)
        return text


def validate_chapter(ch, source_ids=None, source_text=None, budget=None, require_sources=False,
                     tolerance=0.0) -> dict:
    """Return {ok, errors, warnings, words}. budget: {min, max, target}."""
    chk = Checker(set(source_ids or []), source_text, require_sources)
    if not isinstance(ch, dict):
        return {"ok": False, "errors": ["chapter must be an object"], "warnings": [], "words": 0}
    for f in ("chapterId", "title", "anchor", "order", "blocks"):
        if f not in ch:
            chk.err("missing chapter.%s" % f)
    local = ch.get("sources") or []
    if not isinstance(local, list):
        chk.err("chapter.sources must be an array")
        local = []
    for i, s in enumerate(local):
        if not isinstance(s, dict) or not s.get("id") or not s.get("title"):
            chk.err("chapter.sources[%d] needs id and title" % i)
        else:
            chk.source_ids.add(s["id"])
            if s.get("text"):
                chk.source_text[s["id"]] = s["text"]
    blocks = ch.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        chk.err("chapter.blocks must be a non-empty array")
    else:
        for i, b in enumerate(blocks):
            chk.block(b, "blocks[%d]" % i)
    if ch.get("noSourcesNeeded"):
        chk.errors = [e for e in chk.errors if "without sources" not in e and "has no sources" not in e]
        chk.warnings = []
    # a chapter that is only a heading is not a chapter
    if isinstance(blocks, list) and blocks and chk.words == 0 and not chk.errors:
        chk.err("chapter has no body text")
    if budget:
        lo, hi = budget.get("min"), budget.get("max")
        if lo and chk.words < lo * (1 - tolerance):
            chk.err("word count %d below budget minimum %d" % (chk.words, lo))
        if hi and chk.words > hi * (1 + tolerance):
            chk.err("word count %d above budget maximum %d" % (chk.words, hi))
    return {"ok": not chk.errors, "errors": chk.errors, "warnings": chk.warnings, "words": chk.words}


# ---------------------------------------------------------------- template outline

def parse_outline(md: str) -> list:
    """Chapters = headings of the chapter level, or top-level list items when the template has no headings.

    With '#' and '##' headings, a single leading '#' is the report title and '##' lines are chapters;
    with only '#' headings those are chapters. List items and deeper headings become the outline."""
    heads = [len(m.group(1)) for m in re.finditer(r"^(#{1,6})[ \t]+\S", md, re.M)]
    ch_level = 0
    if heads:
        ch_level = 2 if (heads[0] == 1 and heads.count(1) == 1 and 2 in heads) else min(heads)
    chapters, used = [], set()
    for raw in md.splitlines():
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        s = raw.strip()
        m = re.fullmatch(r"(#{1,6})[ \t]+(.+)", s)
        if m:
            level, title = len(m.group(1)), m.group(2)
            if heads and level < ch_level:
                continue
            is_ch = level == ch_level
        else:
            m = re.fullmatch(r"[-*+][ \t]+(.+)", s) or re.fullmatch(r"(\d+(?:\.\d+)*[.)]?[ \t]+.+)", s)
            if not m:
                continue
            title, is_ch = m.group(1), (not heads and indent <= 1)
        title = re.sub(r"[*_`]", "", title).strip()
        nm = re.match(r"^(\d+(?:\.\d+)*)[.)]?[ \t]+(.*)$", title)
        number, label = (nm.group(1), nm.group(2)) if nm else ("", title)
        if is_ch:
            slug = slugify(("%s-%s" % (number, label)) if number else label)
            base, n = slug, 2
            while slug in used:
                slug, n = "%s-%d" % (base, n), n + 1
            used.add(slug)
            i = len(chapters) + 1
            chapters.append({"chapterId": "S%d" % i, "title": label, "number": number, "slug": slug,
                             "anchor": "section-%d" % i, "order": i * 10, "outline": []})
        elif chapters:
            chapters[-1]["outline"].append(label)
    return chapters


# ---------------------------------------------------------------- run directory

def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_chapter_file(path):
    with open(path, encoding="utf-8") as f:
        data, _ = parse_json_lenient(f.read())
    return normalize_chapter(data)


def meta_sources(run: Path):
    ids, texts = set(), {}
    p = run / "meta.json"
    if p.exists():
        for s in load_json(p).get("sources") or []:
            if isinstance(s, dict) and s.get("id"):
                ids.add(s["id"])
                if s.get("text"):
                    texts[s["id"]] = s["text"]
                elif s.get("path") and (run / s["path"]).is_file():
                    texts[s["id"]] = (run / s["path"]).read_text(encoding="utf-8", errors="replace")
    return ids, texts


def budget_for(plan, cid):
    for c in plan.get("chapters") or []:
        if c.get("chapterId") == cid:
            tw = c.get("targetWords")
            return {"target": tw, "min": c.get("minWords") or (int(tw * 0.8) if tw else None),
                    "max": c.get("maxWords") or (int(tw * 1.2) if tw else None)}
    return None


def chapter_files(run: Path):
    d = run / "chapters"
    return sorted(d.glob("*.json")) if d.is_dir() else []


def cmd_status(run: Path, require_sources=False, tolerance=0.0) -> dict:
    plan = load_json(run / "plan.json") if (run / "plan.json").exists() else {"chapters": []}
    ids, texts = meta_sources(run)
    by_id = {}
    for f in chapter_files(run):
        try:
            ch = load_chapter_file(f)
            by_id[ch.get("chapterId")] = (f, ch)
        except Exception as e:
            by_id["__bad__" + f.name] = (f, {"_error": str(e)})
    rows, total = [], 0
    for c in plan.get("chapters") or []:
        cid = c["chapterId"]
        if cid not in by_id:
            rows.append({"chapterId": cid, "title": c.get("title"), "status": "missing", "errors": []})
            continue
        f, ch = by_id[cid]
        res = validate_chapter(ch, ids, texts, budget_for(plan, cid), require_sources, tolerance)
        total += res["words"]
        rows.append({"chapterId": cid, "title": c.get("title"), "file": str(f), "status": "ok" if res["ok"] else "invalid",
                     "words": res["words"], "errors": res["errors"][:12], "warnings": res["warnings"][:6]})
    for k, (f, ch) in by_id.items():
        if k.startswith("__bad__"):
            rows.append({"chapterId": k, "file": str(f), "status": "invalid", "errors": [ch["_error"]]})
    return {"chapters": rows, "totalWords": total, "targetWords": plan.get("totalWords"),
            "ok": all(r["status"] == "ok" for r in rows) and bool(rows),
            "missing": [r["chapterId"] for r in rows if r["status"] == "missing"],
            "invalid": [r["chapterId"] for r in rows if r["status"] == "invalid"]}


def placeholder(c, reason):
    return {"chapterId": c["chapterId"], "title": c.get("title", c["chapterId"]), "anchor": c.get("anchor", slugify(c.get("title", ""))),
            "order": c.get("order", 0), "errorPlaceholder": True,
            "blocks": [{"type": "heading", "level": 2, "text": c.get("title", c["chapterId"]), "anchor": c.get("anchor", "x")},
                       {"type": "callout", "tone": "danger", "title": "Chapter not generated",
                        "blocks": [_para(reason)]}]}


def stitch(run: Path, allow_invalid=False, require_sources=False) -> dict:
    meta = load_json(run / "meta.json") if (run / "meta.json").exists() else {}
    plan = load_json(run / "plan.json") if (run / "plan.json").exists() else {"chapters": []}
    ids, texts = meta_sources(run)
    chapters, seen_ids, problems = [], set(), []
    for f in chapter_files(run):
        ch = load_chapter_file(f)
        res = validate_chapter(ch, ids, texts, None, require_sources)
        if not res["ok"]:
            problems.append("%s: %s" % (f.name, "; ".join(res["errors"][:3])))
            if not allow_invalid:
                continue
            ch = placeholder(ch if isinstance(ch, dict) and ch.get("chapterId") else {"chapterId": f.stem}, "Validation failed: " + res["errors"][0])
        chapters.append(ch)
        seen_ids.add(ch.get("chapterId"))
    for c in plan.get("chapters") or []:
        if c["chapterId"] not in seen_ids:
            problems.append("%s: missing chapter" % c["chapterId"])
            if allow_invalid:
                chapters.append(placeholder(c, "This chapter was not produced."))
    if problems and not allow_invalid:
        raise ValueError("stitch refused, fix first (or --allow-invalid): " + " | ".join(problems))
    order = {c["chapterId"]: i for i, c in enumerate(plan.get("chapters") or [])}
    chapters.sort(key=lambda c: (order.get(c.get("chapterId"), 10 ** 6), c.get("order", 0)))
    anchors, sources = set(), {}
    for s in meta.get("sources") or []:
        if isinstance(s, dict) and s.get("id"):
            sources[s["id"]] = {k: v for k, v in s.items() if k != "text"}
    plan_by_id = {c["chapterId"]: c for c in plan.get("chapters") or []}
    for i, ch in enumerate(chapters, 1):
        pc = plan_by_id.get(ch.get("chapterId"), {})
        a = pc.get("anchor") or ch.get("anchor") or "section-%d" % i
        base, n = a, 2
        while a in anchors:
            a, n = "%s-%d" % (base, n), n + 1
        anchors.add(a)
        ch["anchor"] = a
        if pc.get("number") and not ch.get("number"):
            ch["number"] = pc["number"]
        for s in ch.get("sources") or []:
            if s["id"] in sources and sources[s["id"]].get("title") != s.get("title"):
                problems.append("source id %s defined twice with different titles" % s["id"])
            sources.setdefault(s["id"], {k: v for k, v in s.items() if k != "text"})
    return {"version": IR_VERSION, "metadata": dict(meta, generatedAt=datetime.datetime.now(datetime.timezone.utc).isoformat(), **{}),
            "chapters": chapters, "sources": list(sources.values()), "warnings": problems}


# ---------------------------------------------------------------- rendering

def run_text(r):
    return str(r.get("text", ""))


def inl_md(runs):
    out = ""
    for r in runs or []:
        t = run_text(r)
        for mk in r.get("marks") or []:
            ty = mk.get("type")
            if ty == "bold":
                t = "**%s**" % t
            elif ty == "italic":
                t = "*%s*" % t
            elif ty == "code":
                t = "`%s`" % t
            elif ty == "strike":
                t = "~~%s~~" % t
            elif ty == "link" and mk.get("href"):
                t = "[%s](%s)" % (t, mk["href"])
            elif ty == "math":
                t = "$%s$" % t
        out += t
    return out


def plain(b) -> str:
    if not isinstance(b, dict):
        return ""
    t = b.get("type")
    if t == "paragraph":
        return "".join(run_text(r) for r in b.get("inlines") or [])
    if t == "list":
        return " ".join(plain(x) for it in b.get("items") or [] for x in it)
    if t == "table":
        return " ".join(plain(x) for r in b.get("rows") or [] for c in r.get("cells") or [] for x in c.get("blocks") or [])
    if t in ("blockquote", "quote", "callout"):
        return " ".join(plain(x) for x in b.get("blocks") or [])
    if t == "heading":
        return b.get("text", "")
    return ""


def src_ref(b):
    s = b.get("sources") or ([b["source"]] if b.get("source") else [])
    return " [src: %s]" % ", ".join(s) if s else ""


def block_md(b, ctx, depth=0):
    t = b.get("type")
    ref = src_ref(b) if ctx.get("refs") else ""
    if t == "heading":
        return "#" * min(6, max(2, b.get("level", 2))) + " " + b.get("text", "")
    if t == "paragraph":
        return inl_md(b.get("inlines")) + ref
    if t == "list":
        lines = []
        for i, it in enumerate(b.get("items") or []):
            body = "\n".join(block_md(x, ctx, depth + 1) for x in it).splitlines() or [""]
            mark = "%d." % (i + 1) if b.get("listType") == "ordered" else ("- [ ]" if b.get("listType") == "task" else "-")
            lines.append("%s%s %s" % ("  " * depth, mark, body[0]))
            lines.extend("%s  %s" % ("  " * depth, x) for x in body[1:])
        return "\n".join(lines) + ("\n\n" + ref.strip() if ref else "")
    if t == "table":
        rows = [[" ".join(block_md(x, ctx) for x in c.get("blocks") or []).replace("|", "\\|").replace("\n", " ")
                 for c in r.get("cells") or []] for r in b.get("rows") or []]
        if not rows:
            return ""
        n = max(len(r) for r in rows)
        rows = [r + [""] * (n - len(r)) for r in rows]
        out = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * n]
        out += ["| " + " | ".join(r) + " |" for r in rows[1:]]
        if b.get("caption"):
            out.append("\n*%s*" % b["caption"])
        return "\n".join(out) + ("\n\n" + ref.strip() if ref else "")
    if t in ("blockquote", "quote"):
        body = "\n\n".join(block_md(x, ctx) for x in b.get("blocks") or [])
        q = "\n".join("> " + l for l in body.splitlines())
        if t == "quote" and b.get("source"):
            q += "\n>\n> -- %s" % ctx["src_title"].get(b["source"], b["source"])
        return q
    if t == "callout":
        head = "**%s**" % (b.get("title") or b.get("tone", "note").title())
        body = "\n\n".join(block_md(x, ctx) for x in b.get("blocks") or [])
        return "\n".join("> " + l for l in ("%s\n\n%s" % (head, body)).splitlines()) + ref
    if t == "kpiGrid":
        rows = ["| Metric | Value | Change |", "|---|---|---|"]
        for it in b.get("items") or []:
            rows.append("| %s | %s %s | %s |" % (it.get("label", ""), it.get("value", ""), it.get("unit", ""), it.get("delta", "")))
        return "\n".join(rows) + ("\n\n" + ref.strip() if ref else "")
    if t == "code":
        return "```%s\n%s\n```" % (b.get("lang", ""), b.get("content", ""))
    if t == "math":
        return "$$\n%s\n$$" % b.get("latex", "")
    if t == "figure":
        return "![%s](%s)\n\n*%s*" % (b.get("img", {}).get("alt", ""), b.get("img", {}).get("src", ""), b.get("caption", "")) if b.get("caption") else \
            "![%s](%s)" % (b.get("img", {}).get("alt", ""), b.get("img", {}).get("src", ""))
    if t == "hr":
        return "---"
    if t == "toc":
        return ctx["toc_md"]
    return ""


def doc_ctx(doc, refs=True):
    return {"refs": refs, "src_title": {s["id"]: s.get("title", s["id"]) for s in doc.get("sources") or []}, "toc_md": ""}


def chap_title(ch):
    return ("%s. %s" % (ch["number"], ch["title"])) if ch.get("number") and not str(ch["title"]).startswith(str(ch["number"])) else ch["title"]


def render_md(doc, refs=True) -> str:
    ctx = doc_ctx(doc, refs)
    meta = doc.get("metadata") or {}
    ctx["toc_md"] = "\n".join("%d. [%s](#%s)" % (i, chap_title(c), c["anchor"]) for i, c in enumerate(doc["chapters"], 1))
    parts = ["# " + (meta.get("title") or "Report")]
    if meta.get("subtitle"):
        parts.append("*%s*" % meta["subtitle"])
    byline = " | ".join(str(x) for x in (meta.get("author"), meta.get("date")) if x)
    if byline:
        parts.append(byline)
    if not any(b.get("type") == "toc" for c in doc["chapters"] for b in c["blocks"]):
        parts.append("## Contents\n\n" + ctx["toc_md"])
    for ch in doc["chapters"]:
        blocks = ch["blocks"]
        if blocks and blocks[0].get("type") == "heading" and blocks[0].get("level", 2) <= 2:
            blocks = blocks[1:]
        parts.append("<a id=\"%s\"></a>\n\n## %s" % (ch["anchor"], chap_title(ch)))
        parts.extend(x for x in (block_md(b, ctx) for b in blocks) if x)
    if doc.get("sources"):
        rows = ["## Sources", "", "| ID | Title | Kind | Date | Confidence |", "|---|---|---|---|---|"]
        for s in doc["sources"]:
            rows.append("| %s | %s | %s | %s | %s |" % (s.get("id"), s.get("title", ""), s.get("kind", ""), s.get("date", ""), s.get("confidence", "")))
        parts.append("\n".join(rows))
    return "\n\n".join(parts).strip() + "\n"


CSS = """:root{--bg:#fff;--fg:#1d2330;--mut:#5b6475;--line:#d9dde5;--acc:#1f4fa3;--soft:#f3f5f9}
@media (prefers-color-scheme:dark){:root{--bg:#14171d;--fg:#e6e9ef;--mut:#9aa3b2;--line:#2d3340;--acc:#7aa7ff;--soft:#1c212a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif}
.wrap{max-width:1080px;margin:0 auto;padding:24px 16px;display:grid;grid-template-columns:240px 1fr;gap:32px}
nav{position:sticky;top:16px;align-self:start;font-size:14px;max-height:90vh;overflow:auto}nav a{display:block;color:var(--mut);text-decoration:none;padding:4px 0}nav a:hover{color:var(--acc)}
main{min-width:0}h1{font-size:2rem;margin:0 0 4px}h2{font-size:1.5rem;margin:2.2em 0 .6em;border-bottom:1px solid var(--line);padding-bottom:.2em}h3{font-size:1.2rem}
.sub{color:var(--mut);margin:0 0 4px}table{border-collapse:collapse;width:100%;margin:1em 0;font-size:.95em}th,td{border:1px solid var(--line);padding:6px 10px;text-align:left;vertical-align:top}th{background:var(--soft)}
blockquote{margin:1em 0;padding:.2em 1em;border-left:4px solid var(--acc);background:var(--soft)}blockquote footer{color:var(--mut);font-size:.9em}
.callout{margin:1em 0;padding:.6em 1em;border-left:4px solid var(--acc);background:var(--soft);border-radius:4px}.callout.warning{border-color:#c98a00}.callout.danger{border-color:#c0392b}.callout.success{border-color:#2e8b57}
.callout .t{font-weight:600}.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:1em 0}.kpi{border:1px solid var(--line);border-radius:6px;padding:10px;background:var(--soft)}
.kpi .v{font-size:1.5rem;font-weight:600}.kpi .l{color:var(--mut);font-size:.85rem}.src{color:var(--mut);font-size:.8em}pre{background:var(--soft);padding:10px;overflow:auto;border-radius:4px}code{font-family:ui-monospace,Menlo,monospace;font-size:.9em}
figure{margin:1em 0}img{max-width:100%;height:auto}
@media (max-width:800px){.wrap{display:block}nav{position:static;margin-bottom:16px}}
@media print{.wrap{display:block;max-width:none}nav{display:none}h2{break-after:avoid}table,figure,pre,blockquote{break-inside:avoid}a{color:inherit}}
@page{size:A4;margin:20mm}"""


def esc(s):
    return htmllib.escape(str(s), quote=True)


def inl_html(runs):
    out = ""
    for r in runs or []:
        t = esc(run_text(r))
        for mk in r.get("marks") or []:
            ty = mk.get("type")
            tag = {"bold": "strong", "italic": "em", "underline": "u", "strike": "s", "code": "code", "highlight": "mark",
                   "subscript": "sub", "superscript": "sup"}.get(ty)
            if tag:
                t = "<%s>%s</%s>" % (tag, t, tag)
            elif ty == "link" and SAFE_URL_RE.match(str(mk.get("href", ""))):
                t = '<a href="%s">%s</a>' % (esc(mk["href"]), t)
        out += t
    return out


def block_html(b, ctx):
    t = b.get("type")
    ref = ""
    if ctx.get("refs") and (b.get("sources") or b.get("source")):
        ref = ' <span class="src">[%s]</span>' % esc(", ".join(b.get("sources") or [b.get("source")]))
    if t == "heading":
        return "<h%d>%s</h%d>" % (min(6, max(3, b.get("level", 3))), esc(b.get("text", "")), min(6, max(3, b.get("level", 3))))
    if t == "paragraph":
        return "<p>%s%s</p>" % (inl_html(b.get("inlines")), ref)
    if t == "list":
        tag = "ol" if b.get("listType") == "ordered" else "ul"
        lis = "".join("<li>%s</li>" % "".join(block_html(x, ctx) if x.get("type") != "paragraph" else inl_html(x.get("inlines")) for x in it)
                      for it in b.get("items") or [])
        return "<%s>%s</%s>%s" % (tag, lis, tag, ref and "<p>%s</p>" % ref)
    if t == "table":
        rows = b.get("rows") or []
        out = "<table>"
        if b.get("caption"):
            out += "<caption>%s</caption>" % esc(b["caption"])
        for r in rows:
            cells = r.get("cells") or []
            hdr = all(c.get("header") for c in cells) and cells
            out += "<tr>" + "".join("<%s>%s</%s>" % ("th" if hdr else "td", "".join(
                inl_html(x.get("inlines")) if x.get("type") == "paragraph" else block_html(x, ctx) for x in c.get("blocks") or []),
                "th" if hdr else "td") for c in cells) + "</tr>"
        return out + "</table>" + (ref and "<p>%s</p>" % ref)
    if t in ("blockquote", "quote"):
        foot = ""
        if t == "quote" and b.get("source"):
            foot = "<footer>%s</footer>" % esc(ctx["src_title"].get(b["source"], b["source"]))
        return "<blockquote>%s%s</blockquote>" % ("".join(block_html(x, ctx) for x in b.get("blocks") or []), foot)
    if t == "callout":
        return '<div class="callout %s">%s%s%s</div>' % (esc(b.get("tone", "info")), '<div class="t">%s</div>' % esc(b["title"]) if b.get("title") else "",
                                                        "".join(block_html(x, ctx) for x in b.get("blocks") or []), ref)
    if t == "kpiGrid":
        return '<div class="kpis">%s</div>' % "".join(
            '<div class="kpi"><div class="l">%s</div><div class="v">%s %s</div><div class="l">%s</div></div>' % (
                esc(i.get("label", "")), esc(i.get("value", "")), esc(i.get("unit", "")), esc(i.get("delta", ""))) for i in b.get("items") or [])
    if t == "code":
        return "<pre><code>%s</code></pre>" % esc(b.get("content", ""))
    if t == "math":
        return "<pre>%s</pre>" % esc(b.get("latex", ""))
    if t == "figure":
        src = str(b.get("img", {}).get("src", ""))
        if re.match(r"^(?:[a-z][a-z0-9+.-]*:)?//|^data:|^javascript:", src, re.I) and not ctx.get("remote"):
            return "<figure><p><em>[remote image omitted: %s]</em></p></figure>" % esc(b.get("img", {}).get("alt", ""))
        return '<figure><img src="%s" alt="%s">%s</figure>' % (esc(src), esc(b.get("img", {}).get("alt", "")),
                                                              "<figcaption>%s</figcaption>" % esc(b["caption"]) if b.get("caption") else "")
    if t == "hr":
        return "<hr>"
    if t == "toc":
        return ""
    return ""


def render_html(doc, refs=True, remote=False) -> str:
    ctx = doc_ctx(doc, refs)
    ctx["remote"] = remote
    meta = doc.get("metadata") or {}
    title = meta.get("title") or "Report"
    nav = "".join('<a href="#%s">%s</a>' % (esc(c["anchor"]), esc(chap_title(c))) for c in doc["chapters"])
    body = []
    for ch in doc["chapters"]:
        blocks = ch["blocks"]
        if blocks and blocks[0].get("type") == "heading" and blocks[0].get("level", 2) <= 2:
            blocks = blocks[1:]
        body.append('<section id="%s"><h2>%s</h2>%s</section>' % (esc(ch["anchor"]), esc(chap_title(ch)), "".join(block_html(b, ctx) for b in blocks)))
    if doc.get("sources"):
        rows = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % tuple(
            esc(s.get(k, "")) for k in ("id", "title", "kind", "date", "confidence")) for s in doc["sources"])
        body.append('<section id="sources"><h2>Sources</h2><table><tr><th>ID</th><th>Title</th><th>Kind</th><th>Date</th><th>Confidence</th></tr>%s</table></section>' % rows)
        nav += '<a href="#sources">Sources</a>'
    byline = " | ".join(esc(x) for x in (meta.get("author"), meta.get("date")) if x)
    return ('<!doctype html><html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            "<title>%s</title><style>%s</style></head><body><div class=\"wrap\"><nav>%s</nav><main><h1>%s</h1>%s%s%s</main></div></body></html>\n") % (
        esc(meta.get("language", "en")), esc(title), CSS, nav, esc(title),
        '<p class="sub">%s</p>' % esc(meta["subtitle"]) if meta.get("subtitle") else "", '<p class="sub">%s</p>' % byline if byline else "", "".join(body))


# ---- docx (minimal WordprocessingML, stdlib only)

def _dx_runs(runs):
    out = ""
    for r in runs or []:
        props = ""
        for mk in r.get("marks") or []:
            ty = mk.get("type")
            props += {"bold": "<w:b/>", "italic": "<w:i/>", "underline": '<w:u w:val="single"/>', "strike": "<w:strike/>",
                      "code": '<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/>', "subscript": '<w:vertAlign w:val="subscript"/>',
                      "superscript": '<w:vertAlign w:val="superscript"/>'}.get(ty, "")
        out += '<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % ("<w:rPr>%s</w:rPr>" % props if props else "", xesc(run_text(r)))
    return out


def _dx_p(inner, style=None, ind=0, extra=""):
    ppr = ""
    if style:
        ppr += '<w:pStyle w:val="%s"/>' % style
    ppr += extra
    if ind:
        ppr += '<w:ind w:left="%d"/>' % ind
    return "<w:p>%s%s</w:p>" % ("<w:pPr>%s</w:pPr>" % ppr if ppr else "", inner)


def _dx_text_p(text, **kw):
    return _dx_p('<w:r><w:t xml:space="preserve">%s</w:t></w:r>' % xesc(text), **kw)


def block_docx(b, ctx, ind=0):
    t = b.get("type")
    if t == "heading":
        return _dx_text_p(b.get("text", ""), style="Heading%d" % min(3, max(2, b.get("level", 2))))
    if t == "paragraph":
        return _dx_p(_dx_runs(b.get("inlines")), ind=ind)
    if t == "list":
        out = ""
        for i, it in enumerate(b.get("items") or []):
            lead = "%d. " % (i + 1) if b.get("listType") == "ordered" else ("[ ] " if b.get("listType") == "task" else "\u2022 ")
            first = True
            for x in it:
                if x.get("type") == "paragraph":
                    out += _dx_p(('<w:r><w:t xml:space="preserve">%s</w:t></w:r>' % xesc(lead) if first else "") + _dx_runs(x.get("inlines")), ind=ind + 360)
                else:
                    out += block_docx(x, ctx, ind + 360)
                first = False
        return out
    if t == "table":
        rows = ""
        for r in b.get("rows") or []:
            cells = r.get("cells") or []
            hdr = bool(cells) and all(c.get("header") for c in cells)
            rows += "<w:tr>%s</w:tr>" % "".join("<w:tc><w:tcPr><w:tcW w:w=\"0\" w:type=\"auto\"/>%s</w:tcPr>%s</w:tc>" % (
                '<w:shd w:val="clear" w:color="auto" w:fill="E8ECF3"/>' if hdr else "",
                "".join(block_docx(x, ctx) for x in c.get("blocks") or []) or "<w:p/>") for c in cells)
        cap = _dx_text_p(b["caption"]) if b.get("caption") else ""
        return '<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="0" w:type="auto"/></w:tblPr>%s</w:tbl><w:p/>%s' % (rows, cap)
    if t in ("blockquote", "quote"):
        out = "".join(block_docx(x, ctx, 540) for x in b.get("blocks") or [])
        if t == "quote" and b.get("source"):
            out += _dx_text_p("-- " + ctx["src_title"].get(b["source"], b["source"]), ind=540)
        return out
    if t == "callout":
        bd = '<w:pBdr><w:left w:val="single" w:sz="24" w:space="8" w:color="1F4FA3"/></w:pBdr>'
        head = _dx_p('<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">%s</w:t></w:r>' % xesc(b.get("title") or b.get("tone", "note").title()), ind=240, extra=bd)
        return head + "".join(_dx_p(_dx_runs(x.get("inlines")), ind=240, extra=bd) if x.get("type") == "paragraph" else block_docx(x, ctx, 240)
                              for x in b.get("blocks") or [])
    if t == "kpiGrid":
        return "".join(_dx_text_p(("%s: %s %s %s" % (i.get("label", ""), i.get("value", ""), i.get("unit", ""), i.get("delta", ""))).strip()) for i in b.get("items") or [])
    if t == "code":
        return "".join(_dx_p('<w:r><w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/><w:sz w:val="18"/></w:rPr><w:t xml:space="preserve">%s</w:t></w:r>' % xesc(l), ind=ind)
                       for l in (b.get("content", "").splitlines() or [""]))
    if t == "math":
        return _dx_text_p(b.get("latex", ""), ind=ind)
    if t == "figure":
        return _dx_text_p("[figure: %s]" % (b.get("caption") or b.get("img", {}).get("alt", "")))
    if t == "hr":
        return '<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="999999"/></w:pBdr></w:pPr></w:p>'
    return ""


def render_docx(doc, path: Path):
    ctx = doc_ctx(doc)
    meta = doc.get("metadata") or {}
    body = _dx_text_p(meta.get("title") or "Report", style="Title")
    if meta.get("subtitle"):
        body += _dx_text_p(meta["subtitle"], style="Subtitle")
    byline = " | ".join(str(x) for x in (meta.get("author"), meta.get("date")) if x)
    if byline:
        body += _dx_text_p(byline)
    body += _dx_text_p("Contents", style="Heading1")
    for i, c in enumerate(doc["chapters"], 1):
        body += _dx_text_p("%d. %s" % (i, chap_title(c)), ind=240)
    for ch in doc["chapters"]:
        blocks = ch["blocks"]
        if blocks and blocks[0].get("type") == "heading" and blocks[0].get("level", 2) <= 2:
            blocks = blocks[1:]
        body += '<w:p><w:r><w:br w:type="page"/></w:r></w:p>' + _dx_text_p(chap_title(ch), style="Heading1")
        body += "".join(block_docx(b, ctx) for b in blocks)
    if doc.get("sources"):
        body += _dx_text_p("Sources", style="Heading1")
        for s in doc["sources"]:
            body += _dx_text_p("[%s] %s (%s%s%s)" % (s.get("id"), s.get("title", ""), s.get("kind", ""),
                                                      ", " + str(s["date"]) if s.get("date") else "",
                                                      ", confidence " + str(s["confidence"]) if s.get("confidence") else ""))
    ns = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
    document = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document %s><w:body>%s<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>' % (ns, body)

    def sty(i, name, size, bold=True, color=None):
        return ('<w:style w:type="paragraph" w:styleId="%s"><w:name w:val="%s"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>'
                '<w:pPr><w:keepNext/><w:spacing w:before="240" w:after="120"/></w:pPr><w:rPr>%s<w:sz w:val="%d"/>%s</w:rPr></w:style>') % (
            i, name, "<w:b/>" if bold else "", size, '<w:color w:val="%s"/>' % color if color else "")
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
              '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/></w:rPr></w:rPrDefault>'
              '<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
              + sty("Title", "Title", 52) + sty("Subtitle", "Subtitle", 28, False, "5B6475") + sty("Heading1", "heading 1", 36, True, "1F4FA3")
              + sty("Heading2", "heading 2", 28, True, "1F4FA3") + sty("Heading3", "heading 3", 24)
              + '<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/><w:tblPr><w:tblBorders>'
              + "".join('<w:%s w:val="single" w:sz="4" w:space="0" w:color="999999"/>' % s for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
              + "</w:tblBorders><w:tblCellMar><w:left w:w=\"100\" w:type=\"dxa\"/><w:right w:w=\"100\" w:type=\"dxa\"/></w:tblCellMar></w:tblPr></w:style></w:styles>")
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
          '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    drels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", document)
        z.writestr("word/styles.xml", styles)
        z.writestr("word/_rels/document.xml.rels", drels)


def find_pdf_tool():
    env = os.environ.get("REPORT_PDF_TOOL")
    if env and os.path.isfile(env):
        return env
    here = Path(__file__).resolve()
    for up in (here.parents[2] / "skills" / "pdf-toolkit" / "scripts" / "html_to_pdf.py",):
        if up.is_file():
            return str(up)
    return None


def render_pdf(html_path: Path, pdf_path: Path):
    tool = find_pdf_tool()
    if tool:
        r = subprocess.run([sys.executable, tool, str(html_path), str(pdf_path)], capture_output=True, text=True, timeout=180)
        if r.returncode == 0 and pdf_path.exists():
            return True, "html_to_pdf.py"
        return False, (r.stderr or r.stdout).strip()[-300:]
    for cand in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "google-chrome", "chromium", "chromium-browser", "chrome"):
        if os.path.isfile(cand) or shutil.which(cand):
            r = subprocess.run([cand, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--print-to-pdf=%s" % pdf_path, html_path.resolve().as_uri()],
                               capture_output=True, text=True, timeout=180)
            if pdf_path.exists():
                return True, cand
            return False, r.stderr.strip()[-300:]
    return False, "no PDF tool: install the pdf-toolkit skill or a Chrome-family browser (or set REPORT_PDF_TOOL)"


def cmd_render(ir_path: Path, formats, out: Path, refs=True, remote=False) -> dict:
    doc = load_json(ir_path)
    out.mkdir(parents=True, exist_ok=True)
    stem = slugify((doc.get("metadata") or {}).get("title") or "report")
    res = {}
    if "md" in formats:
        (out / (stem + ".md")).write_text(render_md(doc, refs), encoding="utf-8")
        res["md"] = str(out / (stem + ".md"))
    if "html" in formats or "pdf" in formats:
        hp = out / (stem + ".html")
        hp.write_text(render_html(doc, refs, remote), encoding="utf-8")
        if "html" in formats:
            res["html"] = str(hp)
        if "pdf" in formats:
            ok, info = render_pdf(hp, out / (stem + ".pdf"))
            res["pdf"] = str(out / (stem + ".pdf")) if ok else {"skipped": info}
    if "docx" in formats:
        render_docx(doc, out / (stem + ".docx"))
        res["docx"] = str(out / (stem + ".docx"))
    return res


# ---------------------------------------------------------------- CLI

def collect(paths):
    files = []
    for p in map(Path, paths):
        files.extend(sorted(p.glob("*.json")) if p.is_dir() else [p])
    return files


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("outline"); s.add_argument("template")
    s = sub.add_parser("validate"); s.add_argument("paths", nargs="+")
    s.add_argument("--run", help="run dir (meta.json sources, plan.json budgets)"); s.add_argument("--budget", help="plan.json with budgets")
    s.add_argument("--require-sources", action="store_true"); s.add_argument("--tolerance", type=float, default=0.0)
    s = sub.add_parser("repair"); s.add_argument("path"); s.add_argument("--out"); s.add_argument("--run")
    s = sub.add_parser("status"); s.add_argument("run"); s.add_argument("--require-sources", action="store_true"); s.add_argument("--tolerance", type=float, default=0.0)
    s = sub.add_parser("stitch"); s.add_argument("run"); s.add_argument("--out"); s.add_argument("--allow-invalid", action="store_true"); s.add_argument("--require-sources", action="store_true")
    s = sub.add_parser("render"); s.add_argument("ir"); s.add_argument("--format", default="md,html"); s.add_argument("--out", default=".")
    s.add_argument("--no-source-refs", action="store_true"); s.add_argument("--allow-remote", action="store_true")
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "outline":
            print(json.dumps(parse_outline(Path(a.template).read_text(encoding="utf-8")), ensure_ascii=False, indent=1))
        elif a.cmd == "validate":
            run = Path(a.run) if a.run else None
            ids, texts = meta_sources(run) if run else (set(), {})
            plan = load_json(a.budget or (run / "plan.json")) if (a.budget or (run and (run / "plan.json").exists())) else {"chapters": []}
            results, ok = [], True
            for f in collect(a.paths):
                try:
                    ch = load_chapter_file(f)
                    r = validate_chapter(ch, ids, texts, budget_for(plan, ch.get("chapterId")), a.require_sources, a.tolerance)
                except Exception as e:
                    r = {"ok": False, "errors": ["cannot parse: %s" % e], "warnings": [], "words": 0}
                r["file"] = str(f)
                ok &= r["ok"]
                results.append(r)
            print(json.dumps({"ok": ok, "results": results}, ensure_ascii=False, indent=1))
            return 0 if ok else 1
        elif a.cmd == "repair":
            raw = Path(a.path).read_text(encoding="utf-8")
            data, notes = parse_json_lenient(raw)
            ch = normalize_chapter(data)
            out = Path(a.out or a.path)
            out.write_text(json.dumps(ch, ensure_ascii=False, indent=1), encoding="utf-8")
            ids, texts = meta_sources(Path(a.run)) if a.run else (set(), {})
            r = validate_chapter(ch, ids, texts)
            print(json.dumps(dict(r, file=str(out), notes=notes), ensure_ascii=False, indent=1))
            return 0 if r["ok"] else 1
        elif a.cmd == "status":
            r = cmd_status(Path(a.run), a.require_sources, a.tolerance)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            return 0 if r["ok"] else 1
        elif a.cmd == "stitch":
            run = Path(a.run)
            doc = stitch(run, a.allow_invalid, a.require_sources)
            out = Path(a.out or run / "document.json")
            out.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
            print(json.dumps({"ir": str(out), "chapters": len(doc["chapters"]), "warnings": doc["warnings"]}, ensure_ascii=False))
        elif a.cmd == "render":
            fm = [x.strip() for x in a.format.split(",") if x.strip()]
            print(json.dumps(cmd_render(Path(a.ir), fm, Path(a.out), not a.no_source_refs, a.allow_remote), ensure_ascii=False, indent=1))
        elif a.cmd == "selftest":
            return selftest()
    except (ValueError, OSError) as e:
        print(json.dumps({"error": str(e)}))
        return 2
    return 0


# ---------------------------------------------------------------- tests

def selftest() -> int:
    fails = []

    def check(name, cond):
        if not cond:
            fails.append(name)

    good = {"chapterId": "S1", "title": "Market", "anchor": "section-1", "order": 10,
            "sources": [{"id": "A", "title": "Acme annual report", "kind": "primary", "text": "Revenue grew a lot in the year."}],
            "blocks": [{"type": "paragraph", "text": "Revenue grew **12%** year on year.", "sources": ["A"]},
                       {"type": "quote", "source": "A", "text": "Revenue grew a lot"},
                       {"type": "table", "columns": ["Year", "Rev"], "rows": [["2024", "10 USD"]], "sources": ["A"]}]}
    ch = normalize_chapter(json.loads(json.dumps(good)))
    r = validate_chapter(ch, require_sources=True)
    check("good chapter passes", r["ok"] and r["words"] > 5)
    check("bold mark extracted", any(m["type"] == "bold" for x in ch["blocks"][0]["inlines"] for m in x.get("marks", [])))
    bad = normalize_chapter({"chapterId": "S1", "title": "T", "order": 1, "blocks": [{"type": "paragraph", "text": "Margin hit 45% in Q3."}]})
    check("unsourced number is an error when required", not validate_chapter(bad, require_sources=True)["ok"])
    check("unsourced number is a warning otherwise", validate_chapter(bad)["ok"] and validate_chapter(bad)["warnings"])
    q = json.loads(json.dumps(good)); q["blocks"][1]["source"] = "Z"
    check("unknown quote source rejected", not validate_chapter(normalize_chapter(q))["ok"])
    q = json.loads(json.dumps(good)); q["blocks"][1]["blocks"] = [{"type": "paragraph", "text": "Totally invented line"}]
    q["blocks"][1].pop("text", None)
    check("quote not in source rejected", any("not found in source" in e for e in validate_chapter(normalize_chapter(q))["errors"]))
    check("unknown block type rejected", not validate_chapter({"chapterId": "S", "title": "t", "anchor": "a", "order": 1, "blocks": [{"type": "swot"}]})["ok"])
    check("budget low", not validate_chapter(ch, budget={"min": 500, "max": 900})["ok"])
    check("budget high", not validate_chapter(ch, budget={"min": 1, "max": 3})["ok"])
    fixed, notes = parse_json_lenient('Here:\n```json\n{"chapter": {"a": [1,2,],}}\n```')
    check("trailing commas repaired", fixed == {"chapter": {"a": [1, 2]}})
    fixed, _ = parse_json_lenient('{"a": {"b": [1, 2')
    check("truncated JSON balanced", fixed == {"a": {"b": [1, 2]}})
    secs = parse_outline("# Title\n\n## 1. Intro\n- scope\n## 2. Findings\n  - detail\n")
    check("outline parse", [s["title"] for s in secs] == ["Intro", "Findings"] and secs[1]["outline"] == ["detail"])
    with tempfile.TemporaryDirectory() as td:
        run = Path(td)
        (run / "chapters").mkdir()
        (run / "meta.json").write_text(json.dumps({"title": "Acme Report", "author": "A. Writer", "sources": [{"id": "A", "title": "Acme annual report", "kind": "primary"}]}))
        (run / "plan.json").write_text(json.dumps({"totalWords": 40, "chapters": [
            {"chapterId": "S1", "title": "Market", "anchor": "section-1", "order": 10, "targetWords": 20, "minWords": 5, "maxWords": 60},
            {"chapterId": "S2", "title": "Outlook", "anchor": "section-2", "order": 20, "targetWords": 20}]}))
        (run / "chapters" / "010-market.json").write_text("```json\n" + json.dumps({"chapter": good}) + "\n```")
        st = cmd_status(run)
        check("status: S2 missing", st["missing"] == ["S2"] and not st["ok"])
        try:
            stitch(run)
            check("stitch refuses incomplete", False)
        except ValueError:
            pass
        doc = stitch(run, allow_invalid=True)
        check("placeholder inserted", doc["chapters"][1].get("errorPlaceholder"))
        (run / "chapters" / "020-outlook.json").write_text(json.dumps({"chapterId": "S2", "title": "Outlook", "order": 20, "blocks": [
            {"type": "paragraph", "text": "Outlook is stable. <script>alert(1)</script> [x](javascript:alert(1))"},
            {"type": "callout", "tone": "warning", "title": "Risk", "text": "Supply risk remains."},
            {"type": "kpiGrid", "items": [{"label": "ARR", "value": "5", "unit": "M USD", "sources": ["A"]}]},
            {"type": "list", "ordered": True, "items": ["one", "two"]}]}))
        st = cmd_status(run)
        check("status ok after both", st["ok"])
        doc = stitch(run)
        irp = run / "document.json"
        irp.write_text(json.dumps(doc))
        res = cmd_render(irp, ["md", "html", "docx"], run / "out")
        h = Path(res["html"]).read_text()
        check("html escapes script", "<script>alert" not in h and "javascript:" not in h)
        check("html has toc and sources", 'href="#section-1"' in h and 'id="sources"' in h)
        md = Path(res["md"]).read_text()
        check("md has table and source ref", "| Year | Rev |" in md and "[src: A]" in md)
        with zipfile.ZipFile(res["docx"]) as z:
            import xml.etree.ElementTree as ET
            for n in ("word/document.xml", "word/styles.xml", "[Content_Types].xml"):
                ET.fromstring(z.read(n))
            check("docx has text", "Revenue grew" in z.read("word/document.xml").decode())
    if fails:
        print("FAILED: " + ", ".join(fails))
        return 1
    print("selftest ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
