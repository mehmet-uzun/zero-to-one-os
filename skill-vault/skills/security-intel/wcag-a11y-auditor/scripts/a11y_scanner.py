#!/usr/bin/env python3
"""Static WCAG 2.2 accessibility scanner for frontend source files (standard library only).

Scans .html, .htm, .jsx, .tsx, .vue, .svelte, .astro and .css files for violations that can be
seen in source: images, forms, headings, landmarks, keyboard, ARIA, focus styles, links,
tables, media and zoom. Tags may span several lines. It is a heuristic first pass: every
finding is a lead to confirm in the rendered page, and a clean run proves nothing about
keyboard behaviour, screen reader output, contrast or the WCAG 2.2 criteria that need a human.

Usage:
  python3 a11y_scanner.py PATH [--json] [--severity critical,serious]
                          [--baseline previous.json] [--output FILE]

Exit codes: 0 no findings, 1 critical or serious findings, 2 only moderate or minor findings,
3 usage error (path missing, unreadable baseline).
"""

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, asdict, field
from typing import Dict, List, Optional


@dataclass
class Finding:
    rule_id: str
    category: str
    severity: str          # critical | serious | moderate | minor
    message: str
    file: str
    line: int
    snippet: str
    wcag: str
    fix: str
    fix_class: str         # auto-safe | needs-human
    new: Optional[bool] = field(default=None)


SEVERITY_ORDER = {"critical": 0, "serious": 1, "moderate": 2, "minor": 3}
WEIGHTS = {"critical": 10, "serious": 5, "moderate": 2, "minor": 1}
SUPPORTED_EXTENSIONS = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".css"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", "out", "__pycache__", ".next", ".nuxt",
             ".svelte-kit", ".astro", "vendor", "coverage", "storybook-static"}
PAGE_FILE_NAMES = {"layout", "_app", "app", "_document", "+layout", "index", "root"}

VALID_ARIA_ATTRS = {
    "aria-activedescendant", "aria-atomic", "aria-autocomplete", "aria-braillelabel",
    "aria-brailleroledescription", "aria-busy", "aria-checked", "aria-colcount", "aria-colindex",
    "aria-colindextext", "aria-colspan", "aria-controls", "aria-current", "aria-describedby",
    "aria-description", "aria-details", "aria-disabled", "aria-dropeffect", "aria-errormessage",
    "aria-expanded", "aria-flowto", "aria-grabbed", "aria-haspopup", "aria-hidden", "aria-invalid",
    "aria-keyshortcuts", "aria-label", "aria-labelledby", "aria-level", "aria-live", "aria-modal",
    "aria-multiline", "aria-multiselectable", "aria-orientation", "aria-owns", "aria-placeholder",
    "aria-posinset", "aria-pressed", "aria-readonly", "aria-relevant", "aria-required",
    "aria-roledescription", "aria-rowcount", "aria-rowindex", "aria-rowindextext", "aria-rowspan",
    "aria-selected", "aria-setsize", "aria-sort", "aria-valuemax", "aria-valuemin", "aria-valuenow",
    "aria-valuetext",
}

# Native element -> implicit role that an explicit role attribute would only repeat.
IMPLICIT_ROLES = {
    "button": "button", "nav": "navigation", "main": "main", "header": "banner",
    "footer": "contentinfo", "aside": "complementary", "ul": "list", "ol": "list", "li": "listitem",
    "table": "table", "form": "form", "dialog": "dialog", "article": "article",
    "h1": "heading", "h2": "heading", "h3": "heading", "h4": "heading", "h5": "heading",
    "h6": "heading", "select": "listbox", "textarea": "textbox", "img": "img",
}

TAG_NAME_RE = re.compile(r"<([a-zA-Z][\w.-]*)")
MAX_TAG_LEN = 3000


def iter_tags(text: str):
    """Yield (name, attr_string, start, end) for each start tag; tags may span lines.

    A linear scan that tracks quotes and JSX brace depth, so `=>` inside an attribute
    expression does not end the tag. Things that only look like tags (`i<n;`) are skipped.
    """
    pos = 0
    n = len(text)
    while True:
        m = TAG_NAME_RE.search(text, pos)
        if not m:
            return
        start = m.start()
        i = m.end()
        pos = i
        if i < n and text[i] not in " \t\r\n/>":
            continue
        quote = None
        depth = 0
        limit = min(n, start + MAX_TAG_LEN)
        while i < limit:
            ch = text[i]
            if quote:
                if ch == quote:
                    quote = None
            elif ch in "\"'`" and (depth > 0 or ch != "`"):
                quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth = max(0, depth - 1)
            elif ch == ">" and depth == 0:
                break
            i += 1
        if i >= limit:
            continue
        attr = text[m.end():i]
        if attr.endswith("/"):
            attr = attr[:-1]
        yield m.group(1), attr, start, i + 1


