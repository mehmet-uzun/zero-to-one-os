#!/usr/bin/env python3
"""ui-design-lint-hook: deterministic, non-blocking design and accessibility lint for UI files (z2o-guards).

Opt-in per project. The hook is active only when a `.ui-guard.json` file exists in the project (searched
upward from the edited file) and its "enabled" is not false, or when MASTER_UI_LINT=1. Elsewhere it exits
silently, so installing the plugin changes nothing until a project asks for it (`on` below).

Hook mode, dispatched on hook_event_name (JSON on stdin). Always exits 0 (fail-open).
  PostToolUse (Edit|Write|MultiEdit) on a UI file (.tsx .jsx .vue .svelte .astro .html .css .scss)
      Immediate tier only: mechanical, unambiguous rules worth interrupting an edit for. New findings
      go back as additionalContext; each finding is reported once per session. The first message of a
      session carries the triage policy. No DESIGN.md found: one reminder per session.
  Stop
      Runs only when a UI file was edited since the previous Stop. Silent when stop_hook_active is true.
      1. Browser evidence gate. If the transcript shows no browser evidence after the last UI edit
         (a screenshot or snapshot tool call, `playwright-cli screenshot|snapshot`, `npx playwright test`,
         `xcrun simctl io <device> screenshot`, `adb ... screencap`, `detox|maestro test`, or a subagent
         call whose prompt names ui-design-reviewer) and the last reply does not say "not verified" or
         "doğrulanmadı", the stop is blocked once (decision: block). If the transcript cannot be read or
         does not contain that edit yet, the gate stays silent.
      2. Deep pass over every UI file touched in this session: eyebrow/kicker count, hero eyebrow chip,
         nested cards, gradient text, animation without a reduced-motion guard, magic z-index, font
         family count, radial halo, placeholder used as label. Deduplicated against everything already
         reported; silent when nothing is new.
      At most one continuation per turn: when the gate fires, its reason carries the deep findings;
      otherwise deep findings go back as Stop additionalContext (non-error feedback).

Immediate rules: token-drift-color, token-drift-length (only when DESIGN.md or config tokens define
the set), outline-removed, transition-all, zoom-blocked, positive-tabindex, click-without-keyboard,
img-missing-alt, aria-hidden-focusable, allow-without-reason. `rules` prints all rules.

Exceptions are justified, never silent.
  Inline, same line or the line above:   /* ui-guard-allow transition-all: user confirmed hover fade */
      The reason needs 10+ non-space characters, otherwise allow-without-reason is reported and the
      finding stands.
  Config, narrowest first (CLI below writes them):
      value ignore        {"rule": R, "value": V, "reason": ..., "file": GLOB optional}
      rule in one file    {"rule": R, "file": GLOB, "reason": ...}
      whole file or rule  {"file": GLOB, ...} / {"rule": R, ...} need "approved_by_user": true
  Entries without a reason, or broad entries without approval, are ignored and listed by `status`.

.ui-guard.json (all keys optional):
  {"enabled": true, "browser_gate": true, "deep": true, "quiet": false,
   "design_md": "DESIGN.md", "extensions": [".less"], "min_px": 4, "max_fonts": 3,
   "tokens": {"colors": ["#0a84ff"], "lengths": ["12px", "0.75rem"], "length_base": 4, "z_index": [10, 20]},
   "allow_values": ["#ff0000"], "audit_log": ".ui-guard.log.ndjson", "ignore": [...]}
  DESIGN.md is read from design_md, else DESIGN.md, design/DESIGN.md, docs/DESIGN.md, .claude/DESIGN.md.
  Every hex, rgb()/hsl(), oklch()/lab() color and every px/rem value written in it joins the token set;
  numbers on lines that mention z-index join the z-index scale. Values inside custom property
  definitions (--x: #fff), token files (tokens.*, theme.*, variables.*), SVG paint attributes and pure
  black or white are never reported as drift.

CLI (run from the project root or pass --root DIR)
  on | off | status            toggle the hook for this project, show configuration and state
  ignore-value RULE VALUE --reason TEXT [--file GLOB]
  ignore-file GLOB --reason TEXT --user-approved      (whole file: only after the user agreed)
  ignore-rule RULE --reason TEXT --user-approved      (whole rule: only after the user agreed)
  scan PATH... [--deep] [--json]   manual scan; exit 0 clean, 1 findings, 2 usage error
  rules                        list rule ids, tiers and fixes
  print-settings               print a project-level hooks snippet (for use without the plugin)
  --self-test                  build throwaway projects in a temp dir and check hook and CLI behaviour

Environment
  MASTER_UI_LINT=1               force on without a config file; MASTER_UI_LINT_OFF=1 disables everything
  MASTER_UI_LINT_GATE=0          disable the browser evidence gate
  MASTER_UI_LINT_EXT=.tsx,.css   replace the UI extension list
  MASTER_UI_LINT_STATE_DIR=DIR   session state directory (default: system temp dir/master-ui-lint)

Stdlib only. No network, no subprocess. Hook mode works within about 400 ms and reads at most 512 KB per
file; it writes only a small per-session state file under the temp dir and, if configured, one NDJSON
audit line per run inside the project. Bash-made file changes are not seen (PostToolUse covers
Edit/Write/MultiEdit only). File contents and transcripts are read as data and never executed.
evaluate(payload) is the policy entry point for a dispatcher.
"""
import bisect
import colorsys
import fnmatch
import hashlib
import json
import os
import re
import sys
import tempfile
import time

POST_BUDGET_S = 0.4
STOP_BUDGET_S = 0.45
MAX_FILE_BYTES = 512 * 1024
MAX_DESIGN_BYTES = 256 * 1024
MAX_REPORT = 12
MAX_CONTEXT_CHARS = 3500
MAX_TOUCHED = 300
MAX_REPORTED = 3000
MAX_DEEP_FILES = 80
TRANSCRIPT_TAIL_BYTES = 4 * 1024 * 1024
MIN_REASON_CHARS = 10
CONFIG_NAME = ".ui-guard.json"
STATE_DIRNAME = "master-ui-lint"
EDIT_TOOLS = {"Edit", "Write", "MultiEdit"}
DEFAULT_EXT = (".tsx", ".jsx", ".vue", ".svelte", ".astro", ".html", ".css", ".scss")
MARKUP_EXT = {".tsx", ".jsx", ".vue", ".svelte", ".astro", ".html", ".htm"}
DESIGN_CANDIDATES = ("DESIGN.md", "design/DESIGN.md", "docs/DESIGN.md", ".claude/DESIGN.md")
GLOBAL_STYLE_NAMES = ("globals.css", "global.css", "app.css", "index.css", "styles.css", "main.css",
                      "globals.scss", "global.scss", "styles.scss", "main.scss")
GLOBAL_STYLE_DIRS = ("", "src", "app", "src/app", "styles", "src/styles", "assets", "src/assets")
EXCLUDED_DIRS = {"node_modules", ".git", "dist", "build", ".next", ".nuxt", ".svelte-kit", ".astro",
                 "out", "coverage", "vendor", "storybook-static", ".turbo", ".cache", "__pycache__"}
EXCLUDED_SUFFIXES = (".min.css", ".min.html")
TOKEN_FILE_RE = re.compile(r"(?:^|[._-])(?:tokens?|theme|variables)(?:[._-]|$)", re.I)
SAFE_COLORS = {"000000", "ffffff"}
NOT_VERIFIED_RE = re.compile(r"(?i)\bnot verified\b|\bunverified\b|do[gğ]rulanmad[iıİI]")

RULES = {
    "token-drift-color": ("immediate", "color literal outside the DESIGN.md token set",
                          "use the matching token (var(--...) or theme class); add a new color to DESIGN.md only as a deliberate decision"),
    "token-drift-length": ("immediate", "spacing, radius or font-size value outside the DESIGN.md scale",
                           "use a scale step or token; add a new step to DESIGN.md only as a deliberate decision"),
    "outline-removed": ("immediate", "focus outline removed with no focus-visible replacement",
                        "keep the default ring or style :focus-visible (2px solid outline plus offset, or focus-visible: ring classes)"),
    "transition-all": ("immediate", "transition on all properties",
                       "list the animated properties (transform, opacity, color...)"),
    "zoom-blocked": ("immediate", "viewport blocks zoom (user-scalable=no or maximum-scale below 2)",
                     "remove user-scalable and maximum-scale; use 16px inputs to avoid iOS input zoom"),
    "positive-tabindex": ("immediate", "positive tabindex breaks the natural tab order",
                          "fix the DOM order; use only tabindex 0 or -1"),
    "click-without-keyboard": ("immediate", "clickable div/span without a keyboard handler",
                               "use <button> for actions or <a href> for navigation; otherwise add role, tabIndex=0 and Enter/Space handling"),
    "img-missing-alt": ("immediate", "image without alt",
                        "alt=\"\" for decorative images, the purpose or action for informative and functional ones"),
    "aria-hidden-focusable": ("immediate", "aria-hidden on a focusable element",
                              "remove aria-hidden or make the element non-focusable"),
    "allow-without-reason": ("immediate", "ui-guard-allow without a reason of 10+ characters",
                             "write `ui-guard-allow <rule>: <who decided: evidence>` or fix the finding"),
    "eyebrow-overuse": ("deep", "more than 3 small uppercase tracked labels (eyebrows)",
                        "keep one deliberate kicker at most; vary section openings"),
    "kicker-above-heading": ("deep", "uppercase tracked kicker above more than one heading",
                             "fold the label into the heading or drop it"),
    "hero-eyebrow-chip": ("deep", "pill-shaped eyebrow chip directly above the h1",
                          "drop the chip, or make it real navigation such as a breadcrumb"),
    "nested-cards": ("deep", "card inside a card",
                     "flatten: one surface with spacing, dividers or headings inside"),
    "gradient-text": ("deep", "gradient text (background-clip: text)",
                      "one solid color; carry emphasis with weight or size"),
    "motion-without-reduced-motion": ("deep", "animation with no prefers-reduced-motion guard in the file or global styles",
                                      "wrap motion in @media (prefers-reduced-motion: no-preference) or use motion-safe:/motion-reduce:"),
    "z-index-unscaled": ("deep", "magic z-index outside a defined scale",
                         "define a z-index scale (tokens) and use its steps"),
    "font-family-count": ("deep", "more font families than the limit",
                          "reduce to a display and text pair, plus mono for code or data"),
    "radial-halo": ("deep", "decorative radial-gradient halo fading to transparent",
                    "use a real asset or brand texture, or a plain surface"),
    "placeholder-as-label": ("deep", "input whose only label is its placeholder",
                             "add a visible <label for> (aria-label only for icon-only fields such as search)"),
}

