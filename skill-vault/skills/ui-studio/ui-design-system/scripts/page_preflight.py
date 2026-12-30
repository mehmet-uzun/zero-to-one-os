#!/usr/bin/env python3
"""Mechanical preflight checks for a built HTML page. Standard library only.

Reads the HTML plus its inline <style> blocks, style attributes and inline
scripts (add external stylesheets with --css). Reports FAIL, WARN and INFO
findings; exit code 1 when any FAIL remains. It cannot judge rhythm,
composition or rendered size: those need screenshots. Contrast is read from the
stylesheet only; inherited colours, images and gradients need a rendered check
(wcag-a11y-auditor's axe run).

Checks:
  document     doctype, <html lang>, viewport meta (zoom must not be blocked), <title>
  structure    exactly one <h1>, <img> without alt, clickable <div>/<span>,
               skipped heading levels, buttons without an accessible name
  contrast     CSS colour pairs below WCAG AA (4.5:1, 3:1 for large text): each rule's
               color against its own solid background, else its base selector's
               (.btn for .btn:hover), else an ancestor's (.hero for .hero h1), else the
               page background (WARN when the selector names an ancestor), with custom
               properties resolved; dark-scheme rules judged in their own context
  focus        outline removed without any :focus-visible rule
  motion       transition: all; motion without prefers-reduced-motion; window scroll listeners
  defaults     eyebrow/kicker classes vs ceil(sections/3), duplicate CTA intent,
               gradient text, coloured side stripes > 1px, section-number labels
  tokens       raw colour literals outside custom-property declarations
  content      <!-- inferred: ... --> markers listed for the handoff

Usage:
  python3 page_preflight.py index.html
  python3 page_preflight.py index.html --css dist/app.css --json
"""
import argparse
import json
import math
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