ATTR_RE = re.compile(r"""([@:\w.-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|(\{(?:[^{}]|\{[^{}]*\})*\})|([^\s>]+))""")
BOOL_ATTR_RE = re.compile(r"(?:^|\s)([@:\w.-]+)(?=\s|$)")
BAD_LINK_TEXT = re.compile(r"<a\b[^>]*>\s*(click here|here|read more|more|link|this)\s*</a>", re.IGNORECASE)
FOCUSABLE_TAGS = {"a", "button", "input", "select", "textarea"}
LABELLED_INPUT_SKIP = {"hidden", "submit", "button", "reset", "image"}


def _value(v):
    """Normalise an attribute value: strip JSX braces and quotes around literals."""
    if v is True:
        return True
    s = str(v).strip()
    if s.startswith("{") and s.endswith("}"):
        s = s[1:-1].strip()
        if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'`":
            s = s[1:-1]
    return s


def parse_attrs(attr_str: str) -> Dict[str, object]:
    """Attribute dict with lower-cased names (JSX tabIndex -> tabindex, onClick -> onclick)."""
    result: Dict[str, object] = {}
    for m in ATTR_RE.finditer(attr_str):
        raw = next((g for g in m.groups()[1:] if g is not None), "")
        result[m.group(1).lower()] = _value(raw)
    rest = ATTR_RE.sub(" ", attr_str)
    for m in BOOL_ATTR_RE.finditer(rest):
        name = m.group(1).lower()
        if name not in result and not name.startswith("/") and not name.startswith("{"):
            result[name] = True
    return result


def _truthy(v) -> bool:
    return v is True or str(v).strip().lower() == "true"


