#!/usr/bin/env python3
"""DESIGN.md lint, diff, export and token listing. Standard library only.

DESIGN.md = YAML front matter (tokens) + Markdown body (rationale). The front
matter is read with a small parser for the subset the format uses: nested
mappings, quoted or plain scalars, simple lists, comments.

Commands:
  lint   FILE                 structure, references, contrast, sections; exit 1 on errors
  diff   OLD NEW              regression gate; exit 1 on removed tokens or new contrast failures
  export FILE --format F      F = css (":root" custom properties), css-theme ("@theme" block),
                              dtcg (W3C design-token JSON)
  tokens FILE                 flattened token list with references resolved

Examples:
  python3 design_md.py lint DESIGN.md
  python3 design_md.py lint DESIGN.md --json
  python3 design_md.py diff DESIGN.old.md DESIGN.md
  python3 design_md.py export DESIGN.md --format css > tokens.css
"""
import argparse
import difflib
import json
import math
import re
import sys
from pathlib import Path

KNOWN_TOP = ["version", "name", "description", "colors", "typography", "rounded", "spacing", "components"]
TYPO_PROPS = ["fontFamily", "fontSize", "fontWeight", "lineHeight", "letterSpacing", "fontFeature", "fontVariation"]
COMPONENT_PROPS = ["backgroundColor", "textColor", "typography", "rounded", "padding", "size", "height", "width"]
STATE_WORDS = {"hover", "active", "pressed", "focus", "focus-visible", "disabled", "selected", "checked", "visited"}
SECTION_ORDER = [
    "overview", "colors", "typography", "layout", "elevation & depth", "shapes", "components",
    "motion", "responsive", "do's and don'ts", "iteration guide", "decisions log", "known gaps",
]
SECTION_ALIASES = {
    "brand & style": "overview", "layout & spacing": "layout", "elevation": "elevation & depth",
    "colours": "colors", "dos and don'ts": "do's and don'ts", "do's and don’ts": "do's and don'ts",
    "dos and donts": "do's and don'ts",
}
REF_RE = re.compile(r"\{([A-Za-z0-9_.-]+)\}")
HEX_RE = re.compile(r"^#([0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")


class Finding:
    def __init__(self, level, rule, message, line=None):
        self.level, self.rule, self.message, self.line = level, rule, message, line

    def as_dict(self):
        d = {"level": self.level, "rule": self.rule, "message": self.message}
        if self.line:
            d["line"] = self.line
        return d

    def __str__(self):
        loc = f" (line {self.line})" if self.line else ""
        return f"{self.level.upper():7} {self.rule}: {self.message}{loc}"


# ---------------------------------------------------------------- parsing

def split_front_matter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text, 0
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            return lines[1:i], "\n".join(lines[i + 1:]), i + 1
    raise ValueError("front matter starts with '---' but is never closed")


def strip_comment(s):
    m = re.search(r"\s#", s)
    return s[: m.start()].rstrip() if m else s.rstrip()