INTENTS = {
    "contact": ["get in touch", "contact", "contact us", "let's talk", "lets talk", "talk to us", "start a project",
                "start something", "reach out", "say hello", "book a call", "schedule a call", "work with us"],
    "signup": ["get started", "start free", "sign up", "sign up free", "try free", "try it free", "create account",
               "create an account", "start trial", "start free trial", "start your free trial", "join", "join now",
               "get access", "get early access", "join the waitlist"],
    "demo": ["book a demo", "request a demo", "get a demo", "see a demo", "watch demo", "watch the demo", "see it in action"],
    "work": ["view work", "see work", "see our work", "see selected work", "view selected work", "browse projects",
             "view projects", "our work", "view portfolio"],
    "learn": ["learn more", "read more", "find out more", "discover more", "explore"],
    "buy": ["buy now", "shop now", "order now", "purchase", "add to cart", "get it now"],
    "download": ["download", "download now", "get the app", "install"],
}
EYEBROW_RE = re.compile(r"(^|[-_\s])(eyebrow|kicker|overline|pretitle|pre-title|supertitle)([-_\s]|$)", re.I)
CTA_CLASS_RE = re.compile(r"(^|[-_\s])(btn|button|cta)([-_\s]|$)", re.I)
SECTION_NUM_RE = re.compile(r"(?<![\d.])0\d{1,2}\s*[/·.]\s*\S")
COLOR_LITERAL_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|oklch|oklab|lab|lch)\(", re.I)
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.doctype = False
        self.lang = None
        self.viewport = None
        self.title = ""
        self.h1 = 0
        self.sections = 0
        self.img_no_alt = 0
        self.click_div = []
        self.eyebrows = 0
        self.css = []
        self.js = []
        self.text = []
        self.comments = []
        self.ctas = []
        self._mode = None
        self._buf = []
        self._cta_depth = 0
        self._cta_text = []
        self._stack = []
        self.headings = []
        self.unnamed_buttons = 0
        self._open = []
        self._buttons = []
        self._svg = 0

    def handle_decl(self, decl):
        if decl.lower().startswith("doctype"):
            self.doctype = True

    def _hidden(self):
        return any(hidden for _, hidden in self._open)

    def _close_buttons(self):
        while self._buttons and self._buttons[-1][0] > len(self._open):
            _, named, text = self._buttons.pop()
            if not named and not " ".join(text).strip():
                self.unnamed_buttons += 1

    def _button_start(self, tag, a):
        role = a.get("role", "").lower()
        aria_name = any(a.get(k, "").strip() for k in ("aria-label", "aria-labelledby", "title"))
        if tag == "input":
            kind = a.get("type", "").lower()
            if kind in ("submit", "reset") or (kind == "image" and a.get("alt", "").strip()):
                return
            if kind in ("button", "image") and not (aria_name or a.get("value", "").strip()):
                self.unnamed_buttons += 1
            return
        if tag == "button" or role == "button":
            if a.get("aria-hidden", "").lower() == "true" or "hidden" in a:
                return
            self._buttons.append([len(self._open) + 1, aria_name, []])

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        cls = a.get("class", "")
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))
        elif a.get("role", "").lower() == "heading" and a.get("aria-level", "").isdigit():
            self.headings.append(int(a["aria-level"]))
        if tag in ("button", "input") or a.get("role", "").lower() == "button":
            self._button_start(tag, a)
        if tag == "img" and a.get("alt", "").strip() and not self._hidden():
            for b in self._buttons:
                b[1] = True
        if tag == "svg":
            self._svg += 1
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "meta" and a.get("name", "").lower() == "viewport":
            self.viewport = a.get("content", "")
        elif tag == "h1":
            self.h1 += 1
        elif tag == "section":
            self.sections += 1
        elif tag == "img" and "alt" not in a:
            self.img_no_alt += 1
        if tag in ("div", "span", "li", "p") and "onclick" in a:
            self.click_div.append((tag, a.get("role", ""), a.get("tabindex", "")))
        if cls and EYEBROW_RE.search(cls):
            self.eyebrows += 1
        if a.get("style"):
            self.css.append(tag + "[style]{" + a["style"] + "}")
        if tag in ("style", "script") or (tag == "title" and not self._svg):
            self._mode = tag
            self._buf = []
            return
        if tag not in VOID:
            self._open.append((tag, a.get("aria-hidden", "").lower() == "true"))
        is_cta = tag == "button" or (tag == "a" and (CTA_CLASS_RE.search(cls) or a.get("role") == "button"))
        if is_cta and self._cta_depth == 0:
            self._cta_depth = 1
            self._cta_text = [a.get("aria-label", "")] if a.get("aria-label") and tag == "button" else []
        elif self._cta_depth and tag not in VOID:
            self._cta_depth += 1

    def handle_endtag(self, tag):
        if self._mode == tag:
            content = "".join(self._buf)
            if tag == "style":
                self.css.append(content)
            elif tag == "script":
                self.js.append(content)
            elif tag == "title":
                self.title = content.strip()
            self._mode = None
            return
        if tag == "svg" and self._svg:
            self._svg -= 1
        if any(t == tag for t, _ in self._open):
            while self._open:
                if self._open.pop()[0] == tag:
                    break
            self._close_buttons()
        if self._cta_depth and tag not in VOID:
            self._cta_depth -= 1
            if self._cta_depth == 0:
                label = " ".join("".join(self._cta_text).split())
                if label:
                    self.ctas.append(label)

    def handle_data(self, data):
        if self._mode:
            self._buf.append(data)
            return
        self.text.append(data)
        if self._cta_depth:
            self._cta_text.append(data)
        if self._buttons and not self._hidden():
            for b in self._buttons:
                b[2].append(data)

    def close(self):
        super().close()
        self._open = []
        self._close_buttons()

    def handle_comment(self, data):
        self.comments.append(data.strip())


def norm_label(s):
    s = s.lower().replace("’", "'")
    s = re.sub(r"[^\w' ]+", " ", s)
    return " ".join(s.split())


def intent_of(label):
    for intent, phrases in INTENTS.items():
        for p in phrases:
            if label == p or label.startswith(p + " "):
                return intent
    return None