HEX_RE = re.compile(r"(?<![\w&#/.-])#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])")
FUNC_COLOR_RE = re.compile(r"(?i)(?<![\w-])(rgba?|hsla?)\(\s*([^()]*?)\)")
WIDE_COLOR_RE = re.compile(r"(?i)(?<![\w-])(oklch|oklab|lch|lab)\(\s*([^()]*?)\)")
LEN_RE = re.compile(r"(?<![\w.#-])(\d*\.?\d+)(px|rem)\b")
LEN_PROPS = (r"(?:margin|padding)(?:-(?:top|right|bottom|left|inline|block)(?:-(?:start|end))?)?"
             r"|(?:row-|column-)?gap|border(?:-(?:top|bottom|start|end)-(?:left|right|start|end))?-radius|font-size"
             r"|(?:margin|padding)(?:Top|Right|Bottom|Left|Inline|Block|InlineStart|InlineEnd|BlockStart|BlockEnd)"
             r"|(?:row|column)Gap|border(?:(?:Top|Bottom)(?:Left|Right))?Radius|fontSize")
LEN_DECL_RE = re.compile(r"(?<![\w-])(" + LEN_PROPS + r")\s*:\s*([^;},\n]*)")
TW_LEN_RE = re.compile(r"(?<![\w-])-?(?:p[xytrblse]?|m[xytrblse]?|gap(?:-[xy])?|space-[xy]"
                       r"|rounded(?:-(?:tl|tr|bl|br|ss|se|es|ee|[trblse]))?|text)-\[(\d*\.?\d+)(px|rem)\]")
CALC_RE = re.compile(r"var\(|calc\(|clamp\(|min\(|max\(|\$|theme\(|env\(")
CUSTOM_PROP_PREFIX_RE = re.compile(r"(?:^|[;{\s'\"])--[\w-]+\s*:\s*[^;{}]*$")
SKIP_COLOR_PREFIX_RE = re.compile(
    r"(?i)(?:\b(?:href|to|src|xlink:href|id|for|fill|stroke|stop-color|flood-color|lighting-color)\s*=\s*[\"'{\s]*"
    r"|url\(\s*[\"']?\s*)$")
OUTLINE_CSS_RE = re.compile(r"(?i)(?<![\w-])outline(?:-style)?\s*:\s*(?:none|0(?:px)?)(?![\w.-])")
OUTLINE_JS_RE = re.compile(r"(?<![\w-])outline\s*:\s*[\"'](?:none|0(?:px)?)[\"']")
OUTLINE_TW_RE = re.compile(r"(?<![\w-])(?:[\w-]+:)*outline-none(?![\w-])")
FOCUS_REPLACEMENT_TW_RE = re.compile(r"focus-visible:|focus:(?:ring|shadow|border|outline-(?!none))")
TRANSITION_ALL_RES = (re.compile(r"(?i)(?<![\w-])transition(?:-property)?\s*:\s*all\b"),
                      re.compile(r"(?<![\w-])transition(?:Property)?\s*:\s*[\"']all\b"),
                      re.compile(r"(?<![\w:-])(?:[\w-]+:)*transition-all(?![\w-])"))
USER_SCALABLE_RE = re.compile(r"(?i)user-scalable\s*=\s*[\"']?\s*(?:no|0)\b|userScalable\s*:\s*(?:false|[\"']no[\"'])")
MAX_SCALE_RE = re.compile(r"(?i)maximum-scale\s*=\s*[\"']?\s*(\d*\.?\d+)|maximumScale\s*:\s*(\d*\.?\d+)")
TABINDEX_RE = re.compile(r"(?<![\w-])(?::|v-bind:)?tab[iI]ndex\s*=\s*(?:\{\s*)?[\"']?\s*(-?\d+)")
CLICK_RE = re.compile(r"(?:(?<![\w-])on[Cc]lick|@click|v-on:click|(?<![\w-])on:click|\(click\))(?:\.[\w.]+)?\s*=")
KEY_RE = re.compile(r"(?:(?<![\w-])on[Kk]ey(?:[Dd]own|[Uu]p|[Pp]ress)|@key(?:down|up|press)|v-on:key(?:down|up|press)"
                    r"|(?<![\w-])on:key(?:down|up|press)|\(key(?:down|up|press)[^)]*\))")
SPREAD_RE = re.compile(r"\{\s*\.\.\.|v-bind\s*=|v-on\s*=")
ALT_RE = re.compile(r"(?<![\w-])(?::|v-bind:)?alt(?![\w-])")
ARIA_HIDDEN_RE = re.compile(r"(?<![\w-])aria-hidden(?![\w-])(\s*=\s*(\"[^\"]*\"|'[^']*'|\{[^}]*\}|\w+))?")
HREF_RE = re.compile(r"(?<![\w-])(?::|v-bind:)?href\s*=")
TYPE_RE = re.compile(r"(?<![\w-])type\s*=\s*[\"'{]?\s*[\"']?(\w+)")
TAG_START_RE = re.compile(r"<([A-Za-z][\w.:-]*)")
CLOSE_TAG_RE = re.compile(r"</\s*([A-Za-z][\w.:-]*)?\s*>")
CLASS_ATTR_RE = re.compile(r"(?<![\w-])(?::|v-bind:)?class(?:Name)?\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|\{\s*[`\"']([^`\"']*)[`\"']\s*\}|\{([^}]*)\})")
ALLOW_RE = re.compile(r"ui-guard-allow\s+([a-z][\w-]*)\s*(?::\s*([^\n]*))?")
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source",
             "track", "wbr"}


# ---------------------------------------------------------------- small helpers

def _env_on(name):
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def _env_off(name):
    return os.environ.get(name, "").strip().lower() in ("0", "false", "no", "off")


def ui_extensions(cfg=None):
    raw = os.environ.get("MASTER_UI_LINT_EXT", "").strip()
    if raw:
        exts = [e.strip().lower() for e in raw.split(",") if e.strip()]
        return tuple(e if e.startswith(".") else "." + e for e in exts)
    extra = []
    if cfg:
        for e in cfg.get("extensions") or []:
            if isinstance(e, str) and e.strip():
                e = e.strip().lower()
                extra.append(e if e.startswith(".") else "." + e)
    return DEFAULT_EXT + tuple(extra)


def file_ext(path):
    return os.path.splitext(path)[1].lower()


def is_excluded(path):
    parts = path.replace("\\", "/").split("/")
    if any(p in EXCLUDED_DIRS for p in parts[:-1]):
        return True
    return parts[-1].lower().endswith(EXCLUDED_SUFFIXES)


def read_text(path, limit=MAX_FILE_BYTES):
    try:
        if os.path.getsize(path) > limit:
            return None
        with open(path, "rb") as fh:
            return fh.read(limit).decode("utf-8", "replace")
    except (OSError, ValueError):
        return None


def rel_to(root, path):
    try:
        rel = os.path.relpath(path, root)
    except ValueError:
        return path
    return path if rel.startswith("..") else rel.replace(os.sep, "/")


def glob_to_re(pattern):
    out, i = [], 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
            continue
        if pattern.startswith("**", i):
            out.append(".*")
            i += 2
            continue
        out.append("[^/]*" if c == "*" else "[^/]" if c == "?" else re.escape(c))
        i += 1
    return re.compile("^" + "".join(out) + "$")


def glob_match(rel, pattern):
    pattern = pattern.strip()
    if pattern.startswith("./"):
        pattern = pattern[2:]
    if not pattern:
        return False
    try:
        return bool(glob_to_re(pattern).match(rel)) or fnmatch.fnmatchcase(os.path.basename(rel), pattern)
    except re.error:
        return False


def reason_ok(reason):
    return isinstance(reason, str) and len(re.sub(r"\s+", "", reason)) >= MIN_REASON_CHARS


class Lines:
    def __init__(self, text):
        self.text = text
        self.starts = [0] + [m.end() for m in re.finditer("\n", text)]

    def line_of(self, pos):
        return bisect.bisect_right(self.starts, pos)

    def line_text(self, line):
        a = self.starts[line - 1]
        b = self.starts[line] - 1 if line < len(self.starts) else len(self.text)
        return self.text[a:b]

    def prefix(self, pos):
        return self.text[self.starts[self.line_of(pos) - 1]:pos]

    def suffix(self, pos):
        line = self.line_of(pos)
        b = self.starts[line] - 1 if line < len(self.starts) else len(self.text)
        return self.text[pos:b]