class Source:
    def __init__(self, path: str, text: str):
        self.path = path
        self.text = text
        self.lines = text.splitlines()
        self._starts = [0]
        for i, ch in enumerate(text):
            if ch == "\n":
                self._starts.append(i + 1)
        base = os.path.splitext(os.path.basename(path))[0].lower()
        self.is_page = bool(re.search(r"<html\b|<body\b", text, re.I)) or base in PAGE_FILE_NAMES and not path.endswith(".css")

    def line_of(self, offset: int) -> int:
        lo, hi = 0, len(self._starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self._starts[mid] <= offset:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    def snippet(self, line: int) -> str:
        if 1 <= line <= len(self.lines):
            s = self.lines[line - 1].strip()
            return s[:120] + "..." if len(s) > 120 else s
        return ""


def F(src: Source, line: int, rule: str, cat: str, sev: str, msg: str, wcag: str, fix: str, fix_class: str) -> Finding:
    return Finding(rule, cat, sev, msg, src.path, line, src.snippet(line), wcag, fix, fix_class)


# --------------------------------------------------------------------------- tag-level rules

def tag_rules(src: Source, tag: str, attrs: dict, start: int, end: int, ids: set, label_fors: set) -> List[Finding]:
    out: List[Finding] = []
    ln = src.line_of(start)
    role = str(attrs.get("role", "")).lower()

    # Images
    if tag == "img":
        if "alt" not in attrs:
            out.append(F(src, ln, "img-alt-missing", "images", "critical", "<img> has no alt attribute",
                         "1.1.1 Non-text Content", "Describe the image's meaning in alt, or alt=\"\" if decorative.", "needs-human"))
        elif role in ("presentation", "none") and attrs.get("alt") not in ("", True):
            out.append(F(src, ln, "img-decorative-alt", "images", "minor",
                         "Image marked decorative (role=presentation) still has alt text",
                         "1.1.1 Non-text Content", "Set alt=\"\" on decorative images.", "auto-safe"))

    # Form controls
    if tag in ("input", "select", "textarea"):
        itype = str(attrs.get("type", "text")).lower()
        if not (tag == "input" and itype in LABELLED_INPUT_SKIP):
            named = any(k in attrs for k in ("aria-label", "aria-labelledby", "title"))
            before = src.text[:start]
            wrapped = before.rfind("<label") > before.rfind("</label")
            cid = attrs.get("id")
            if not named and not wrapped:
                if not cid:
                    hint = " (placeholder is not a label)" if "placeholder" in attrs else ""
                    out.append(F(src, ln, "form-control-no-label", "forms", "critical",
                                 "<%s> has no label, aria-label or aria-labelledby%s" % (tag, hint),
                                 "1.3.1 Info and Relationships; 4.1.2 Name, Role, Value",
                                 "Add a visible <label for> (htmlFor in JSX) or aria-labelledby pointing at visible text.", "needs-human"))
                elif isinstance(cid, str) and not cid.startswith(("{", "$")) and cid not in label_fors and "{" not in cid:
                    out.append(F(src, ln, "form-label-not-found", "forms", "serious",
                                 "<%s id=\"%s\"> has no <label for> in this file" % (tag, cid),
                                 "1.3.1 Info and Relationships",
                                 "Confirm a label exists in the rendered page; otherwise add one.", "needs-human"))

    # Buttons without a name (icon-only)
    if tag == "button" and not any(k in attrs for k in ("aria-label", "aria-labelledby", "title")):
        close = src.text.find("</button>", end)
        inner = src.text[end:close] if close != -1 else ""
        text_only = re.sub(r"<[^>]*>", "", inner)
        text_only = re.sub(r"\{[^{}]*\}", "x", text_only)  # JSX expressions may render text
        if close != -1 and not text_only.strip() and not re.search(r"\balt\s*=\s*[\"'{][^\"'}]", inner) \
                and not re.search(r"sr-only|visually-hidden", inner):
            out.append(F(src, ln, "button-no-name", "aria", "critical",
                         "Icon-only <button> has no accessible name",
                         "4.1.2 Name, Role, Value", "Add aria-label naming the action; mark the icon aria-hidden=\"true\".", "needs-human"))

    # Keyboard
    ti = attrs.get("tabindex")
    if ti not in (None, True):
        m = re.fullmatch(r"\s*(-?\d+)\s*", str(ti))
        if m and int(m.group(1)) > 0:
            out.append(F(src, ln, "keyboard-tabindex-positive", "keyboard", "serious",
                         "tabindex=%s overrides the natural tab order" % m.group(1),
                         "2.4.3 Focus Order", "Use tabindex=\"0\" (or fix the DOM order); only 0 and -1 are safe.", "auto-safe"))
    has_click = any(k in attrs for k in ("onclick", "@click", "v-on:click", "on:click", "(click)"))
    has_key = any(re.search(r"key(down|up|press)", k) for k in attrs)
    if tag in ("div", "span", "td", "li", "p", "section", "img", "svg") and has_click and not has_key:
        if role not in ("button", "link", "tab", "menuitem", "option", "checkbox", "switch"):
            out.append(F(src, ln, "keyboard-click-no-key", "keyboard", "critical",
                         "<%s> has a click handler but no role and no keyboard handler" % tag,
                         "2.1.1 Keyboard; 4.1.2 Name, Role, Value",
                         "Use <button> for actions or <a href> for navigation instead of a clickable <%s>." % tag, "needs-human"))
    if "autofocus" in attrs and tag not in ("input", "textarea", "select", "dialog"):
        out.append(F(src, ln, "keyboard-autofocus", "keyboard", "moderate",
                     "autofocus on <%s> moves focus unexpectedly" % tag, "3.2.1 On Focus",
                     "Remove autofocus; manage focus explicitly when content opens.", "needs-human"))

    # ARIA
    for key in attrs:
        if key.startswith("aria-") and key not in VALID_ARIA_ATTRS:
            out.append(F(src, ln, "aria-invalid-attr", "aria", "serious", "Unknown ARIA attribute: %s" % key,
                         "4.1.2 Name, Role, Value", "Remove it or replace it with a valid ARIA attribute.", "needs-human"))
    if _truthy(attrs.get("aria-hidden")):
        focusable_self = (tag in FOCUSABLE_TAGS and not (tag == "a" and "href" not in attrs)) or \
            (ti not in (None, True) and str(ti).strip() != "-1")
        if focusable_self:
            out.append(F(src, ln, "aria-hidden-focusable", "aria", "critical",
                         "aria-hidden=\"true\" on focusable <%s>" % tag, "4.1.2 Name, Role, Value",
                         "Remove aria-hidden, or remove the element from the tab order.", "needs-human"))
        else:
            close = src.text.find("</%s>" % tag, end)
            inner = src.text[end:close] if close != -1 else ""
            if re.search(r"<(a\s[^>]*href|button\b|input\b|select\b|textarea\b)|tabindex\s*=\s*[\"'{]?0", inner, re.I):
                out.append(F(src, ln, "aria-hidden-focusable-child", "aria", "critical",
                             "aria-hidden=\"true\" container has focusable descendants", "4.1.2 Name, Role, Value",
                             "Remove aria-hidden, or make the descendants inert (inert attribute or tabindex=\"-1\").", "needs-human"))
    for ref_attr in ("aria-labelledby", "aria-describedby", "aria-controls", "aria-errormessage"):
        val = attrs.get(ref_attr)
        if isinstance(val, str) and val and not re.search(r"[{}$`]", val):
            for ref in val.split():
                if ref not in ids:
                    out.append(F(src, ln, "aria-idref-missing", "aria", "moderate",
                                 "%s references id \"%s\" that is not in this file" % (ref_attr, ref),
                                 "1.3.1 Info and Relationships; 4.1.2 Name, Role, Value",
                                 "Point it at an existing id, or confirm the id is rendered elsewhere on the page.", "needs-human"))
    if role and IMPLICIT_ROLES.get(tag) == role and not (tag == "img" and "alt" not in attrs):
        out.append(F(src, ln, "aria-redundant-role", "aria", "minor",
                     "role=\"%s\" repeats the native semantics of <%s>" % (role, tag), "4.1.2 Name, Role, Value",
                     "Remove the redundant role attribute.", "auto-safe"))
    if tag == "a" and "href" in attrs and role == "link":
        out.append(F(src, ln, "aria-redundant-role", "aria", "minor", "role=\"link\" on <a href>",
                     "4.1.2 Name, Role, Value", "Remove the redundant role attribute.", "auto-safe"))

    # Links
    if tag == "a" and str(attrs.get("href", "")) == "#":
        out.append(F(src, ln, "link-empty-fragment", "links", "moderate", "Link with href=\"#\" acts as a button",
                     "2.4.4 Link Purpose; 4.1.2 Name, Role, Value",
                     "Use <button> for actions, or a real URL or #fragment for navigation.", "needs-human"))

    # Document language and zoom
    if tag == "html" and "lang" not in attrs:
        out.append(F(src, ln, "html-lang-missing", "language", "serious", "<html> has no lang attribute",
                     "3.1.1 Language of Page", "Add lang with the page's primary language, for example lang=\"en\".", "auto-safe"))
    if tag == "meta" and str(attrs.get("name", "")).lower() == "viewport":
        content = str(attrs.get("content", "")).replace(" ", "").lower()
        if "user-scalable=no" in content or "user-scalable=0" in content or re.search(r"maximum-scale=(1(\.0)?|0\.\d+)(,|$)", content):
            out.append(F(src, ln, "viewport-zoom-disabled", "zoom", "critical", "Viewport meta disables or limits zoom",
                         "1.4.4 Resize Text", "Remove user-scalable=no and maximum-scale.", "auto-safe"))

    # Media
    if tag in ("video", "audio"):
        close = src.text.find("</%s>" % tag, end)
        inner = src.text[end:close] if close != -1 else ""
        if "autoplay" in attrs and "controls" not in attrs and not _truthy(attrs.get("muted")) and "muted" not in attrs:
            out.append(F(src, ln, "media-autoplay-no-controls", "media", "serious",
                         "<%s> autoplays with sound and has no controls" % tag, "1.4.2 Audio Control",
                         "Add controls (or a visible pause button) and avoid autoplay with sound.", "needs-human"))
        if tag == "video" and not re.search(r"<track\b[^>]*kind\s*=\s*[\"'{]?(captions|subtitles)", inner, re.I):
            out.append(F(src, ln, "media-no-captions", "media", "critical", "<video> has no captions track",
                         "1.2.2 Captions (Prerecorded)", "Add <track kind=\"captions\" src=... srclang=...>.", "needs-human"))
    return out


# --------------------------------------------------------------------------- file-level rules

def file_rules(src: Source, tags: list) -> List[Finding]:
    out: List[Finding] = []
    text = src.text

    # Utility-class focus removal: focus:outline-none without a visible focus style in the same class list
    for m in re.finditer(r"class(?:Name)?\s*=\s*\{?\s*[\"'`]([^\"'`]*)", text):
        classes = m.group(1)
        if re.search(r"(^|\s)focus:outline-none(\s|$)", classes) and not re.search(r"focus(-visible)?:(ring|outline-\d|border|shadow)", classes):
            out.append(F(src, src.line_of(m.start()), "focus-outline-removed", "focus", "serious",
                         "focus:outline-none without a replacement focus style", "2.4.7 Focus Visible",
                         "Add a visible focus-visible style (ring or outline of at least 2px).", "auto-safe"))

    # Headings (structure of this file only)
    heads = [(int(t[0][1]), t[2]) for t in tags if re.fullmatch(r"h[1-6]", t[0])]
    if heads:
        levels = {h for h, _ in heads}
        if src.is_page and 1 not in levels:
            out.append(F(src, src.line_of(heads[0][1]), "heading-missing-h1", "headings", "moderate",
                         "Page has headings but no <h1>", "1.3.1 Info and Relationships; 2.4.6 Headings and Labels",
                         "Add one page-level <h1>.", "needs-human"))
        h1s = [o for h, o in heads if h == 1]
        if len(h1s) > 1:
            out.append(F(src, src.line_of(h1s[1]), "heading-multiple-h1", "headings", "minor",
                         "%d <h1> elements in one file" % len(h1s), "1.3.1 Info and Relationships",
                         "Keep one page-level <h1>; demote the rest.", "needs-human"))
        prev = 0
        for lvl, off in heads:
            if prev and lvl > prev + 1:
                out.append(F(src, src.line_of(off), "heading-skipped", "headings", "moderate",
                             "Heading level jumps from h%d to h%d" % (prev, lvl), "1.3.1 Info and Relationships",
                             "Use h%d, or restyle with CSS instead of picking a level for its size." % (prev + 1), "needs-human"))
            prev = lvl

    # Landmarks and bypass: only for page-level files (documents and layouts)
    if src.is_page:
        if not re.search(r"<main\b|role\s*=\s*[\"']main[\"']", text, re.I):
            out.append(F(src, 1, "landmark-no-main", "landmarks", "serious", "Page has no <main> landmark",
                         "1.3.1 Info and Relationships; 2.4.1 Bypass Blocks", "Wrap the primary content in <main>.", "needs-human"))
        if re.search(r"<nav\b|role\s*=\s*[\"']navigation[\"']", text, re.I) and \
                not re.search(r"href\s*=\s*[\"']#(main|content|main-content)[\"']|skip", text, re.I):
            out.append(F(src, 1, "landmark-no-skip-link", "landmarks", "moderate",
                         "Navigation precedes content but no skip link was found", "2.4.1 Bypass Blocks",
                         "Make \"Skip to main content\" the first focusable element.", "needs-human"))
        if re.search(r"<html\b", text, re.I) and not re.search(r"<title>\s*\S", text, re.I):
            out.append(F(src, 1, "page-title-missing", "landmarks", "serious", "Document has no non-empty <title>",
                         "2.4.2 Page Titled", "Add a <title> that names the page.", "needs-human"))

    # Radio and checkbox groups without fieldset
    groups = [m for m in re.finditer(r"type\s*=\s*[\"'{]?(radio|checkbox)", text, re.I)]
    if len(groups) > 1 and not re.search(r"<fieldset\b|role\s*=\s*[\"'](radiogroup|group)[\"']", text, re.I):
        out.append(F(src, src.line_of(groups[0].start()), "form-group-no-fieldset", "forms", "moderate",
                     "Radio or checkbox group without <fieldset>/<legend> or role=group", "1.3.1 Info and Relationships",
                     "Wrap the group in <fieldset> with a <legend>.", "needs-human"))

    # Links
    for m in re.finditer(r"<a\b([^>]*)>\s*</a>", text, re.I):
        if "aria-label" not in m.group(1):
            out.append(F(src, src.line_of(m.start()), "link-empty", "links", "critical", "Empty link with no accessible name",
                         "2.4.4 Link Purpose; 4.1.2 Name, Role, Value", "Add link text or aria-label.", "needs-human"))
    for m in BAD_LINK_TEXT.finditer(text):
        out.append(F(src, src.line_of(m.start()), "link-vague-text", "links", "serious",
                     "Link text \"%s\" does not describe its destination" % m.group(1), "2.4.4 Link Purpose",
                     "Write link text that makes sense out of context.", "needs-human"))

    # Tables
    for m in re.finditer(r"<table\b(.*?)</table>", text, re.I | re.DOTALL):
        body = m.group(1)
        line = src.line_of(m.start())
        if re.search(r"role\s*=\s*[\"'](presentation|none)[\"']", m.group(0)[:300]):
            continue  # layout table
        if "<th" not in body.lower():
            out.append(F(src, line, "table-no-headers", "tables", "serious", "<table> has no <th> header cells",
                         "1.3.1 Info and Relationships", "Use <th scope=\"col\"> or <th scope=\"row\"> for headers.", "needs-human"))
        if "<caption" not in body.lower() and "aria-label" not in m.group(0)[:300]:
            out.append(F(src, line, "table-no-caption", "tables", "minor", "<table> has no caption or aria-label",
                         "1.3.1 Info and Relationships", "Add a <caption> or aria-labelledby to name the table.", "needs-human"))
    return out


def css_rules(src: Source) -> List[Finding]:
    out: List[Finding] = []
    text = src.text
    has_focus_visible = ":focus-visible" in text
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", text):
        selector, body = m.group(1).strip(), m.group(2)
        if re.search(r"outline\s*:\s*(none|0)\b", body, re.I) and ":focus" in selector:
            if not re.search(r"box-shadow|border(-color)?\s*:|outline-color", body, re.I) and not has_focus_visible:
                out.append(F(src, src.line_of(m.start(2)), "focus-outline-removed", "focus", "serious",
                             "%s removes the outline with no replacement" % selector.splitlines()[-1].strip()[:60],
                             "2.4.7 Focus Visible", "Style :focus-visible with an outline of at least 2px and 3:1 contrast.", "auto-safe"))
        if re.search(r"background-image\s*:\s*url", body, re.I) and re.search(r"(?<![-\w])color\s*:", body, re.I):
            out.append(F(src, src.line_of(m.start(2)), "color-text-over-image", "color", "minor",
                         "Text colour set over a background image: contrast varies across the image",
                         "1.4.3 Contrast (Minimum)", "Measure contrast on the rendered page at the brightest area under the text; add a scrim if needed.", "needs-human"))
    return out


# --------------------------------------------------------------------------- engine

def scan_text(path: str, text: str) -> List[Finding]:
    src = Source(path, text)
    if path.lower().endswith(".css"):
        return css_rules(src)
    findings: List[Finding] = []
    ids = set(re.findall(r"\bid\s*=\s*[\"']([^\"']+)[\"']", text))
    label_fors = set(re.findall(r"<label\b[^>]*\b(?:for|htmlFor)\s*=\s*[\"'{]+([^\"'}]+)", text))
    tags = []
    for name, attr_str, start, end in iter_tags(text):
        tag = name.lower()
        attrs = parse_attrs(attr_str)
        tags.append((tag, attrs, start))
        findings.extend(tag_rules(src, tag, attrs, start, end, ids, label_fors))
    findings.extend(file_rules(src, tags))
    for m in re.finditer(r"<style\b[^>]*>(.*?)</style>", text, re.I | re.DOTALL):
        for f in css_rules(Source(path, m.group(1))):
            f.line += src.line_of(m.start(1)) - 1
            f.snippet = src.snippet(f.line)
            findings.append(f)
    return findings


def collect_files(path: str) -> List[str]:
    if os.path.isfile(path):
        return [path] if os.path.splitext(path)[1].lower() in SUPPORTED_EXTENSIONS else []
    files = []
    for root, dirs, names in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for n in names:
            if os.path.splitext(n)[1].lower() in SUPPORTED_EXTENSIONS:
                files.append(os.path.join(root, n))
    return sorted(files)


def detect_framework(path: str) -> str:
    cur = os.path.abspath(path if os.path.isdir(path) else os.path.dirname(path))
    for _ in range(6):
        pkg = os.path.join(cur, "package.json")
        if os.path.isfile(pkg):
            try:
                with open(pkg, encoding="utf-8") as fh:
                    data = json.load(fh)
            except (OSError, ValueError):
                return "unknown"
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            for name, label in (("next", "nextjs"), ("nuxt", "nuxt"), ("@sveltejs/kit", "sveltekit"), ("astro", "astro"),
                                ("@angular/core", "angular"), ("svelte", "svelte"), ("vue", "vue"), ("react", "react")):
                if name in deps:
                    return label
            return "javascript"
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return "html-or-unknown"


def finding_key(f: dict) -> str:
    return "%s|%s|%s" % (f["rule_id"], os.path.basename(f["file"]), f["snippet"])


def summarize(findings: List[Finding], files_scanned: int, framework: str) -> dict:
    by_sev = {s: 0 for s in SEVERITY_ORDER}
    for f in findings:
        by_sev[f.severity] += 1
    penalty = sum(WEIGHTS[f.severity] for f in findings)
    return {
        "files_scanned": files_scanned,
        "files_with_issues": len({f.file for f in findings}),
        "framework": framework,
        "total_issues": len(findings),
        "by_severity": by_sev,
        "auto_safe": sum(1 for f in findings if f.fix_class == "auto-safe"),
        "needs_human": sum(1 for f in findings if f.fix_class == "needs-human"),
        "weighted_score": max(0, 100 - penalty),
        "note": "Static source scan. Confirm each finding in the rendered page; keyboard, screen reader, "
                "contrast and most WCAG 2.2 criteria need the manual track.",
    }


def format_text(summary: dict, findings: List[Finding]) -> str:
    out = ["Static WCAG 2.2 scan", "=" * 40,
           "Files scanned: %d (framework: %s)" % (summary["files_scanned"], summary["framework"]),
           "Issues: %d  critical %d | serious %d | moderate %d | minor %d" % (
               summary["total_issues"], *[summary["by_severity"][s] for s in SEVERITY_ORDER]),
           "Fix class: %d auto-safe, %d need human input. Weighted score: %d/100" % (
               summary["auto_safe"], summary["needs_human"], summary["weighted_score"])]
    if "baseline" in summary:
        out.append("Against baseline: %d new, %d resolved" % (summary["baseline"]["new"], summary["baseline"]["resolved"]))
    out.append("")
    for f in sorted(findings, key=lambda x: (SEVERITY_ORDER[x.severity], x.file, x.line)):
        out.append("[%s] %s%s" % (f.severity.upper(), f.rule_id, " (new)" if f.new else ""))
        out.append("  %s:%d  WCAG %s" % (f.file, f.line, f.wcag))
        out.append("  %s" % f.message)
        if f.snippet:
            out.append("  code: %s" % f.snippet)
        out.append("  fix (%s): %s" % (f.fix_class, f.fix))
        out.append("")
    if not findings:
        out.append("No static findings. This does not mean the UI is accessible: run the manual track.")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Static WCAG 2.2 scanner for frontend source.")
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--severity", help="comma-separated severities to keep, e.g. critical,serious")
    ap.add_argument("--baseline", help="previous --json output; marks new findings and counts resolved ones")
    ap.add_argument("--output", help="also write the report to this file")
    args = ap.parse_args(argv)

    if not os.path.exists(args.path):
        print("error: path does not exist: %s" % args.path, file=sys.stderr)
        return 3
    files = collect_files(args.path)
    findings: List[Finding] = []
    for fp in files:
        try:
            with open(fp, encoding="utf-8", errors="replace") as fh:
                findings.extend(scan_text(fp, fh.read()))
        except OSError as exc:
            print("warning: cannot read %s: %s" % (fp, exc), file=sys.stderr)
    if args.severity:
        keep = {s.strip().lower() for s in args.severity.split(",")}
        findings = [f for f in findings if f.severity in keep]
    summary = summarize(findings, len(files), detect_framework(args.path))

    if args.baseline:
        try:
            with open(args.baseline, encoding="utf-8") as fh:
                prev = json.load(fh).get("findings", [])
        except (OSError, ValueError) as exc:
            print("error: cannot read baseline: %s" % exc, file=sys.stderr)
            return 3
        prev_keys = {finding_key(p) for p in prev}
        cur_keys = set()
        for f in findings:
            k = finding_key(asdict(f))
            cur_keys.add(k)
            f.new = k not in prev_keys
        summary["baseline"] = {"new": sum(1 for f in findings if f.new), "resolved": len(prev_keys - cur_keys)}

    if args.json:
        report = json.dumps({"summary": summary, "findings": [asdict(f) for f in findings]}, indent=1)
    else:
        report = format_text(summary, findings)
    print(report)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(report + "\n")

    sev = {f.severity for f in findings}
    if sev & {"critical", "serious"}:
        return 1
    if sev:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