def rule_blocks(css):
    return re.findall(r"([^{}]*)\{([^{}]*)\}", css)


NAMED_COLORS = {"white": (255, 255, 255, 1.0), "black": (0, 0, 0, 1.0), "gray": (128, 128, 128, 1.0),
                "grey": (128, 128, 128, 1.0), "silver": (192, 192, 192, 1.0), "red": (255, 0, 0, 1.0),
                "transparent": (0, 0, 0, 0.0)}
PAGE_SELECTORS = {"html", "body", ":root"}
CONTRAST_LIMIT = 20


def css_blocks(css):
    """Yield (at-rule chain, selector, body) for every style rule, keeping @media context."""
    out, stack, buf = [], [], []
    for ch in css:
        if ch == "{":
            stack.append("".join(buf).strip())
            buf = []
        elif ch == "}":
            body = "".join(buf)
            buf = []
            if stack:
                prelude = stack.pop()
                if prelude and not prelude.startswith("@"):
                    out.append((tuple(x.lower() for x in stack if x.startswith("@")), prelude, body))
        else:
            buf.append(ch)
    return out


def declarations(body):
    decls = {}
    for part in body.split(";"):
        if ":" in part:
            prop, value = part.split(":", 1)
            decls[prop.strip().lower()] = re.sub(r"\s*!important\s*$", "", value.strip(), flags=re.I)
    return decls


def resolve_vars(value, variables, depth=0):
    if depth > 8 or "var(" not in value:
        return value

    def sub(m):
        name, fallback = m.group(1), m.group(2)
        if name in variables:
            return variables[name]
        return fallback.strip() if fallback is not None else ""

    return resolve_vars(re.sub(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*))?\)", sub, value), variables, depth + 1)


def parse_color(value):
    v = value.strip().lower()
    if v in NAMED_COLORS:
        return NAMED_COLORS[v]
    m = re.fullmatch(r"#([0-9a-f]{3,8})", v)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) not in (6, 8):
            return None
        alpha = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)
    m = re.fullmatch(r"rgba?\(([^()]*)\)", v)
    if not m:
        return None
    parts = [x for x in re.split(r"[\s,/]+", m.group(1)) if x]
    if len(parts) not in (3, 4):
        return None
    try:
        rgb = [float(x[:-1]) * 2.55 if x.endswith("%") else float(x) for x in parts[:3]]
        alpha = 1.0
        if len(parts) == 4:
            alpha = float(parts[3][:-1]) / 100 if parts[3].endswith("%") else float(parts[3])
    except ValueError:
        return None
    return (rgb[0], rgb[1], rgb[2], alpha)


def over(top, bottom):
    a = top[3]
    return tuple(top[i] * a + bottom[i] * (1 - a) for i in range(3)) + (1.0,)