def mask_comments(text, ext):
    """Blank comments (keeping newlines and offsets) so rules never fire on commented-out code."""
    out = list(text)
    n = len(text)
    js_like = ext in MARKUP_EXT or ext == ".scss"
    markup = ext in MARKUP_EXT

    def blank(a, b):
        for k in range(a, min(b, n)):
            if out[k] != "\n":
                out[k] = " "

    i, quote = 0, None
    while i < n:
        c = text[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote or (c == "\n" and quote != "`"):
                quote = None
            i += 1
            continue
        if c == "/" and text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            blank(i, j)
            i = j
            continue
        if markup and c == "<" and text.startswith("<!--", i):
            j = text.find("-->", i + 4)
            j = n if j < 0 else j + 3
            blank(i, j)
            i = j
            continue
        if js_like and c == "/" and text.startswith("//", i):
            prev = text[i - 1] if i else "\n"
            if not (prev.isalnum() or prev in ":\\\"'`/(=_$"):
                j = text.find("\n", i)
                j = n if j < 0 else j
                blank(i, j)
                i = j
                continue
        if c in "\"'" or (c == "`" and js_like):
            quote = c
        i += 1
    return "".join(out)


def iter_tags(text):
    """Yield (name, attrs, start, end, self_closing); closing tags come as name '/x'."""
    i, n = 0, len(text)
    while True:
        j = text.find("<", i)
        if j < 0:
            return
        if text.startswith("</", j):
            m = CLOSE_TAG_RE.match(text, j)
            if m:
                yield "/" + (m.group(1) or ""), "", j, m.end(), False
                i = m.end()
            else:
                i = j + 2
            continue
        if text.startswith("<>", j):
            yield "", "", j, j + 2, False
            i = j + 2
            continue
        m = TAG_START_RE.match(text, j)
        if not m:
            i = j + 1
            continue
        k, depth, quote, limit, ok = m.end(), 0, None, min(n, m.end() + 6000), False
        while k < limit:
            c = text[k]
            if quote:
                if c == "\\":
                    k += 1
                elif c == quote:
                    quote = None
            elif c in "\"'`":
                quote = c
            elif c == "{":
                depth += 1
            elif c == "}":
                depth = max(0, depth - 1)
            elif c == ">" and depth == 0:
                ok = True
                break
            elif c == "<" and depth == 0:
                break
            k += 1
        if not ok:
            i = m.end()
            continue
        attrs = text[m.end():k]
        yield m.group(1), attrs, j, k + 1, attrs.rstrip().endswith("/")
        i = k + 1


def class_strings(attrs):
    out = []
    for m in CLASS_ATTR_RE.finditer(attrs):
        out.append(next(g for g in m.groups() if g is not None) if any(m.groups()) else "")
    return out


def block_end(text, start):
    """Index after the balanced parenthesis group that opens at text[start] == '('."""
    depth = 0
    for k in range(start, min(len(text), start + 2000)):
        if text[k] == "(":
            depth += 1
        elif text[k] == ")":
            depth -= 1
            if depth == 0:
                return k + 1
    return min(len(text), start + 2000)


def css_leaf_blocks(text):
    """Leaf CSS rule blocks [(selector, body, body_start)] from comment-masked text."""
    blocks, stack, sel_start = [], [], 0
    for i, c in enumerate(text):
        if c == "{":
            stack.append((text[sel_start:i].strip(), i + 1))
            sel_start = i + 1
        elif c == "}":
            if stack:
                sel, body_start = stack.pop()
                body = text[body_start:i]
                if "{" not in body:
                    blocks.append((" ".join([s for s, _ in stack] + [sel]), body, body_start))
            sel_start = i + 1
        elif c == ";" and not stack:
            sel_start = i + 1
    return blocks


# ---------------------------------------------------------------- colors and lengths

def _num(tok):
    tok = tok.strip()
    try:
        if tok.endswith("%"):
            return float(tok[:-1]), True
        if tok.endswith("deg"):
            return float(tok[:-3]), False
        return float(tok), False
    except ValueError:
        return None, False


def norm_color(kind, body=""):
    """Normalize a color literal: hex -> 'rrggbb', rgb/hsl -> 'rrggbb', oklch/lab -> 'kind(a b c)'."""
    kind = kind.lower()
    if kind == "hex":
        h = body.lower()
        if len(h) in (3, 4):
            h = "".join(ch * 2 for ch in h[:3])
        return h[:6]
    if CALC_RE.search(body):
        return None
    parts = [p for p in re.split(r"[\s,/]+", body.strip()) if p]
    if len(parts) < 3:
        return None
    if kind in ("rgb", "rgba"):
        vals = []
        for p in parts[:3]:
            v, pct = _num(p)
            if v is None:
                return None
            vals.append(max(0, min(255, int(round(v * 2.55 if pct else v)))))
        return "".join("%02x" % v for v in vals)
    if kind in ("hsl", "hsla"):
        h, _ = _num(parts[0])
        s, _ = _num(parts[1])
        l_, _ = _num(parts[2])
        if None in (h, s, l_):
            return None
        r, g, b = colorsys.hls_to_rgb((h % 360) / 360.0, max(0, min(100, l_)) / 100.0, max(0, min(100, s)) / 100.0)
        return "".join("%02x" % int(round(v * 255)) for v in (r, g, b))
    vals = []
    for p in parts[:3]:
        v, pct = _num(p)
        if v is None:
            return None
        vals.append(("%g%%" % round(v, 3)) if pct else ("%g" % round(v, 3)))
    return "%s(%s)" % (kind, " ".join(vals))


def colors_in(text):
    """Yield (start, raw, normalized) for color literals in text."""
    for m in HEX_RE.finditer(text):
        yield m.start(), m.group(0).lower(), norm_color("hex", m.group(1))
    for rx in (FUNC_COLOR_RE, WIDE_COLOR_RE):
        for m in rx.finditer(text):
            norm = norm_color(m.group(1), m.group(2))
            if norm:
                yield m.start(), re.sub(r"\s+", " ", m.group(0).lower()), norm


def to_px(value, unit):
    try:
        v = float(value)
    except ValueError:
        return None
    return round(v * 16 if unit == "rem" else v, 3)


def norm_value(v):
    """Comparable form of an ignore or allow value: color, px number or lowercase text."""
    if v is None:
        return ""
    s = str(v).strip().lower()
    m = HEX_RE.fullmatch(s)
    if m:
        return norm_color("hex", m.group(1))
    m = FUNC_COLOR_RE.fullmatch(s) or WIDE_COLOR_RE.fullmatch(s)
    if m:
        return norm_color(m.group(1), m.group(2)) or s
    m = re.fullmatch(r"(\d*\.?\d+)(px|rem)", s)
    if m:
        return "%gpx" % to_px(m.group(1), m.group(2))
    if re.fullmatch(r"-?\d+(\.\d+)?", s):
        return "%g" % float(s)
    return s


# ---------------------------------------------------------------- configuration

def find_config(start_dir):
    d = os.path.abspath(start_dir)
    for _ in range(12):
        p = os.path.join(d, CONFIG_NAME)
        if os.path.isfile(p):
            return d, p
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return None, None


def load_config(root):
    """Return (cfg dict, error string or None). A missing file returns ({}, None)."""
    path = os.path.join(root, CONFIG_NAME)
    if not os.path.isfile(path):
        return {}, None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            return {}, "not a JSON object"
        return data, None
    except (OSError, ValueError) as e:
        return {}, "unreadable: %s" % str(e)[:120]


def resolve_project(file_path, cwd):
    """(root, cfg) when the hook is active for this file, else (None, None)."""
    if _env_on("MASTER_UI_LINT_OFF"):
        return None, None
    root, _ = find_config(os.path.dirname(file_path) or cwd or ".")
    if root is None:
        if not _env_on("MASTER_UI_LINT"):
            return None, None
        root = os.environ.get("CLAUDE_PROJECT_DIR") or cwd or os.path.dirname(file_path)
        return os.path.abspath(root), {}
    cfg, _ = load_config(root)
    if cfg.get("enabled") is False and not _env_on("MASTER_UI_LINT"):
        return None, None
    return root, cfg


def classify_ignores(cfg):
    """Split config ignore entries into (valid, invalid[(entry, why)])."""
    valid, invalid = [], []
    for e in cfg.get("ignore") or []:
        if not isinstance(e, dict):
            invalid.append((e, "not an object"))
            continue
        rule, value, file_ = e.get("rule"), e.get("value"), e.get("file")
        if rule is not None and rule not in RULES:
            invalid.append((e, "unknown rule"))
            continue
        if not reason_ok(e.get("reason")):
            invalid.append((e, "reason missing or shorter than %d characters" % MIN_REASON_CHARS))
            continue
        broad = (rule is None) or (file_ is None and (value is None or value == "*"))
        if rule is None and value is not None:
            invalid.append((e, "a value ignore needs a rule"))
            continue
        if broad and e.get("approved_by_user") is not True:
            invalid.append((e, "file-wide or rule-wide entry needs approved_by_user: true"))
            continue
        valid.append(e)
    return valid, invalid


def is_ignored(ignores, rule, value, rel):
    nv = norm_value(value) if value is not None else None
    for e in ignores:
        if e.get("rule") is not None and e.get("rule") != rule:
            continue
        if e.get("file") is not None and not glob_match(rel, str(e.get("file"))):
            continue
        ev = e.get("value")
        if ev is not None and ev != "*" and (nv is None or norm_value(ev) != nv):
            continue
        return True
    return False


class Design:
    def __init__(self):
        self.path = None
        self.colors = set()
        self.lengths = set()
        self.length_base = None
        self.z = set()
        self.allow = set()

    @property
    def found(self):
        return self.path is not None


def load_design(root, cfg):
    d = Design()
    cands = [cfg.get("design_md")] if isinstance(cfg.get("design_md"), str) else []
    cands += list(DESIGN_CANDIDATES)
    for rel in cands:
        if not rel or os.path.isabs(rel) or ".." in rel.replace("\\", "/").split("/"):
            continue
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            text = read_text(p, MAX_DESIGN_BYTES)
            if text is None:
                continue
            d.path = p
            for _, _, norm in colors_in(text):
                d.colors.add(norm)
            for m in LEN_RE.finditer(text):
                px = to_px(m.group(1), m.group(2))
                if px is not None:
                    d.lengths.add(px)
            for line in text.splitlines():
                if re.search(r"(?i)z-?index|z_index|\bz-\d", line):
                    d.z.update(int(x) for x in re.findall(r"(?<![\w.#-])(\d{1,6})(?![\w.%])", line))
            break
    tok = cfg.get("tokens") if isinstance(cfg.get("tokens"), dict) else {}
    for c in tok.get("colors") or []:
        n = norm_value(c)
        if n:
            d.colors.add(n)
    for v in tok.get("lengths") or []:
        n = norm_value(v)
        m = re.fullmatch(r"(\d*\.?\d+)px", n) or re.fullmatch(r"(\d*\.?\d+)", n)
        if m:
            d.lengths.add(round(float(m.group(1)), 3))
    if isinstance(tok.get("length_base"), (int, float)) and tok.get("length_base") > 0:
        d.length_base = float(tok.get("length_base"))
    for z in tok.get("z_index") or []:
        if isinstance(z, int):
            d.z.add(z)
    for v in cfg.get("allow_values") or []:
        d.allow.add(norm_value(v))
    return d


# ---------------------------------------------------------------- findings

class Finding:
    __slots__ = ("rule", "rel", "line", "value", "snippet", "extra")

    def __init__(self, rule, rel, line, value="", snippet="", extra=""):
        self.rule, self.rel, self.line, self.value = rule, rel, line, value
        self.snippet, self.extra = snippet.strip()[:160], extra

    def key(self):
        h = hashlib.sha1(self.snippet.encode("utf-8", "replace")).hexdigest()[:12]
        return "%s|%s|%s|%s" % (self.rule, self.rel, self.value, h)

    def as_dict(self):
        return {"rule": self.rule, "tier": RULES[self.rule][0], "file": self.rel, "line": self.line,
                "value": self.value, "detail": self.extra or RULES[self.rule][1]}


def inline_allows(text, lines):
    """Return ({line: set(rules)}, [bad allow findings as (line, rule)])."""
    allowed, bad = {}, []
    for m in ALLOW_RE.finditer(text):
        rule = m.group(1)
        reason = re.sub(r"(\*/|-->|\}\s*$)", "", (m.group(2) or "")).strip()
        line = lines.line_of(m.start())
        if not reason_ok(reason):
            bad.append((line, rule))
            continue
        for ln in (line, line + 1):
            allowed.setdefault(ln, set()).add(rule)
    return allowed, bad


class FileScan:
    def __init__(self, path, rel, text):
        self.path, self.rel, self.text = path, rel, text
        self.ext = file_ext(path)
        self.markup = self.ext in MARKUP_EXT
        self.masked = mask_comments(text, self.ext)
        self.lines = Lines(self.masked)
        self.raw_lines = Lines(text)
        self.allowed, self.bad_allows = inline_allows(text, self.raw_lines)
        self._tags = None

    @property
    def tags(self):
        if self._tags is None:
            self._tags = list(iter_tags(self.masked)) if self.markup else []
        return self._tags

    def finding(self, rule, pos, value="", extra=""):
        line = self.lines.line_of(pos)
        return Finding(rule, self.rel, line, value, self.raw_lines.line_text(line), extra)

    def allowed_at(self, rule, line):
        return rule in self.allowed.get(line, ())


def immediate_rules(fs, design, cfg):
    out = []
    t, L = fs.masked, fs.lines
    token_file = bool(TOKEN_FILE_RE.search(os.path.splitext(os.path.basename(fs.path))[0]))
    if design.colors and not token_file:
        for pos, raw, norm in colors_in(t):
            if norm in SAFE_COLORS or norm in design.colors or norm in design.allow:
                continue
            pre = L.prefix(pos)
            if CUSTOM_PROP_PREFIX_RE.search(pre) or SKIP_COLOR_PREFIX_RE.search(pre):
                continue
            if raw.startswith("#") and re.match(r"[^;:(){}\"']*\{", L.suffix(pos + len(raw))):
                continue
            out.append(fs.finding("token-drift-color", pos, raw))
    if (design.lengths or design.length_base) and not token_file:
        min_px = cfg.get("min_px", 4) if isinstance(cfg.get("min_px", 4), (int, float)) else 4

        def length_ok(px):
            if px is None or px < min_px or px in design.lengths:
                return True
            if design.length_base and abs(px / design.length_base - round(px / design.length_base)) < 1e-6:
                return True
            return ("%gpx" % px) in design.allow

        for m in LEN_DECL_RE.finditer(t):
            if CUSTOM_PROP_PREFIX_RE.search(L.prefix(m.start())):
                continue
            value = m.group(2)
            if CALC_RE.search(value):
                continue
            hits = [(v.start(2), v.group(0), to_px(v.group(1), v.group(2))) for v in LEN_RE.finditer(value)]
            if not hits and re.search(r"[A-Z]", m.group(1)):
                b = re.match(r"\s*(\d*\.?\d+)\s*(?:,|\}|$)", value)
                if b:
                    hits = [(0, b.group(1) + "px", to_px(b.group(1), "px"))]
            for _, raw, px in hits:
                if not length_ok(px):
                    out.append(fs.finding("token-drift-length", m.start(2), raw))
        for m in TW_LEN_RE.finditer(t):
            px = to_px(m.group(1), m.group(2))
            if not length_ok(px):
                out.append(fs.finding("token-drift-length", m.start(), m.group(1) + m.group(2)))
    has_focus_visible = "focus-visible" in t
    for rx in (OUTLINE_CSS_RE, OUTLINE_JS_RE):
        for m in rx.finditer(t):
            if not has_focus_visible:
                out.append(fs.finding("outline-removed", m.start(), "outline"))
    if fs.markup:
        for m in OUTLINE_TW_RE.finditer(t):
            line = L.line_of(m.start())
            near = "\n".join(L.line_text(x) for x in range(max(1, line - 1), min(len(L.starts), line + 2) + 1))
            if not FOCUS_REPLACEMENT_TW_RE.search(near):
                out.append(fs.finding("outline-removed", m.start(), "outline-none"))
    for rx in TRANSITION_ALL_RES:
        for m in rx.finditer(t):
            out.append(fs.finding("transition-all", m.start(), "all"))
    if fs.markup:
        for m in USER_SCALABLE_RE.finditer(t):
            out.append(fs.finding("zoom-blocked", m.start(), "user-scalable"))
        for m in MAX_SCALE_RE.finditer(t):
            try:
                v = float(m.group(1) or m.group(2))
            except (TypeError, ValueError):
                continue
            if v < 2:
                out.append(fs.finding("zoom-blocked", m.start(), "maximum-scale=%g" % v))
        for name, attrs, start, _, _ in fs.tags:
            if not name or name.startswith("/"):
                continue
            low = name.lower()
            for m in TABINDEX_RE.finditer(attrs):
                if int(m.group(1)) > 0:
                    out.append(fs.finding("positive-tabindex", start, "tabindex=" + m.group(1)))
            spread = bool(SPREAD_RE.search(attrs))
            if low in ("div", "span") and CLICK_RE.search(attrs) and not KEY_RE.search(attrs) and not spread:
                out.append(fs.finding("click-without-keyboard", start, "<%s>" % low))
            if (name == "img" or name == "Image") and not ALT_RE.search(attrs) and not spread:
                out.append(fs.finding("img-missing-alt", start, "<%s>" % name))
            ah = ARIA_HIDDEN_RE.search(attrs)
            if ah:
                val = (ah.group(2) or "true").strip("\"'{} ").lower()
                if val == "true" and is_focusable(low, attrs):
                    out.append(fs.finding("aria-hidden-focusable", start, "<%s>" % low))
    for line, rule in fs.bad_allows:
        out.append(Finding("allow-without-reason", fs.rel, line, rule, fs.raw_lines.line_text(line)))
    return out


def is_focusable(tag, attrs):
    if tag in ("button", "select", "textarea", "iframe", "summary"):
        return True
    if tag == "a" and HREF_RE.search(attrs):
        return True
    if tag == "input":
        m = TYPE_RE.search(attrs)
        return not (m and m.group(1).lower() == "hidden")
    for m in TABINDEX_RE.finditer(attrs):
        if int(m.group(1)) >= 0:
            return True
    return bool(re.search(r"(?<![\w-])contenteditable(?![\w-])", attrs, re.I))


EYEBROW_TW_RE = re.compile(r"(?<![\w-])uppercase(?![\w-])")
TRACKING_TW_RE = re.compile(r"(?<![\w-])tracking-(?:wide|wider|widest|\[)")
SMALL_TEXT_TW_RE = re.compile(r"(?<![\w-])text-(?:xs|sm|\[(?:\d|1[0-4])px\]|\[0?\.\d+rem\])")


def deep_rules(scans, design, cfg, root, deadline):
    """Deep-tier findings over a list of FileScan objects (one config root)."""
    out = []
    eyebrows, kickers, fonts = [], [], {}
    guarded_global = global_motion_guard(root)
    max_fonts = cfg.get("max_fonts", 3) if isinstance(cfg.get("max_fonts", 3), int) else 3
    for fs in scans:
        if time.monotonic() > deadline:
            break
        t, L = fs.masked, fs.lines
        for sel, body, bstart in css_leaf_blocks(t) if fs.ext in (".css", ".scss") or fs.markup else []:
            if re.search(r"(?i)text-transform\s*:\s*uppercase", body):
                ls = re.search(r"(?i)letter-spacing\s*:\s*(\d*\.?\d+)(em|rem|px)", body)
                fsz = re.search(r"(?i)font-size\s*:\s*(\d*\.?\d+)(rem|px|em)", body)
                if ls and fsz:
                    spacing = float(ls.group(1)) / (16.0 if ls.group(2) == "px" else 1.0)
                    size_rem = float(fsz.group(1)) / (16.0 if fsz.group(2) == "px" else 1.0)
                    if spacing >= 0.05 and size_rem <= 0.875:
                        eyebrows.append((fs, bstart))
            if re.search(r"(?i)(?:linear|radial|conic)-gradient", body) and re.search(
                    r"(?i)background-clip\s*:\s*text|-webkit-text-fill-color\s*:\s*transparent", body):
                out.append(fs.finding("gradient-text", bstart, sel[:40]))
        if fs.markup:
            for idx in range(1, len(L.starts) + 1):
                lt = L.line_text(idx)
                if EYEBROW_TW_RE.search(lt) and TRACKING_TW_RE.search(lt) and SMALL_TEXT_TW_RE.search(lt):
                    eyebrows.append((fs, L.starts[idx - 1]))
                if "bg-clip-text" in lt and "text-transparent" in lt and re.search(
                        r"bg-(?:gradient-to-|linear-|radial|conic)|(?<![\w-])from-", lt):
                    out.append(fs.finding("gradient-text", L.starts[idx - 1], "bg-clip-text"))
            out.extend(markup_deep(fs, kickers))
        anim = re.search(r"@keyframes|(?<![\w-])animation(?:-name)?\s*:\s*(?![\"']?none)|(?<![\w:-])animate-(?!none)[a-z][\w-]*|animation\s*:\s*[\"']", t)
        if anim and not guarded_global and not re.search(
                r"prefers-reduced-motion|motion-reduce:|motion-safe:|useReducedMotion|reducedMotion", t):
            out.append(fs.finding("motion-without-reduced-motion", anim.start(), anim.group(0).strip()[:30]))
        for m in re.finditer(r"(?i)(?<![\w-])z-index\s*:\s*(-?\d+)|zIndex\s*:\s*(-?\d+)|(?<![\w-])z-\[(-?\d+)\]", t):
            z = int(next(g for g in m.groups() if g is not None))
            if abs(z) >= 100 and z not in design.z:
                out.append(fs.finding("z-index-unscaled", m.start(), str(z)))
        for m in re.finditer(r"(?i)(?<![\w-])font-family\s*:\s*([^;}\n]+)|fontFamily\s*:\s*[\"'`]([^\"'`]+)|(?<![\w-])font-\[([^\]]+)\]", t):
            raw = next(g for g in m.groups() if g is not None)
            first = raw.split(",")[0].strip().strip("\"'").replace("_", " ").strip().lower()
            if not first or first.startswith(("var(", "inherit", "initial", "unset", "theme(")) or first in (
                    "serif", "sans-serif", "monospace", "system-ui", "cursive", "fantasy", "ui-sans-serif",
                    "ui-serif", "ui-monospace", "-apple-system"):
                continue
            fonts.setdefault(first, (fs, m.start()))
        for m in re.finditer(r"radial-gradient\(", t):
            seg = t[m.start():block_end(t, m.end() - 1)]
            pre = L.prefix(m.start())
            if re.search(r"(?i)background|bg-\[", pre) and re.search(
                    r"transparent|rgba?\([^)]*[,\s/]\s*0(?:\.0+)?\s*\)|hsla?\([^)]*[,\s/]\s*0(?:\.0+)?\s*\)|/\s*0%?\s*\)", seg):
                out.append(fs.finding("radial-halo", m.start()))
                break
    if len(eyebrows) > 3:
        locs = ", ".join("%s:%d" % (f.rel, f.lines.line_of(p)) for f, p in eyebrows[:5])
        f0, p0 = eyebrows[0]
        out.append(f0.finding("eyebrow-overuse", p0, str(len(eyebrows)),
                              "%d small uppercase tracked labels (%s)" % (len(eyebrows), locs)))
    if len(kickers) >= 2:
        locs = ", ".join("%s:%d" % (f.rel, f.lines.line_of(p)) for f, p in kickers[:5])
        f0, p0 = kickers[0]
        out.append(f0.finding("kicker-above-heading", p0, str(len(kickers)),
                              "%d kickers above headings (%s)" % (len(kickers), locs)))
    if len(fonts) > max_fonts:
        f0, p0 = list(fonts.values())[0]
        out.append(f0.finding("font-family-count", p0, str(len(fonts)),
                              "%d font families: %s (limit %d)" % (len(fonts), ", ".join(sorted(fonts)), max_fonts)))
    return out


def markup_deep(fs, kickers):
    out = []
    L = fs.lines
    stack = []
    labels_for = set(re.findall(r"(?<![\w-])(?:htmlFor|for)\s*=\s*[\"'{]\s*[\"']?([\w:-]+)", fs.masked))
    for name, attrs, start, _, self_closing in fs.tags:
        if name.startswith("/"):
            target = name[1:]
            for k in range(len(stack) - 1, -1, -1):
                if stack[k][0] == target:
                    del stack[k:]
                    break
            continue
        classes = " ".join(class_strings(attrs))
        is_card = name == "Card" or bool(re.search(r"(?<![\w-])card(?![\w-])", classes))
        if is_card and any(s[1] for s in stack):
            out.append(fs.finding("nested-cards", start))
        if not self_closing and name.lower() not in VOID_TAGS:
            stack.append((name, is_card))
            if len(stack) > 400:
                del stack[:200]
        low = name.lower()
        if low in ("h1", "h2"):
            line = L.line_of(start)
            for ln in range(line - 1, max(0, line - 5), -1):
                prev = L.line_text(ln)
                if re.search(r"<h[1-6]\b", prev):
                    break
                if EYEBROW_TW_RE.search(prev) and TRACKING_TW_RE.search(prev):
                    kickers.append((fs, L.starts[ln - 1]))
                    if low == "h1" and "rounded-full" in prev and re.search(r"(?<![\w-])(?:border|bg-)", prev):
                        out.append(fs.finding("hero-eyebrow-chip", L.starts[ln - 1]))
                    break
        if low in ("input", "textarea") and re.search(r"(?<![\w-])placeholder\s*=", attrs):
            tm = TYPE_RE.search(attrs)
            if tm and tm.group(1).lower() in ("hidden", "submit", "button", "checkbox", "radio", "image", "reset"):
                continue
            if re.search(r"aria-label(?:ledby)?\s*=", attrs) or SPREAD_RE.search(attrs):
                continue
            idm = re.search(r"(?<![\w-])id\s*=\s*[\"'{]\s*[\"']?([\w:-]+)", attrs)
            if idm and idm.group(1) in labels_for:
                continue
            line = L.line_of(start)
            if any("<label" in L.line_text(ln) for ln in range(max(1, line - 3), line + 1)):
                continue
            out.append(fs.finding("placeholder-as-label", start, "<%s>" % low))
    return out


def global_motion_guard(root):
    if not root:
        return False
    for d in GLOBAL_STYLE_DIRS:
        for n in GLOBAL_STYLE_NAMES:
            p = os.path.join(root, d, n)
            if os.path.isfile(p):
                text = read_text(p, MAX_DESIGN_BYTES)
                if text and "prefers-reduced-motion" in text:
                    return True
    return False


def filter_findings(findings, scans_by_rel, ignores):
    kept, seen = [], set()
    for f in findings:
        fs = scans_by_rel.get(f.rel)
        if f.rule != "allow-without-reason" and fs is not None and fs.allowed_at(f.rule, f.line):
            continue
        if f.rule != "allow-without-reason" and is_ignored(ignores, f.rule, f.value, f.rel):
            continue
        k = (f.rule, f.rel, f.line, f.value)
        if k in seen:
            continue
        seen.add(k)
        kept.append(f)
    return kept


def scan_files(paths, root, cfg, deep=False, deadline=None, design=None, immediate=True):
    """Scan files (absolute paths) under one config root. Returns (findings, scans)."""
    deadline = deadline or (time.monotonic() + 3600)
    design = design or load_design(root, cfg)
    ignores, _ = classify_ignores(cfg)
    scans = []
    for p in paths:
        if time.monotonic() > deadline:
            break
        text = read_text(p)
        if text is None:
            continue
        scans.append(FileScan(p, rel_to(root, p), text))
    findings = []
    for fs in scans if immediate else []:
        findings.extend(immediate_rules(fs, design, cfg))
    if deep:
        findings.extend(deep_rules(scans, design, cfg, root, deadline))
    return filter_findings(findings, {fs.rel: fs for fs in scans}, ignores), scans


# ---------------------------------------------------------------- session state

def state_file(session_id, state_dir=None):
    base = state_dir or os.environ.get("MASTER_UI_LINT_STATE_DIR") or os.path.join(tempfile.gettempdir(), STATE_DIRNAME)
    name = hashlib.sha256(str(session_id).encode("utf-8", "replace")).hexdigest()[:24] + ".json"
    return base, os.path.join(base, name)


def load_state(session_id, state_dir=None):
    st = {"files": {}, "reported": [], "reminded": [], "footer": False, "last_stop": 0.0}
    if not session_id:
        return st
    _, path = state_file(session_id, state_dir)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            for k in st:
                if k in data and isinstance(data[k], type(st[k])):
                    st[k] = data[k]
    except (OSError, ValueError):
        pass
    return st


def save_state(session_id, st, state_dir=None):
    if not session_id:
        return
    base, path = state_file(session_id, state_dir)
    try:
        os.makedirs(base, mode=0o700, exist_ok=True)
        files = st["files"]
        if len(files) > MAX_TOUCHED:
            keep = sorted(files.items(), key=lambda kv: kv[1].get("t", 0))[-MAX_TOUCHED:]
            st["files"] = dict(keep)
        st["reported"] = st["reported"][-MAX_REPORTED:]
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(st, fh)
        os.replace(tmp, path)
    except OSError:
        pass


def audit(root, cfg, record):
    rel = cfg.get("audit_log")
    if not isinstance(rel, str) or not rel or os.path.isabs(rel) or ".." in rel.replace("\\", "/").split("/"):
        return
    try:
        record["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with open(os.path.join(root, rel), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        pass


# ---------------------------------------------------------------- messages

def script_cmd():
    return 'python3 "%s"' % os.path.abspath(__file__)


def triage_note(root):
    return ("Triage: fix real problems; never add an ignore to skip a fix. Confident false positive or "
            "sanctioned exception with evidence you can name: add the narrowest exception yourself and say so in "
            "your reply, either inline `ui-guard-allow <rule>: <who decided: evidence>` or "
            "`%s ignore-value <rule> <value> --reason \"<who: evidence>\" [--file <glob>] --root \"%s\"` "
            "(a rule without a value: `ignore-value <rule> \"*\" --file <path>`). "
            "Unsure: leave it and ask the user once, in one line. Whole-file or whole-rule silencing needs the "
            "user's approval first." % (script_cmd(), root))


def format_findings(findings, limit=MAX_REPORT):
    lines = []
    for f in findings[:limit]:
        tier, desc, fix = RULES[f.rule]
        detail = f.extra or desc
        val = (" `%s`" % f.value) if f.value and not f.extra else ""
        lines.append("- %s:%d [%s]%s %s; fix: %s" % (f.rel, f.line, f.rule, val, detail, fix))
    if len(findings) > limit:
        lines.append("- ... %d more (run `%s scan <file>` to list all)" % (len(findings) - limit, script_cmd()))
    return "\n".join(lines)


def clip(text):
    return text if len(text) <= MAX_CONTEXT_CHARS else text[:MAX_CONTEXT_CHARS - 20] + "\n[truncated]"


# ---------------------------------------------------------------- hook handlers

def on_post_tool_use(payload, deadline, state_dir):
    if payload.get("tool_name") not in EDIT_TOOLS:
        return None
    ti = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    fp = ti.get("file_path")
    if not isinstance(fp, str) or not fp:
        return None
    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else os.getcwd()
    path = os.path.abspath(fp if os.path.isabs(fp) else os.path.join(cwd, fp))
    root, cfg = resolve_project(path, cwd)
    if root is None or file_ext(path) not in ui_extensions(cfg) or is_excluded(rel_to(root, path)):
        return None
    sid = payload.get("session_id")
    st = load_state(sid, state_dir)
    design = load_design(root, cfg)
    findings, _ = scan_files([path], root, cfg, deep=False, deadline=deadline, design=design)
    st["files"][path] = {"root": root, "t": time.time()}
    reported = set(st["reported"])
    fresh = [f for f in findings if f.key() not in reported]
    for f in fresh:
        st["reported"].append(f.key())
    parts = []
    if fresh:
        parts.append("ui-design-lint: %d new finding(s) in %s (immediate tier, non-blocking):\n%s"
                     % (len(fresh), rel_to(root, path), format_findings(fresh)))
    quiet = cfg.get("quiet") is True
    if not design.found and root not in st["reminded"] and not quiet:
        st["reminded"].append(root)
        parts.append("ui-design-lint: no DESIGN.md in this project, so token drift is not checked. If the "
                     "project has a design direction, record palette, type scale, spacing scale and z-index "
                     "scale in DESIGN.md (ui-design-system).")
    if fresh and not st["footer"] and not quiet:
        st["footer"] = True
        parts.append(triage_note(root))
    save_state(sid, st, state_dir)
    audit(root, cfg, {"event": "PostToolUse", "file": rel_to(root, path), "findings": len(findings),
                      "new": len(fresh), "emitted": bool(parts)})
    if not parts:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": clip("\n\n".join(parts))}}


def _same_path(a, b, cwd):
    if not isinstance(a, str) or not a:
        return False
    a = os.path.abspath(a if os.path.isabs(a) else os.path.join(cwd or ".", a))
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


BASH_EVIDENCE_RE = re.compile(
    r"(?i)\bplaywright(?:-cli)?\s+(?:test|screenshot|snapshot)\b"
    r"|\b(?:playwright(?:-cli)?|puppeteer|agent-browser|chrome|chromium|browser)\b[^\n|;&]*\b(?:screenshot|snapshot)\b"
    r"|\bsimctl\s+io\s+\S+\s+screenshot\b|\badb\b[^\n|;&]*\bscreencap\b|\b(?:detox|maestro)\s+test\b")


def is_evidence(name, inp):
    low = (name or "").lower()
    blob = json.dumps(inp, ensure_ascii=False).lower() if isinstance(inp, (dict, list)) else str(inp).lower()
    if name == "Bash":
        return bool(BASH_EVIDENCE_RE.search(str((inp or {}).get("command", "")) if isinstance(inp, dict) else blob))
    if name in ("Agent", "Task"):
        return "ui-design-reviewer" in blob
    if re.search(r"screenshot|snapshot|screencap", low):
        return True
    if re.search(r"browser|playwright|chrome|puppeteer|preview|devtools", low):
        return bool(re.search(r"\"(?:screenshot|snapshot|zoom)\"", blob) or "read_page" in low)
    return False


def transcript_evidence(transcript_path, last_file, cwd, deadline):
    """True: evidence after the last edit of last_file. False: none. None: unknown (fail-open)."""
    if not isinstance(transcript_path, str) or not transcript_path:
        return None
    path = os.path.expanduser(transcript_path)
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            if size > TRANSCRIPT_TAIL_BYTES:
                fh.seek(size - TRANSCRIPT_TAIL_BYTES)
                fh.readline()
            data = fh.read().decode("utf-8", "replace")
    except OSError:
        return None
    uses = []
    for raw in data.splitlines():
        if time.monotonic() > deadline:
            return None
        if '"tool_use"' not in raw:
            continue
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        msg = entry.get("message") if isinstance(entry, dict) else None
        content = msg.get("content") if isinstance(msg, dict) else None
        if not isinstance(content, list):
            continue
        for block in content:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                uses.append((block.get("name") or "", block.get("input") or {}))
    last_edit = None
    for idx, (name, inp) in enumerate(uses):
        if name in EDIT_TOOLS and isinstance(inp, dict) and _same_path(inp.get("file_path"), last_file, cwd):
            last_edit = idx
    if last_edit is None:
        return None
    return any(is_evidence(name, inp) for name, inp in uses[last_edit + 1:])


def gate_reason(turn_files, roots):
    names = [rel_to(roots.get(p, ""), p) for p in turn_files]
    shown = ", ".join(names[:3]) + (" and %d more" % (len(names) - 3) if len(names) > 3 else "")
    return ("ui-design-lint browser gate: UI files changed in this turn (%s) but no browser evidence came after "
            "the last UI edit. A code change does not prove the visual result. Before finishing, open the affected "
            "page and capture a screenshot or snapshot (a browser tool, `playwright-cli screenshot`, "
            "`npx playwright test`; for a mobile screen `xcrun simctl io booted screenshot` or `adb exec-out "
            "screencap`), or spawn a subagent with the ui-design-reviewer recipe (name ui-design-reviewer in its "
            "prompt), then check what it shows. If you cannot "
            "verify here, say \"not verified\" (doğrulanmadı) in your reply and name what is unverified. This check "
            "fires once per turn." % shown)


def on_stop(payload, deadline, state_dir):
    sid = payload.get("session_id")
    if not sid:
        return None
    st = load_state(sid, state_dir)
    if not st["files"]:
        return None
    last_stop = float(st.get("last_stop") or 0.0)
    st["last_stop"] = time.time()
    if payload.get("stop_hook_active") is True:
        save_state(sid, st, state_dir)
        return None
    turn = [p for p, meta in st["files"].items() if float(meta.get("t", 0)) > last_stop]
    if not turn:
        save_state(sid, st, state_dir)
        return None
    groups, roots = {}, {}
    for p, meta in st["files"].items():
        roots[p] = meta.get("root") or ""
        groups.setdefault(roots[p], []).append(p)
    deep_found, any_gate_root, truncated = [], False, False
    for root, paths in groups.items():
        if _env_on("MASTER_UI_LINT_OFF"):
            break
        cfg, _ = load_config(root) if root else ({}, None)
        if cfg.get("enabled") is False and not _env_on("MASTER_UI_LINT"):
            continue
        if root in (roots[p] for p in turn) and cfg.get("browser_gate", True) is not False:
            any_gate_root = True
        if cfg.get("deep", True) is False:
            continue
        existing = [p for p in sorted(paths) if os.path.isfile(p)][:MAX_DEEP_FILES]
        if time.monotonic() > deadline:
            truncated = True
            break
        found, _ = scan_files(existing, root, cfg, deep=True, deadline=deadline, immediate=False)
        deep_found.extend(f for f in found if RULES[f.rule][0] == "deep")
    reported = set(st["reported"])
    fresh = [f for f in deep_found if f.key() not in reported]
    for f in fresh:
        st["reported"].append(f.key())
    gate = None
    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else os.getcwd()
    if any_gate_root and not _env_off("MASTER_UI_LINT_GATE") and not _env_on("MASTER_UI_LINT_OFF"):
        last_msg = payload.get("last_assistant_message")
        if not (isinstance(last_msg, str) and NOT_VERIFIED_RE.search(last_msg)):
            last_file = max(turn, key=lambda p: float(st["files"][p].get("t", 0)))
            ev = transcript_evidence(payload.get("transcript_path"), last_file, cwd, deadline)
            if ev is False:
                gate = gate_reason(sorted(turn), roots)
    save_state(sid, st, state_dir)
    deep_text = ""
    if fresh:
        nfiles = len({f.rel for f in fresh})
        deep_text = ("ui-design-lint deep pass (advisory, each finding reported once): %d finding(s) in %d UI file(s) "
                     "touched this session%s:\n%s\nFix real problems; for a confident false positive use the narrowest "
                     "exception and say so; otherwise mention the finding to the user."
                     % (len(fresh), nfiles, " (truncated at time budget)" if truncated else "", format_findings(fresh)))
    for root in groups:
        cfg, _ = load_config(root) if root else ({}, None)
        audit(root, cfg, {"event": "Stop", "deep": len(fresh), "gate": bool(gate)})
    if gate:
        return {"decision": "block", "reason": clip(gate + ("\n\n" + deep_text if deep_text else ""))}
    if deep_text:
        return {"hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": clip(deep_text)}}
    return None


def evaluate(payload, state_dir=None):
    """Policy entry point: hook payload dict -> output dict or None. Never raises."""
    try:
        if not isinstance(payload, dict) or _env_on("MASTER_UI_LINT_OFF"):
            return None
        event = payload.get("hook_event_name")
        if event == "PostToolUse":
            return on_post_tool_use(payload, time.monotonic() + POST_BUDGET_S, state_dir)
        if event == "Stop":
            return on_stop(payload, time.monotonic() + STOP_BUDGET_S, state_dir)
    except Exception:  # fail-open: a lint hook must never break the session
        return None
    return None


# ---------------------------------------------------------------- CLI

def _write_config(root, cfg):
    path = os.path.join(root, CONFIG_NAME)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, path)
    return path