def parse_quoted(s, line_no, findings):
    q = s[0]
    out, i = [], 1
    while i < len(s):
        c = s[i]
        if q == '"' and c == "\\" and i + 1 < len(s):
            out.append({"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(s[i + 1], s[i + 1]))
            i += 2
            continue
        if c == q:
            if q == "'" and i + 1 < len(s) and s[i + 1] == "'":
                out.append("'")
                i += 2
                continue
            rest = s[i + 1:].strip()
            if rest and not rest.startswith("#"):
                findings.append(Finding("error", "syntax", f"unexpected text after quoted value: {rest!r}", line_no))
            return "".join(out)
        out.append(c)
        i += 1
    findings.append(Finding("error", "syntax", "unterminated quoted string", line_no))
    return "".join(out)


def parse_scalar(raw, line_no, findings, key):
    v = raw.strip()
    if not v:
        return None
    if v[0] in "\"'":
        return parse_quoted(v, line_no, findings)
    if v.startswith("#"):
        if HEX_RE.match(v.split()[0]):
            findings.append(Finding("error", "unquoted-hex",
                                    f"'{key}: {v.split()[0]}' is a YAML comment, the value is lost; quote it", line_no))
            return v.split()[0]
        findings.append(Finding("warning", "empty-value", f"'{key}' has only a comment as value", line_no))
        return None
    if v.startswith("{"):
        inner = strip_comment(v)
        if REF_RE.fullmatch(inner):
            findings.append(Finding("error", "unquoted-ref",
                                    f"'{key}: {inner}' parses as a YAML mapping, not a reference; quote it", line_no))
            return inner
        findings.append(Finding("error", "flow-mapping", f"flow mapping for '{key}' is not supported; use block style", line_no))
        return inner
    if v.startswith("["):
        inner = strip_comment(v)
        if inner.endswith("]"):
            return [x.strip().strip("\"'") for x in inner[1:-1].split(",") if x.strip()]
        findings.append(Finding("error", "syntax", f"unterminated list for '{key}'", line_no))
        return inner
    if v[0] in "|>":
        findings.append(Finding("error", "block-scalar", f"block scalar for '{key}' is not supported; use a quoted string", line_no))
        return ""
    return strip_comment(v)


def parse_yaml_subset(lines, first_line_no=2):
    findings = []
    root = {}
    stack = [(-1, root)]          # (indent, container)
    pending = None                 # (indent, parent, key) waiting for a child block
    for offset, raw in enumerate(lines):
        line_no = first_line_no + offset
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            findings.append(Finding("error", "tab-indent", "tabs are not allowed in YAML indentation", line_no))
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        content = raw.strip()
        if pending and indent > pending[0]:
            p_indent, p_parent, p_key = pending
            container = [] if content.startswith("- ") or content == "-" else {}
            p_parent[p_key] = container
            stack.append((p_indent, container))
        pending = None
        while len(stack) > 1 and stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if content.startswith("- ") or content == "-":
            if not isinstance(parent, list):
                findings.append(Finding("error", "syntax", "list item outside a list", line_no))
                continue
            parent.append(parse_scalar(content[1:], line_no, findings, "list item"))
            continue
        m = re.match(r"^(?P<key>\"[^\"]*\"|'[^']*'|[^:#\"'][^:]*?)\s*:(?:\s+(?P<val>.*))?$", content)
        if not m:
            findings.append(Finding("error", "syntax", f"cannot parse line: {content!r}", line_no))
            continue
        if isinstance(parent, list):
            findings.append(Finding("error", "syntax", "mapping inside a list is not supported", line_no))
            continue
        key = m.group("key").strip().strip("\"'")
        if key in parent:
            findings.append(Finding("error", "duplicate-key", f"duplicate key '{key}'", line_no))
        val = m.group("val")
        if val is None or not strip_comment(val).strip():
            parent[key] = {}
            pending = (indent, parent, key)
        else:
            parent[key] = parse_scalar(val, line_no, findings, key)
    return root, findings


def load(path):
    text = Path(path).read_text(encoding="utf-8")
    fm_lines, body, body_start = split_front_matter(text)
    if fm_lines is None:
        return {}, [], text, 0, False
    tree, findings = parse_yaml_subset(fm_lines)
    return tree, findings, body, body_start, True


# ---------------------------------------------------------------- tokens

def flatten(tree, prefix=""):
    out = {}
    if isinstance(tree, dict):
        for k, v in tree.items():
            path = f"{prefix}.{k}" if prefix else k
            if isinstance(v, dict):
                out.update(flatten(v, path))
            else:
                out[path] = v
    return out


def lookup(tree, path):
    node = tree
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def resolve(tree, value, depth=0):
    if not isinstance(value, str) or depth > 10:
        return value
    m = REF_RE.fullmatch(value.strip())
    if not m:
        return value
    target = lookup(tree, m.group(1))
    if target is None or isinstance(target, dict):
        return None
    return resolve(tree, target, depth + 1)


# ---------------------------------------------------------------- colour

def _clamp(x):
    return max(0.0, min(1.0, x))


def _srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _num(s, pct_scale=1.0):
    s = s.strip()
    if s.endswith("%"):
        return float(s[:-1]) / 100.0 * pct_scale
    return float(s)


def parse_color(value):
    """Return (r, g, b, alpha) in linear sRGB 0..1, or None if not parseable."""
    if not isinstance(value, str):
        return None
    v = value.strip().lower()
    m = HEX_RE.match(v)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return (_srgb_to_linear(r), _srgb_to_linear(g), _srgb_to_linear(b), a)
    fm = re.match(r"^(rgba?|hsla?|oklch)\((.*)\)$", v)
    if not fm:
        named = {"white": (1.0, 1.0, 1.0, 1.0), "black": (0.0, 0.0, 0.0, 1.0)}
        return named.get(v)
    fn, args = fm.group(1), fm.group(2)
    alpha = 1.0
    if "/" in args:
        args, a = args.split("/", 1)
        try:
            alpha = _num(a)
        except ValueError:
            return None
    parts = [p for p in re.split(r"[\s,]+", args.strip()) if p]
    try:
        if fn.startswith("rgb"):
            if len(parts) == 4:
                alpha = _num(parts[3])
            r, g, b = (_num(p, 255.0) / 255.0 if p.endswith("%") else float(p) / 255.0 for p in parts[:3])
            return (_srgb_to_linear(_clamp(r)), _srgb_to_linear(_clamp(g)), _srgb_to_linear(_clamp(b)), alpha)
        if fn.startswith("hsl"):
            if len(parts) == 4:
                alpha = _num(parts[3])
            h = float(parts[0].replace("deg", "")) % 360
            s, l = _num(parts[1]), _num(parts[2])
            if s > 1:
                s /= 100.0
            if l > 1:
                l /= 100.0
            c = (1 - abs(2 * l - 1)) * s
            x = c * (1 - abs((h / 60) % 2 - 1))
            mm = l - c / 2
            r1, g1, b1 = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][int(h // 60) % 6]
            return tuple(_srgb_to_linear(_clamp(t + mm)) for t in (r1, g1, b1)) + (alpha,)
        if fn == "oklch":
            L = _num(parts[0])
            if not parts[0].endswith("%") and L > 1:
                L /= 100.0
            C = _num(parts[1], 0.4)
            H = math.radians(float(parts[2].replace("deg", "")))
            a, b = C * math.cos(H), C * math.sin(H)
            l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
            m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
            s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
            r = 4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_
            g = -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_
            bb = -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_
            return (_clamp(r), _clamp(g), _clamp(bb), alpha)
    except (ValueError, IndexError):
        return None
    return None


def luminance(rgb):
    r, g, b = rgb[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(c1, c2):
    l1, l2 = sorted((luminance(c1), luminance(c2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def contrast_failures(tree):
    fails = {}
    comps = tree.get("components") if isinstance(tree.get("components"), dict) else {}
    for name, props in comps.items():
        if not isinstance(props, dict):
            continue
        fg, bg = resolve(tree, props.get("textColor")), resolve(tree, props.get("backgroundColor"))
        cf, cb = parse_color(fg), parse_color(bg)
        if not cf or not cb or cf[3] < 1 or cb[3] < 1:
            continue
        ratio = contrast(cf, cb)
        if ratio < 4.5:
            fails[name] = round(ratio, 2)
    return fails


# ---------------------------------------------------------------- lint

def body_sections(body, body_start):
    sections, in_fence = [], False
    for i, line in enumerate(body.splitlines()):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence and re.match(r"^##\s+\S", line):
            title = re.sub(r"^##\s+", "", line).strip().rstrip("#").strip()
            norm = title.lower().replace("’", "'")
            norm = re.sub(r"^\d+[.)]\s*", "", norm)
            sections.append((SECTION_ALIASES.get(norm, norm), title, body_start + i + 1))
    return sections


def lint(path):
    tree, findings, body, body_start, has_fm = load(path)
    if not has_fm:
        findings.append(Finding("warning", "no-front-matter",
                                "no YAML front matter; tokens cannot be checked (legacy prose DESIGN.md)"))
    else:
        if "name" not in tree:
            findings.append(Finding("warning", "missing-name", "front matter has no 'name'"))
        for key in tree:
            if key not in KNOWN_TOP:
                close = difflib.get_close_matches(key, KNOWN_TOP, n=1, cutoff=0.75)
                if close:
                    findings.append(Finding("warning", "unknown-key", f"top-level key '{key}' looks like a typo of '{close[0]}'"))
                else:
                    findings.append(Finding("info", "custom-key", f"custom top-level key '{key}' is preserved but not checked"))
        colors = tree.get("colors")
        if isinstance(colors, dict) and colors:
            if "primary" not in colors:
                findings.append(Finding("warning", "missing-primary", "colors defined but no 'primary' token"))
            if not tree.get("typography"):
                findings.append(Finding("warning", "missing-typography", "colors defined but no typography tokens"))
            for k, v in colors.items():
                if isinstance(v, str) and not REF_RE.fullmatch(v.strip()) and parse_color(v) is None:
                    findings.append(Finding("info", "unparsed-color", f"colors.{k} = {v!r} is not a colour this tool can evaluate"))
        typo = tree.get("typography")
        if isinstance(typo, dict):
            for role, props in typo.items():
                if not isinstance(props, dict):
                    findings.append(Finding("error", "typography-shape", f"typography.{role} must be an object of font properties"))
                    continue
                for p in props:
                    if p not in TYPO_PROPS:
                        close = difflib.get_close_matches(p, TYPO_PROPS, n=1, cutoff=0.6)
                        hint = f" (did you mean '{close[0]}'?)" if close else ""
                        findings.append(Finding("error", "typography-prop",
                                                f"typography.{role}.{p} is not a typography property and may be dropped silently{hint}"))
        comps = tree.get("components")
        if isinstance(comps, dict):
            for name, props in comps.items():
                if not isinstance(props, dict):
                    findings.append(Finding("error", "component-shape", f"components.{name} must be an object"))
                    continue
                for p, v in props.items():
                    if isinstance(v, (dict, list)):
                        if p in STATE_WORDS:
                            findings.append(Finding("error", "nested-variant",
                                                    f"components.{name}.{p} is nested; use a sibling key '{name}-{p}'"))
                        else:
                            findings.append(Finding("error", "component-shape",
                                                    f"components.{name}.{p} must be a scalar or a quoted reference"))
                    elif p not in COMPONENT_PROPS:
                        findings.append(Finding("warning", "unknown-component-prop",
                                                f"components.{name}.{p} is not a known component property"))
        flat = flatten(tree)
        referenced = set()
        for path, value in flat.items():
            values = value if isinstance(value, list) else [value]
            for item in values:
                if not isinstance(item, str):
                    continue
                for ref in REF_RE.findall(item):
                    referenced.add(ref)
                    target = lookup(tree, ref)
                    if target is None:
                        findings.append(Finding("error", "broken-ref", f"{path} -> {{{ref}}} does not exist"))
                    elif isinstance(target, dict) and not path.endswith(".typography"):
                        findings.append(Finding("error", "broken-ref", f"{path} -> {{{ref}}} points at a group, not a token"))
        for name, ratio in contrast_failures(tree).items():
            findings.append(Finding("warning", "contrast-ratio",
                                    f"components.{name} textColor/backgroundColor contrast {ratio}:1 is below 4.5:1"))
        if isinstance(colors, dict):
            orphans = [k for k in colors if f"colors.{k}" not in referenced]
            if orphans and isinstance(comps, dict) and comps:
                findings.append(Finding("info", "orphaned-tokens",
                                        f"colour tokens not referenced by any component: {', '.join(orphans)}"))
    sections = body_sections(body, body_start)
    seen = {}
    for canon, title, line in sections:
        if canon in seen:
            findings.append(Finding("error", "duplicate-section", f"section '{title}' appears twice", line))
        seen.setdefault(canon, line)
    known = [(SECTION_ORDER.index(c), t, ln) for c, t, ln in sections if c in SECTION_ORDER]
    for (i1, t1, _), (i2, t2, l2) in zip(known, known[1:]):
        if i2 < i1:
            findings.append(Finding("warning", "section-order", f"'{t2}' should come before '{t1}'", l2))
    if "known gaps" not in seen:
        findings.append(Finding("error", "missing-known-gaps", "no '## Known Gaps' section; it is mandatory (write 'None known (<date>)' if empty)"))
    elif sections and sections[-1][0] != "known gaps":
        findings.append(Finding("warning", "known-gaps-last", "'Known Gaps' should be the last section"))
    return findings


# ---------------------------------------------------------------- diff

def diff(old_path, new_path):
    old, _, _, _, _ = load(old_path)
    new, _, _, _, _ = load(new_path)
    skip = {"version", "name", "description"}
    fo = {k: v for k, v in flatten(old).items() if k.split(".")[0] not in skip}
    fn = {k: v for k, v in flatten(new).items() if k.split(".")[0] not in skip}
    removed = sorted(set(fo) - set(fn))
    added = sorted(set(fn) - set(fo))
    changed = sorted(k for k in set(fo) & set(fn) if fo[k] != fn[k])
    new_fails = {k: v for k, v in contrast_failures(new).items() if k not in contrast_failures(old)}
    return {"removed": removed, "added": added,
            "changed": [{"token": k, "old": fo[k], "new": fn[k]} for k in changed],
            "new_contrast_failures": new_fails,
            "regression": bool(removed or new_fails)}


# ---------------------------------------------------------------- export

GROUP_PREFIX = {"colors": "color", "spacing": "space", "rounded": "radius"}
TYPO_SUFFIX = {"fontFamily": "family", "fontSize": "size", "fontWeight": "weight", "lineHeight": "line-height",
               "letterSpacing": "letter-spacing", "fontFeature": "feature", "fontVariation": "variation"}


def kebab(s):
    return re.sub(r"(?<!^)(?=[A-Z])", "-", s).lower().replace("_", "-").replace(".", "-")


def css_name(path):
    parts = path.split(".")
    if parts[0] in GROUP_PREFIX:
        return "--" + "-".join([GROUP_PREFIX[parts[0]]] + [kebab(p) for p in parts[1:]])
    if parts[0] == "typography" and len(parts) == 3:
        return f"--font-{kebab(parts[1])}-{TYPO_SUFFIX.get(parts[2], kebab(parts[2]))}"
    if parts[0] == "components":
        return "--" + "-".join(kebab(p) for p in parts[1:])
    return "--" + "-".join(kebab(p) for p in parts)


def css_value(tree, value):
    if isinstance(value, list):
        return ", ".join(value)
    if isinstance(value, str):
        m = REF_RE.fullmatch(value.strip())
        if m:
            target = lookup(tree, m.group(1))
            if isinstance(target, dict):
                return None
            return f"var({css_name(m.group(1))})"
    return value


def css_font(value):
    if isinstance(value, str) and " " in value.strip() and not any(c in value for c in ",'\""):
        return f'"{value.strip()}"'
    return value


def export_css(tree):
    out = [":root {"]
    for path, value in flatten(tree).items():
        if path.split(".")[0] in ("version", "name", "description") or value is None:
            continue
        v = css_value(tree, value)
        if path.endswith(".fontFamily"):
            v = css_font(v)
        if v is None:
            out.append(f"  /* {path}: group reference, apply the typography role directly */")
            continue
        out.append(f"  {css_name(path)}: {v};")
    out.append("}")
    return "\n".join(out) + "\n"


def export_css_theme(tree):
    out = ["@theme {"]
    for k, v in (tree.get("colors") or {}).items():
        out.append(f"  --color-{kebab(k)}: {resolve(tree, v)};")
    for k, v in (tree.get("spacing") or {}).items():
        out.append(f"  --spacing-{kebab(k)}: {resolve(tree, v)};")
    for k, v in (tree.get("rounded") or {}).items():
        out.append(f"  --radius-{kebab(k)}: {resolve(tree, v)};")
    for role, props in (tree.get("typography") or {}).items():
        if not isinstance(props, dict):
            continue
        r = kebab(role)
        mapping = [("fontFamily", f"--font-{r}"), ("fontSize", f"--text-{r}"),
                   ("lineHeight", f"--text-{r}--line-height"), ("letterSpacing", f"--text-{r}--letter-spacing"),
                   ("fontWeight", f"--text-{r}--font-weight")]
        for prop, name in mapping:
            if prop in props and props[prop] is not None:
                v = resolve(tree, props[prop])
                out.append(f"  {name}: {css_font(v) if prop == 'fontFamily' else v};")
    out.append("}")
    if tree.get("components"):
        out.append("/* components are not theme variables; use --format css for component tokens */")
    return "\n".join(out) + "\n"


def dtcg_value(value):
    if isinstance(value, str):
        v = value.strip()
        m = HEX_RE.match(v)
        if m:
            h = m.group(1)
            if len(h) in (3, 4):
                h = "".join(c * 2 for c in h)
            obj = {"colorSpace": "srgb",
                   "components": [round(int(h[i:i + 2], 16) / 255, 4) for i in (0, 2, 4)],
                   "hex": "#" + h[:6].lower()}
            if len(h) == 8:
                obj["alpha"] = round(int(h[6:8], 16) / 255, 4)
            return "color", obj
        dm = re.fullmatch(r"(-?\d*\.?\d+)(px|rem)", v)
        if dm:
            n = float(dm.group(1))
            return "dimension", {"value": int(n) if n.is_integer() else n, "unit": dm.group(2)}
        if parse_color(v):
            return "color", v
        if re.fullmatch(r"-?\d*\.?\d+", v):
            n = float(v)
            return "number", int(n) if n.is_integer() else n
    return None, value


def export_dtcg(tree):
    doc = {}

    def put(path, value, type_hint=None):
        node = doc
        parts = path.split(".")
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        if isinstance(value, str) and REF_RE.fullmatch(value.strip()):
            node[parts[-1]] = {"$value": value.strip()}
            return
        t, v = dtcg_value(value)
        entry = {"$value": v}
        if type_hint == "fontFamily":
            entry["$type"] = "fontFamily"
        elif t:
            entry["$type"] = t
        node[parts[-1]] = entry

    for group in ("colors", "spacing", "rounded"):
        for k, v in (tree.get(group) or {}).items():
            put(f"{group}.{k}", v)
    for role, props in (tree.get("typography") or {}).items():
        if isinstance(props, dict):
            comp = {}
            for p, v in props.items():
                if p == "fontFamily":
                    comp[p] = v
                else:
                    t, val = dtcg_value(v)
                    comp[p] = val
            doc.setdefault("typography", {})[role] = {"$type": "typography", "$value": comp}
    for name, props in (tree.get("components") or {}).items():
        if isinstance(props, dict):
            for p, v in props.items():
                put(f"components.{name}.{p}", v)
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


# ---------------------------------------------------------------- cli

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_lint = sub.add_parser("lint", help="check a DESIGN.md")
    p_lint.add_argument("file")
    p_lint.add_argument("--json", action="store_true")
    p_lint.add_argument("--strict", action="store_true", help="also fail on warnings")
    p_diff = sub.add_parser("diff", help="compare two DESIGN.md files")
    p_diff.add_argument("old")
    p_diff.add_argument("new")
    p_diff.add_argument("--json", action="store_true")
    p_exp = sub.add_parser("export", help="export tokens")
    p_exp.add_argument("file")
    p_exp.add_argument("--format", choices=["css", "css-theme", "dtcg"], required=True)
    p_tok = sub.add_parser("tokens", help="list flattened tokens")
    p_tok.add_argument("file")
    args = ap.parse_args(argv)

    try:
        if args.cmd == "lint":
            findings = lint(args.file)
            errors = sum(f.level == "error" for f in findings)
            warnings = sum(f.level == "warning" for f in findings)
            if args.json:
                print(json.dumps({"errors": errors, "warnings": warnings,
                                  "findings": [f.as_dict() for f in findings]}, indent=2, ensure_ascii=False))
            else:
                for f in findings:
                    print(f)
                print(f"design_md lint: {errors} error(s), {warnings} warning(s)")
            return 1 if errors or (args.strict and warnings) else 0
        if args.cmd == "diff":
            result = diff(args.old, args.new)
            if args.json:
                print(json.dumps(result, indent=2, ensure_ascii=False))
            else:
                for t in result["removed"]:
                    print(f"REMOVED  {t}  (breaking: bump major, keep a deprecated alias)")
                for c in result["changed"]:
                    print(f"CHANGED  {c['token']}: {c['old']!r} -> {c['new']!r}")
                for t in result["added"]:
                    print(f"ADDED    {t}")
                for name, ratio in result["new_contrast_failures"].items():
                    print(f"CONTRAST components.{name} now {ratio}:1 (below 4.5:1)")
                print("design_md diff: " + ("REGRESSION" if result["regression"] else "no regression"))
            return 1 if result["regression"] else 0
        if args.cmd == "export":
            tree, findings, _, _, has_fm = load(args.file)
            if not has_fm:
                print("error: no front matter to export", file=sys.stderr)
                return 2
            fn = {"css": export_css, "css-theme": export_css_theme, "dtcg": export_dtcg}[args.format]
            sys.stdout.write(fn(tree))
            if any(f.level == "error" for f in findings):
                print("warning: the file has parse errors; run lint", file=sys.stderr)
            return 0
        if args.cmd == "tokens":
            tree, _, _, _, _ = load(args.file)
            for path, value in flatten(tree).items():
                r = resolve(tree, value)
                print(f"{path} = {value}" + (f"  ->  {r}" if r != value else ""))
            return 0
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