def luminance(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(fg, bg):
    hi, lo = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def font_px(value):
    m = re.fullmatch(r"([\d.]+)(px|rem|em|pt)", value.strip().lower())
    if not m:
        return 16.0
    n = float(m.group(1))
    return {"px": n, "rem": n * 16, "em": n * 16, "pt": n * 4 / 3}[m.group(2)]


def background_of(decls, variables):
    """Solid background colour of a rule, None when it has none, False when it is not a plain colour."""
    raw = decls.get("background-color") or decls.get("background")
    if raw is None:
        return None
    value = resolve_vars(raw, variables).strip()
    if not value:
        return False
    return parse_color(value) or False


COMBINATOR_RE = re.compile(r"\s*([>+~])\s*|\s+")
PSEUDO_RE = re.compile(r"::?[\w-]+(?:\([^()]*\))?")


def compounds(selector):
    """[(combinator before, compound)] of one complex selector, e.g. '.a > b' -> [(None,'.a'), ('>','b')]."""
    s, out, pos, comb = selector.strip(), [], 0, None
    for m in COMBINATOR_RE.finditer(s):
        out.append((comb, s[pos:m.start()]))
        comb, pos = m.group(1) or " ", m.end()
    out.append((comb, s[pos:]))
    return [(c, x) for c, x in out if x]


def selector_key(parts, strip=True):
    """Normalised selector text; strip=True also removes pseudo-classes and pseudo-elements."""
    text = ""
    for comb, compound in parts:
        bare = PSEUDO_RE.sub("", compound) if strip else compound
        if not bare:
            return ""
        text += bare if comb is None else (" " + bare if comb == " " else " %s %s" % (comb, bare))
    return text.lower()


def background_candidates(selector):
    """Selectors whose background is the likely backdrop of `selector`, nearest first, plus whether
    the selector names an ancestor. '.btn:hover' -> '.btn'; '.hero .in h1' -> '.hero .in', '.in', '.hero'."""
    parts = compounds(selector)
    keys = []
    base = selector_key(parts)
    if base and base != selector_key(parts, strip=False):
        keys.append(base)
    has_ancestor = False
    for i in range(len(parts) - 2, -1, -1):
        if parts[i + 1][0] not in (" ", ">"):
            continue
        has_ancestor = True
        for key in (selector_key(parts[:i + 1]), selector_key([(None, parts[i][1])])):
            if key and key not in keys:
                keys.append(key)
    return keys, has_ancestor


def contrast_findings(css):
    """Low-contrast colour pairs read from CSS rules, judged per colour-scheme context.

    Returns (level, message) pairs. A rule without its own background is measured against the
    background of its base selector (pseudo-classes removed), then of an ancestor named in the
    selector, then of the page. When only the page background is known but the selector names an
    ancestor, the finding is a WARN: the ancestor may paint its own background through a class or
    rule the stylesheet scan cannot tie to it.
    """
    blocks = css_blocks(css)
    contexts = {"light": [], "dark": []}
    for chain, selector, body in blocks:
        if any("print" in c for c in chain):
            continue
        dark = any("prefers-color-scheme" in c and "dark" in c for c in chain)
        contexts["dark" if dark else "light"].append((selector, declarations(body)))
    light_vars = {}
    for _, decls in contexts["light"]:
        light_vars.update({k: v for k, v in decls.items() if k.startswith("--")})
    dark_vars = dict(light_vars)
    for _, decls in contexts["dark"]:
        dark_vars.update({k: v for k, v in decls.items() if k.startswith("--")})
    found = []
    for name, variables, default_page in (("light", light_vars, (255, 255, 255, 1.0)), ("dark", dark_vars, None)):
        rules = contexts[name]
        page = default_page
        for selector, decls in rules:
            if {x.strip().lower() for x in selector.split(",")} & PAGE_SELECTORS:
                bg = background_of(decls, variables)
                if bg:
                    page = over(bg, page or (255, 255, 255, 1.0)) if bg[3] < 1 else bg
        if page is None:
            continue
        backgrounds = {}
        for selector, decls in (contexts["light"] + rules if name == "dark" else rules):
            bg = background_of(decls, variables)
            if bg is None:
                continue
            for part in selector.split(","):
                key = selector_key(compounds(part), strip=False)
                if key and key == selector_key(compounds(part)):
                    backgrounds[key] = bg
        for selector, decls in rules:
            if "color" not in decls or re.search(r":disabled|\[disabled|aria-disabled", selector):
                continue
            fg = parse_color(resolve_vars(decls["color"], variables))
            if fg is None or fg[3] == 0:
                continue
            own = background_of(decls, variables)
            if own is False:
                continue
            for part in (selector.split(",") if own is None else [selector]):
                level, bg = "FAIL", own
                if bg is None:
                    keys, has_ancestor = background_candidates(part)
                    bg = next((backgrounds[k] for k in keys if k in backgrounds), None)
                    if bg is False:
                        continue
                    if bg is None and has_ancestor:
                        level = "WARN"
                base = page if bg is None else (over(bg, page) if bg[3] < 1 else bg)
                text = over(fg, base) if fg[3] < 1 else fg
                ratio = contrast(text, base)
                size = font_px(decls.get("font-size", "16px"))
                weight = decls.get("font-weight", "400").strip().lower()
                bold = weight in ("bold", "bolder") or (weight.isdigit() and int(weight) >= 700)
                need = 3.0 if size >= 24 or (bold and size >= 18.66) else 4.5
                if ratio >= need:
                    continue
                where = " (dark scheme)" if name == "dark" else ""
                msg = "%s%s: %s on %s is %.2f:1, needs %g:1" % (
                    " ".join(part.split())[:60], where, decls["color"].strip(),
                    "#%02x%02x%02x" % tuple(int(round(x)) for x in base[:3]), ratio, need)
                if level == "WARN":
                    msg += ("; measured on the page background, an ancestor in the selector may paint its own:"
                            " confirm with a rendered check")
                found.append((level, msg))
    unique = []
    for item in found:
        if item not in unique:
            unique.append(item)
    return unique


def check(path, extra_css):
    findings = []

    def add(level, rule, msg):
        findings.append({"level": level, "rule": rule, "message": msg})

    html = Path(path).read_text(encoding="utf-8", errors="replace")
    p = PageParser()
    p.feed(html)
    p.close()
    css = "\n".join(p.css + [Path(c).read_text(encoding="utf-8", errors="replace") for c in extra_css])
    js = "\n".join(p.js)
    css_nocomment = re.sub(r"/\*.*?\*/", "", css, flags=re.S)

    # document
    if not p.doctype:
        add("FAIL", "doctype", "missing <!DOCTYPE html>")
    if not p.lang:
        add("FAIL", "html-lang", "<html> has no lang attribute")
    if p.viewport is None:
        add("FAIL", "viewport", "missing <meta name=\"viewport\">")
    else:
        vp = p.viewport.replace(" ", "").lower()
        if "user-scalable=no" in vp or "user-scalable=0" in vp or re.search(r"maximum-scale=1(\.0*)?(,|$)", vp):
            add("FAIL", "zoom-blocked", f"viewport blocks zoom: {p.viewport!r}")
    if not p.title:
        add("WARN", "title", "missing or empty <title>")

    # structure
    if p.h1 == 0:
        add("FAIL", "h1", "no <h1>")
    elif p.h1 > 1:
        add("WARN", "h1", f"{p.h1} <h1> elements; one page-level <h1> is the default")
    if p.img_no_alt:
        add("FAIL", "img-alt", f"{p.img_no_alt} <img> without alt (decorative images use alt=\"\")")
    skips = ["h%d -> h%d" % (a, b) for a, b in zip(p.headings, p.headings[1:]) if b > a + 1]
    if skips:
        add("FAIL", "heading-skip", "heading level skipped: %s; go down one level at a time" % ", ".join(skips))
    if p.unnamed_buttons:
        add("FAIL", "button-no-name", "%d button(s) without an accessible name (text, aria-label, aria-labelledby or title)"
            % p.unnamed_buttons)
    for tag, role, tabindex in p.click_div:
        if role or tabindex:
            add("WARN", "clickable-non-control", f"<{tag} onclick> with role/tabindex: use a real <button> or <a href>")
        else:
            add("FAIL", "clickable-non-control", f"<{tag} onclick> is invisible to keyboard and screen readers")

    # contrast
    low = contrast_findings(css_nocomment)
    for level, msg in low[:CONTRAST_LIMIT]:
        add(level, "low-contrast", msg)
    if len(low) > CONTRAST_LIMIT:
        add("INFO", "low-contrast", "%d more low-contrast rule(s) not listed" % (len(low) - CONTRAST_LIMIT))

    # focus
    if re.search(r"outline\s*:\s*(none|0)\b", css_nocomment) and ":focus-visible" not in css_nocomment:
        add("FAIL", "focus-removed", "outline removed and no :focus-visible rule exists")

    # motion
    if re.search(r"transition(-property)?\s*:\s*all\b", css_nocomment) or re.search(r"\btransition-all\b", html):
        add("FAIL", "transition-all", "transition: all; name the animated properties")
    has_motion = re.search(r"\btransition\s*:|transition-property|\banimation\s*:|animation-name|@keyframes|animation-timeline",
                           css_nocomment) or re.search(r"\.animate\(|gsap\.|motion\.|requestAnimationFrame", js)
    has_reduced = "prefers-reduced-motion" in css_nocomment or re.search(r"prefers-reduced-motion|useReducedMotion", js)
    if has_motion and not has_reduced:
        add("FAIL", "reduced-motion", "motion present but no prefers-reduced-motion handling")
    if re.search(r"addEventListener\(\s*['\"]scroll['\"]", js):
        add("WARN", "scroll-listener", "scroll event listener; use IntersectionObserver or scroll-driven animations")

    # defaults
    sections = max(1, p.sections)
    ceiling = math.ceil(sections / 3)
    if p.eyebrows > ceiling:
        add("FAIL", "eyebrow-ceiling", f"{p.eyebrows} eyebrow/kicker elements for {sections} section(s); ceiling is {ceiling}")
    elif p.eyebrows:
        add("WARN", "eyebrow", f"{p.eyebrows} eyebrow/kicker element(s); a kicker above a heading is a default, keep only if the brief asks")
    by_intent = {}
    for raw in p.ctas:
        label = norm_label(raw)
        intent = intent_of(label)
        if intent:
            by_intent.setdefault(intent, set()).add(label)
    for intent, labels in sorted(by_intent.items()):
        if len(labels) > 1:
            add("FAIL", "duplicate-cta-intent", f"{intent} intent has {len(labels)} labels: {', '.join(sorted(labels))}; pick one")
    for selector, body in rule_blocks(css_nocomment):
        if re.search(r"background-clip\s*:\s*text", body) and "gradient(" in body:
            add("WARN", "gradient-text", f"gradient text on '{selector.strip()[:60]}'")
        for m in re.finditer(r"border-(left|right|inline-start|inline-end)(-width)?\s*:\s*(\d+(?:\.\d+)?)px", body):
            if float(m.group(3)) > 1:
                add("WARN", "side-stripe", f"{m.group(3)}px border-{m.group(1)} on '{selector.strip()[:60]}'; use a full border, tint or icon")
    visible = " ".join(" ".join(p.text).split())
    nums = SECTION_NUM_RE.findall(visible)
    if len(nums) >= 2:
        add("WARN", "section-numbers", f"{len(nums)} section-number style labels (01 / ...); keep only for real sequences")

    # tokens
    literals = []
    for selector, body in rule_blocks(css_nocomment):
        for decl in body.split(";"):
            if ":" not in decl:
                continue
            prop, value = decl.split(":", 1)
            if prop.strip().startswith("--"):
                continue
            literals += COLOR_LITERAL_RE.findall(value)
    if literals:
        sample = ", ".join(sorted(set(literals))[:5])
        add("WARN", "raw-color", f"{len(literals)} raw colour literal(s) outside custom properties (e.g. {sample}); use tokens")
    if re.search(r"height\s*:\s*100vh", css_nocomment):
        add("INFO", "viewport-height", "100vh found; full-height heroes are steadier with 100dvh on mobile")

    # content
    inferred = [c for c in p.comments if c.lower().startswith("inferred")]
    if inferred:
        add("INFO", "inferred-content", f"{len(inferred)} inferred-content marker(s); list them in the handoff")

    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html", nargs="+", help="HTML file(s) to check")
    ap.add_argument("--css", action="append", default=[], help="extra stylesheet to include (repeatable)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)
    report, fails = {}, 0
    for path in args.html:
        try:
            findings = check(path, args.css)
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        report[path] = findings
        fails += sum(f["level"] == "FAIL" for f in findings)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for path, findings in report.items():
            print(f"== {path}")
            for f in findings:
                print(f"  [{f['level']}] {f['rule']}: {f['message']}")
            counts = {lvl: sum(f["level"] == lvl for f in findings) for lvl in ("FAIL", "WARN", "INFO")}
            print(f"  FAIL {counts['FAIL']}  WARN {counts['WARN']}  INFO {counts['INFO']}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