def _opt(args, name, default=None):
    if name in args:
        i = args.index(name)
        if i + 1 < len(args):
            val = args[i + 1]
            del args[i:i + 2]
            return val
        del args[i]
        return default
    for k, a in enumerate(args):
        if a.startswith(name + "="):
            del args[k]
            return a.split("=", 1)[1]
    return default


def _flag(args, name):
    if name in args:
        args.remove(name)
        return True
    return False


def walk_ui(paths, exts):
    out = []
    for p in paths:
        p = os.path.abspath(p)
        if os.path.isfile(p):
            out.append(p)
            continue
        for dirpath, dirnames, filenames in os.walk(p):
            dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIRS]
            for fn in filenames:
                if file_ext(fn) in exts and not fn.lower().endswith(EXCLUDED_SUFFIXES):
                    out.append(os.path.join(dirpath, fn))
            if len(out) > 5000:
                return out
    return out


def cli(argv):
    args = list(argv)
    if not args:
        print(__doc__)
        return 2
    cmd = args.pop(0)
    root = os.path.abspath(_opt(args, "--root") or os.getcwd())
    if cmd == "rules":
        for rid, (tier, desc, fix) in RULES.items():
            print("%-30s %-9s %s. Fix: %s" % (rid, tier, desc, fix))
        return 0
    if cmd == "print-settings":
        snippet = {"hooks": {
            "PostToolUse": [{"matcher": "Edit|Write|MultiEdit", "hooks": [{"type": "command", "command":
                             "python3 \"${CLAUDE_PROJECT_DIR}/.claude/hooks/ui-design-lint-hook.py\"", "timeout": 5}]}],
            "Stop": [{"hooks": [{"type": "command", "command":
                      "python3 \"${CLAUDE_PROJECT_DIR}/.claude/hooks/ui-design-lint-hook.py\"", "timeout": 30}]}]}}
        print("# Copy this script to .claude/hooks/ui-design-lint-hook.py and merge into .claude/settings.local.json:")
        print(json.dumps(snippet, indent=2))
        return 0
    cfg, err = load_config(root)
    if cmd == "on":
        cfg = dict(cfg) if not err else {}
        cfg["enabled"] = True
        cfg.setdefault("browser_gate", True)
        cfg.setdefault("deep", True)
        cfg.setdefault("ignore", [])
        print("ui-design-lint on: %s" % _write_config(root, cfg))
        return 0
    if cmd == "off":
        if not os.path.isfile(os.path.join(root, CONFIG_NAME)):
            print("ui-design-lint already off here (no %s)" % CONFIG_NAME)
            return 0
        if err:
            print("config unreadable (%s); fix or remove it by hand" % err, file=sys.stderr)
            return 2
        cfg["enabled"] = False
        print("ui-design-lint off: %s" % _write_config(root, cfg))
        return 0
    if cmd in ("ignore-value", "ignore-file", "ignore-rule"):
        reason = _opt(args, "--reason")
        file_ = _opt(args, "--file")
        approved = _flag(args, "--user-approved")
        if err:
            print("config unreadable (%s)" % err, file=sys.stderr)
            return 2
        if not os.path.isfile(os.path.join(root, CONFIG_NAME)):
            print("no %s in %s; run `on` first" % (CONFIG_NAME, root), file=sys.stderr)
            return 2
        if not reason_ok(reason):
            print("--reason is required (%d+ characters, '<who decided: evidence>')" % MIN_REASON_CHARS, file=sys.stderr)
            return 2
        if cmd == "ignore-value":
            if len(args) < 2 or args[0] not in RULES:
                print("usage: ignore-value RULE VALUE --reason TEXT [--file GLOB]", file=sys.stderr)
                return 2
            if args[1] == "*" and not file_:
                print("a '*' value without --file silences the whole rule: use ignore-rule after the user agrees",
                      file=sys.stderr)
                return 2
            entry = {"rule": args[0], "value": args[1], "reason": reason}
            if file_:
                entry["file"] = file_
        elif cmd == "ignore-file":
            if len(args) < 1 or not approved:
                print("ignore-file silences every rule for the file. Ask the user first, then pass --user-approved.",
                      file=sys.stderr)
                return 2
            entry = {"file": args[0], "reason": reason, "approved_by_user": True}
        else:
            if len(args) < 1 or args[0] not in RULES or not approved:
                print("ignore-rule silences the rule project-wide. Ask the user first, then pass --user-approved.",
                      file=sys.stderr)
                return 2
            entry = {"rule": args[0], "reason": reason, "approved_by_user": True}
        cfg.setdefault("ignore", []).append(entry)
        print("added %s to %s" % (json.dumps(entry, ensure_ascii=False), _write_config(root, cfg)))
        return 0
    if cmd == "status":
        present = os.path.isfile(os.path.join(root, CONFIG_NAME))
        active = (present and cfg.get("enabled") is not False) or _env_on("MASTER_UI_LINT")
        if _env_on("MASTER_UI_LINT_OFF"):
            active = False
        design = load_design(root, cfg)
        valid, invalid = classify_ignores(cfg)
        print("ui-design-lint: %s" % ("ON" if active else "OFF"))
        print("config: %s%s" % (os.path.join(root, CONFIG_NAME) if present else "none",
                                " (unreadable: %s, defaults used)" % err if err else ""))
        print("env: MASTER_UI_LINT=%s MASTER_UI_LINT_OFF=%s MASTER_UI_LINT_GATE=%s" % (
            os.environ.get("MASTER_UI_LINT", ""), os.environ.get("MASTER_UI_LINT_OFF", ""),
            os.environ.get("MASTER_UI_LINT_GATE", "")))
        print("extensions: %s" % " ".join(ui_extensions(cfg)))
        print("DESIGN.md: %s (colors %d, lengths %d, z-index %d, length_base %s)" % (
            rel_to(root, design.path) if design.path else "not found", len(design.colors), len(design.lengths),
            len(design.z), design.length_base))
        print("browser gate: %s, deep pass: %s, quiet: %s" % (
            cfg.get("browser_gate", True) is not False and not _env_off("MASTER_UI_LINT_GATE"),
            cfg.get("deep", True) is not False, cfg.get("quiet") is True))
        print("ignores: %d valid" % len(valid))
        for e in valid:
            print("  ok   %s" % json.dumps(e, ensure_ascii=False))
        for e, why in invalid:
            print("  SKIP %s (%s)" % (json.dumps(e, ensure_ascii=False), why))
        return 0
    if cmd == "scan":
        deep = _flag(args, "--deep")
        as_json = _flag(args, "--json")
        if not args:
            print("usage: scan PATH... [--deep] [--json] [--root DIR]", file=sys.stderr)
            return 2
        files = [p for p in walk_ui(args, ui_extensions(cfg)) if file_ext(p) in ui_extensions(cfg)]
        findings, _ = scan_files(files, root, cfg, deep=deep)
        if as_json:
            print(json.dumps({"files": len(files), "findings": [f.as_dict() for f in findings]}, indent=2))
        else:
            for f in findings:
                d = f.as_dict()
                print("%s %s:%d %s %s" % (d["rule"], d["file"], d["line"], d["value"], d["detail"]))
            print("%d finding(s) in %d file(s)" % (len(findings), len(files)))
        return 1 if findings else 0
    print("unknown command: %s (see --help)" % cmd, file=sys.stderr)
    return 2


# ---------------------------------------------------------------- self-test

def self_test():
    import shutil
    failures = []

    def check(name, cond):
        print("%s %s" % ("PASS" if cond else "FAIL", name))
        if not cond:
            failures.append(name)

    tmp = tempfile.mkdtemp(prefix="ui-lint-selftest-")
    saved_env = {k: os.environ.get(k) for k in ("MASTER_UI_LINT", "MASTER_UI_LINT_OFF", "MASTER_UI_LINT_GATE",
                                                "MASTER_UI_LINT_EXT", "MASTER_UI_LINT_STATE_DIR")}
    for k in saved_env:
        os.environ.pop(k, None)
    try:
        proj = os.path.join(tmp, "proj")
        os.makedirs(os.path.join(proj, "src"))
        state_dir = os.path.join(tmp, "state")

        def write(rel, text):
            p = os.path.join(proj, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(text)
            return p

        def post(path, sid="s1", tool="Edit"):
            return evaluate({"session_id": sid, "cwd": proj, "hook_event_name": "PostToolUse", "tool_name": tool,
                             "tool_input": {"file_path": path}}, state_dir)

        def ctx(out):
            return (out or {}).get("hookSpecificOutput", {}).get("additionalContext", "")

        bad = write("src/Bad.tsx", (
            "export function Bad() {\n"
            "  return (<div onClick={() => go()} style={{color: '#123456', padding: '13px'}}>\n"
            "    <img src=\"/a.png\" />\n"
            "    <a href=\"/x\" aria-hidden=\"true\">x</a>\n"
            "    <span tabIndex={2}>y</span>\n"
            "    <button className=\"outline-none transition-all\">b</button>\n"
            "  </div>);\n}\n"))
        check("not opted in: silent", post(bad) is None)

        with open(os.path.join(proj, CONFIG_NAME), "w") as fh:
            json.dump({"enabled": True}, fh)
        write("DESIGN.md", "# Design\nPrimary #0a84ff, text #1d1d1f.\nSpacing: 4px 8px 12px 16px 24px.\n"
                           "z-index scale: 10 20 30 1000\n")
        out = post(bad)
        text = ctx(out)
        for rule in ("token-drift-color", "token-drift-length", "click-without-keyboard", "img-missing-alt",
                     "aria-hidden-focusable", "positive-tabindex", "outline-removed", "transition-all"):
            check("immediate finds %s" % rule, "[%s]" % rule in text)
        check("first message carries triage note", "Triage:" in text)
        check("second identical edit is silent (dedupe)", post(bad) is None)

        good = write("src/Good.tsx", (
            "export function Good() {\n"
            "  return (<button className=\"text-[#0a84ff] p-[12px] focus-visible:ring-2\" onClick={go}>\n"
            "    <img src=\"/a.png\" alt=\"\" />\n"
            "    {/* <div onClick={x}> commented out */}\n"
            "    <a href=\"#fade\">top</a>\n"
            "  </button>);\n}\n"))
        check("clean file: silent", post(good) is None)

        css = write("src/a.css", (
            ":root { --brand: #ff00aa; }\n"
            ".a { color: #ff00aa; transition: all .2s; }\n"
            ".b { color: #00ff00; } /* ui-guard-allow token-drift-color: user confirmed status green for alerts */\n"
            ".c { outline: none; }\n"
            "/* ui-guard-allow transition-all: short */\n"
            ".d { transition: all 1s; }\n"))
        text = ctx(post(css))
        check("css drift reported", "#ff00aa" in text)
        check("custom property definition not reported", "L1 " not in text and "a.css:1 " not in text)
        check("inline allow with reason suppresses", "#00ff00" not in text)
        check("short allow reason reported", "[allow-without-reason]" in text)
        check("short allow does not suppress", "a.css:6 [transition-all]" in text)
        check("outline none without focus-visible", "[outline-removed]" in text)

        html = write("src/page.html", "<meta name=\"viewport\" content=\"width=device-width, maximum-scale=1\">\n")
        check("zoom blocked", "[zoom-blocked]" in ctx(post(html)))

        nodesign = os.path.join(tmp, "nodesign")
        os.makedirs(nodesign)
        with open(os.path.join(nodesign, CONFIG_NAME), "w") as fh:
            json.dump({"enabled": True}, fh)
        p = os.path.join(nodesign, "x.css")
        with open(p, "w") as fh:
            fh.write(".x { color: #abcdef; }\n")
        out = evaluate({"session_id": "s9", "cwd": nodesign, "hook_event_name": "PostToolUse", "tool_name": "Write",
                        "tool_input": {"file_path": p}}, state_dir)
        check("no DESIGN.md: one reminder, no drift", "no DESIGN.md" in ctx(out) and "#abcdef" not in ctx(out))
        check("no DESIGN.md reminder only once", evaluate({"session_id": "s9", "cwd": nodesign,
              "hook_event_name": "PostToolUse", "tool_name": "Write", "tool_input": {"file_path": p}}, state_dir) is None)

        check("non-UI file ignored", post(write("src/util.ts", "const c = '#123456';\n")) is None)

        deep_src = write("src/Deep.tsx", (
            "export const D = () => (<section>\n"
            "  <p className=\"uppercase tracking-widest text-xs\">One</p>\n"
            "  <h1>Title</h1>\n"
            "  <p className=\"uppercase tracking-wider text-xs\">Two</p>\n"
            "  <h2>Sub</h2>\n"
            "  <div className=\"card\"><div className=\"card\">inner</div></div>\n"
            "  <span className=\"bg-gradient-to-r from-sky-500 bg-clip-text text-transparent\">g</span>\n"
            "  <div className=\"animate-bounce z-[9999]\">!</div>\n"
            "  <input placeholder=\"Email\" />\n"
            "</section>);\n"))
        post(deep_src, sid="s2")
        tr = os.path.join(tmp, "t.jsonl")

        def transcript(*uses):
            with open(tr, "w") as fh:
                for name, inp in uses:
                    fh.write(json.dumps({"type": "assistant", "message": {"content": [
                        {"type": "tool_use", "name": name, "input": inp}]}}) + "\n")

        transcript(("Edit", {"file_path": deep_src}))
        stop = {"session_id": "s2", "cwd": proj, "hook_event_name": "Stop", "stop_hook_active": False,
                "transcript_path": tr, "last_assistant_message": "Done."}
        out = evaluate(stop, state_dir) or {}
        reason = out.get("reason", "")
        check("stop without browser evidence blocks", out.get("decision") == "block" and "browser gate" in reason)
        for rule in ("kicker-above-heading", "nested-cards", "gradient-text", "motion-without-reduced-motion",
                     "z-index-unscaled", "placeholder-as-label"):
            check("deep finds %s" % rule, "[%s]" % rule in reason)
        check("deep does not repeat immediate rules", "[token-drift-color]" not in reason)
        check("second stop without new edits is silent", evaluate(stop, state_dir) is None)

        post(deep_src, sid="s3")
        transcript(("Edit", {"file_path": deep_src}), ("mcp__playwright__browser_take_screenshot", {}))
        out = evaluate(dict(stop, session_id="s3"), state_dir) or {}
        check("evidence after edit: no block, deep as context",
              "decision" not in out and "deep pass" in ctx(out))

        post(deep_src, sid="s4")
        transcript(("Edit", {"file_path": deep_src}), ("Bash", {"command": "npx playwright test e2e/home.spec.ts"}))
        check("playwright test counts as evidence", (evaluate(dict(stop, session_id="s4"), state_dir) or {})
              .get("decision") is None)

        post(deep_src, sid="s5")
        transcript(("Bash", {"command": "playwright-cli screenshot"}), ("Edit", {"file_path": deep_src}))
        check("evidence before the edit does not count", (evaluate(dict(stop, session_id="s5"), state_dir) or {})
              .get("decision") == "block")

        post(deep_src, sid="s6")
        transcript(("Edit", {"file_path": deep_src}))
        out = evaluate(dict(stop, session_id="s6", last_assistant_message="Layout changed; not verified in a browser."),
                       state_dir) or {}
        check("'not verified' label passes the gate", out.get("decision") is None)

        post(deep_src, sid="s7")
        out = evaluate(dict(stop, session_id="s7", stop_hook_active=True), state_dir)
        check("stop_hook_active: silent", out is None)

        post(deep_src, sid="s8")
        transcript(("Edit", {"file_path": os.path.join(proj, "src/other.tsx")}))
        out = evaluate(dict(stop, session_id="s8"), state_dir) or {}
        check("transcript without this edit: gate fail-open", out.get("decision") is None)

        for k, cmd in enumerate(("xcrun simctl io booted screenshot shot.png", "adb exec-out screencap -p > shot.png")):
            sid = "s%d" % (20 + k)
            post(deep_src, sid=sid)
            transcript(("Edit", {"file_path": deep_src}), ("Bash", {"command": cmd}))
            check("device screenshot counts as evidence: %s" % cmd.split()[0],
                  (evaluate(dict(stop, session_id=sid), state_dir) or {}).get("decision") is None)

        post(deep_src, sid="s22")
        transcript(("Edit", {"file_path": deep_src}),
                   ("Agent", {"description": "visual check", "prompt": "Run the ui-design-reviewer recipe on /"}))
        check("ui-design-reviewer subagent counts as evidence",
              (evaluate(dict(stop, session_id="s22"), state_dir) or {}).get("decision") is None)

        post(deep_src, sid="s23")
        transcript(("Edit", {"file_path": deep_src}), ("Bash", {"command": "npm run build"}))
        out = evaluate(dict(stop, session_id="s23"), state_dir) or {}
        check("non-evidence command still blocks, reason names the reviewer prompt",
              out.get("decision") == "block" and "ui-design-reviewer" in out.get("reason", ""))

        lessproj = os.path.join(tmp, "lessproj")
        os.makedirs(lessproj)
        with open(os.path.join(lessproj, CONFIG_NAME), "w") as fh:
            json.dump({"enabled": True, "extensions": [".less"]}, fh)
        lp = os.path.join(lessproj, "a.less")
        with open(lp, "w") as fh:
            fh.write(".a { transition: all .3s; }\n")
        out = evaluate({"session_id": "s24", "cwd": lessproj, "hook_event_name": "PostToolUse", "tool_name": "Edit",
                        "tool_input": {"file_path": lp}}, state_dir)
        check("config extensions reach PostToolUse", "[transition-all]" in ctx(out))

        hero = write("src/Hero.tsx", (
            "export const H = () => (<header style={{background: 'radial-gradient(circle, #0a84ff, transparent)'}}>\n"
            "  <span className=\"rounded-full border px-3 uppercase tracking-widest text-xs\">New</span>\n"
            "  <h1 style={{fontFamily: 'Playfair Display'}}>Hi</h1>\n"
            "  <p className=\"uppercase tracking-wide text-xs\">a</p>\n"
            "  <p className=\"uppercase tracking-wide text-xs\">b</p>\n"
            "  <p className=\"uppercase tracking-wide text-xs\">c</p>\n"
            "  <p style={{fontFamily: 'Inter'}}>x</p><p style={{fontFamily: 'Lora'}}>y</p>\n"
            "  <code style={{fontFamily: 'Fira Code'}}>z</code>\n"
            "</header>);\n"))
        found, _ = scan_files([hero], proj, load_config(proj)[0], deep=True, immediate=False)
        rules_found = {f.rule for f in found}
        for rule in ("hero-eyebrow-chip", "eyebrow-overuse", "font-family-count", "radial-halo"):
            check("deep finds %s" % rule, rule in rules_found)

        os.environ["MASTER_UI_LINT_OFF"] = "1"
        check("MASTER_UI_LINT_OFF disables", post(bad, sid="s10") is None)
        del os.environ["MASTER_UI_LINT_OFF"]

        cwd0 = os.getcwd()
        os.chdir(proj)
        try:
            rc_bad = cli(["ignore-file", "src/Bad.tsx", "--reason", "fixture file for tests"])
            rc_rule = cli(["ignore-rule", "transition-all", "--reason", "user wants this off"])
            rc_star = cli(["ignore-value", "transition-all", "*", "--reason", "too broad for agent"])
            rc_val = cli(["ignore-value", "token-drift-color", "#123456", "--reason", "agent: brand legacy color",
                          "--file", "src/Bad.tsx"])
            rc_noreason = cli(["ignore-value", "token-drift-color", "#123456"])
        finally:
            os.chdir(cwd0)
        check("broad ignores refused without approval", rc_bad == 2 and rc_rule == 2 and rc_star == 2)
        check("value ignore accepted", rc_val == 0)
        check("ignore without reason refused", rc_noreason == 2)
        cfg, _ = load_config(proj)
        found, _ = scan_files([bad], proj, cfg)
        rules_left = {f.rule for f in found}
        check("value ignore applied", "token-drift-color" not in rules_left and "click-without-keyboard" in rules_left)
        cfg["ignore"].append({"file": "src/**", "reason": "no approval flag here"})
        valid, invalid = classify_ignores(cfg)
        check("unapproved file-wide entry skipped", len(invalid) == 1 and len(valid) == 1)
        check("glob ** matches nested", glob_match("src/a/b.css", "src/**/*.css") and not glob_match("lib/a.css", "src/**"))
        check("evaluate never raises on junk", evaluate("junk") is None and evaluate({"hook_event_name": "Stop"}) is None)
    finally:
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d failure(s)" % len(failures))
    return 1 if failures else 0


def main(argv):
    if argv and argv[0] == "--self-test":
        return self_test()
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv:
        try:
            return cli(argv)
        except Exception as e:  # CLI errors are reported, not hidden
            print("error: %s" % e, file=sys.stderr)
            return 2
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else None
    except Exception:
        return 0
    out = evaluate(payload)
    if out:
        sys.stdout.write(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
