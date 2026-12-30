#!/usr/bin/env python3
"""jsonld-guard: PostToolUse hook that validates application/ld+json blocks in an edited file.

Runs after Edit, Write and MultiEdit. Reads the hook JSON from stdin, opens the edited file and,
only when it is an HTML-like source containing a JSON-LD script block, checks every block.

Critical (exit 2, message on stderr so the agent fixes it before moving on):
  - the block is not parsable JSON, or its root is not an object or a list of objects
  - @context is missing (a @graph member inherits the container context)
  - @type is missing (a @graph container does not need its own @type, its members do)
  - placeholder text remains in a value: [Business Name], [INSERT ...], REPLACE_ME, YOUR_..., TODO, lorem ipsum
  - the @type is a type whose Search feature and tooling were fully retired
Warnings (exit 0, passed as additionalContext, never blocking):
  - @context is not schema.org, relative url/image/logo/@id values, empty name,
    dateModified earlier than datePublished
Info (same channel): types that lost their Google rich result but remain valid vocabulary.

Blocks rendered at runtime (PHP, EJS, Twig, Liquid, Vue, JSX, Svelte, template literals) are skipped.
Silent (exit 0) on any other file, unreadable input, files over 2 MB, a time budget overrun or any
internal error (fail-open). No network. Stdlib only.

Modes
  (no arguments)        hook mode, stdin JSON
  check FILE [FILE...]  manual or CI check; exit 0 clean or warnings only, 2 critical
  --self-test           runs built-in cases; exit 0 when all pass

Environment
  MASTER_JSONLD_GUARD_OFF=1   disable the hook
"""
import json
import os
import re
import sys
import time

BUDGET_S = 0.4
MAX_FILE_BYTES = 2 * 1024 * 1024
EXTENSIONS = (".html", ".htm", ".xhtml", ".jsx", ".tsx", ".vue", ".svelte", ".astro",
              ".php", ".ejs", ".njk", ".liquid", ".twig", ".hbs", ".erb")
COMPONENT_EXTENSIONS = (".jsx", ".tsx", ".vue", ".svelte", ".astro")

# Types whose Search feature and tooling are gone: markup has no effect, drop it (critical).
RETIRED = {
    "SpecialAnnouncement": "retired July 2025",
    "CourseInfo": "retired June 2025",
    "EstimatedSalary": "retired June 2025",
    "LearningVideo": "retired June 2025",
    "VehicleListing": "retired June 2025",
}
# Valid vocabulary without a Google rich result: information only.
INFO_ONLY = {
    "HowTo": "rich result removed September 2023",
    "FAQPage": "FAQ rich results retired for all sites May 2026; keep only if useful, QAPage fits real user Q&A",
    "ClaimReview": "no Search rich result since June 2025; fact-check publishers may keep it",
}

# A tag's attribute group is a small tokenizer: a quoted span is atomic, so a '>' inside a value
# does not end the tag. The fallback class excludes both quotes to avoid exponential backtracking.
_ATTRS = r'(?:"[^"]*"|\'[^\']*\'|[^"\'>])*'
SCRIPT_RE = re.compile(r"<script\b(" + _ATTRS + r")>(.*?)</script\s*>", re.DOTALL | re.IGNORECASE)
LD_TYPE_RE = re.compile(
    r"""(?:^|\s)type\s*=\s*(?:"application/ld\+json"|'application/ld\+json'|application/ld\+json(?=\s|$))""",
    re.IGNORECASE)
SERVER_TEMPLATE_RE = re.compile(r"^(?:<\?(?:php\b|=)|<%|\{\{|\{%)")
COMPONENT_EXPR_RE = re.compile(r"^(?:\{@html\b|\$\{|\{\s*[A-Za-z_$][\w$.]*)")
SCHEMA_CONTEXTS = {"https://schema.org", "http://schema.org", "https://schema.org/", "http://schema.org/"}

WHOLE_BRACKET_RE = re.compile(r"^\s*\[[A-Za-z][^\[\]]{0,60}\]\s*$")
BRACKET_TOKENS = ("[business name]", "[company name]", "[your", "[insert", "[city]", "[state]", "[phone]",
                  "[address]", "[url]", "[email]", "[author name]", "[title]", "[logo url]", "[image url]")
BARE_RE = re.compile(r"\b(?:REPLACE(?:_[A-Z0-9]+)*|YOUR_[A-Z0-9_]+|PLACEHOLDER)\b")
WORD_RE = re.compile(r"^\s*(?:todo|tbd|lorem ipsum[^\n]*)\s*$", re.IGNORECASE)
URL_KEYS = ("url", "image", "logo", "@id", "sameAs", "contentUrl", "thumbnailUrl")


def extract_blocks(content):
    return [body for attrs, body in SCRIPT_RE.findall(content) if LD_TYPE_RE.search(attrs)]


def is_runtime_template(block, path):
    if SERVER_TEMPLATE_RE.match(block):
        return True
    return path.lower().endswith(COMPONENT_EXTENSIONS) and bool(COMPONENT_EXPR_RE.match(block))


def context_ok(value):
    if isinstance(value, str):
        return value in SCHEMA_CONTEXTS
    if isinstance(value, list):
        return any(context_ok(v) for v in value)
    if isinstance(value, dict):
        return context_ok(value.get("@vocab"))
    return False


def iter_strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, list):
        for v in node:
            yield from iter_strings(v)
    elif isinstance(node, dict):
        for k, v in node.items():
            if k != "@graph":
                yield from iter_strings(v)


def placeholder_of(text):
    low = text.lower()
    if WHOLE_BRACKET_RE.match(text) or WORD_RE.match(text):
        return text.strip()[:40]
    for tok in BRACKET_TOKENS:
        if tok in low:
            return tok
    m = BARE_RE.search(text)
    return m.group(0) if m else None


def types_of(obj):
    t = obj.get("@type")
    if isinstance(t, str):
        return [t]
    if isinstance(t, list):
        return [x for x in t if isinstance(x, str)]
    return []


def check_node(obj, label, inherited, out):
    crit, warn, info = out
    has_graph = isinstance(obj.get("@graph"), list)
    if "@context" in obj:
        if not context_ok(obj["@context"]):
            warn.append(f"{label}: @context is not schema.org")
    elif not inherited:
        crit.append(f"{label}: missing @context")
    if "@type" not in obj and not has_graph:
        crit.append(f"{label}: missing @type")
    elif "@type" in obj and not types_of(obj):
        crit.append(f"{label}: @type must be a string or a list of strings")
    seen = set()
    for s in iter_strings({k: v for k, v in obj.items() if k != "@graph"}):
        p = placeholder_of(s)
        if p and p not in seen:
            seen.add(p)
            crit.append(f"{label}: placeholder text left in a value ({p})")
    for t in types_of(obj):
        if t in RETIRED:
            crit.append(f"{label}: @type {t} is {RETIRED[t]}; remove the markup")
        elif t in INFO_ONLY:
            info.append(f"{label}: @type {t}: {INFO_ONLY[t]}")
    for key in URL_KEYS:
        v = obj.get(key)
        if isinstance(v, str) and v.startswith("/") and not v.startswith("//"):
            warn.append(f"{label}: {key} is a relative path; use an absolute URL")
    if "name" in obj and isinstance(obj["name"], str) and not obj["name"].strip():
        warn.append(f"{label}: empty name")
    dp, dm = obj.get("datePublished"), obj.get("dateModified")
    if isinstance(dp, str) and isinstance(dm, str) and dp[:10] > dm[:10] and re.match(r"\d{4}-\d{2}-\d{2}", dp) \
            and re.match(r"\d{4}-\d{2}-\d{2}", dm):
        warn.append(f"{label}: dateModified is earlier than datePublished")
    if has_graph:
        for i, item in enumerate(obj["@graph"], 1):
            if isinstance(item, dict):
                check_node(item, f"{label} @graph[{i}]", inherited or "@context" in obj, out)
            else:
                crit.append(f"{label}: @graph member {i} must be an object")


def validate(content, path=""):
    """Returns (critical, warnings, info) lists of messages."""
    crit, warn, info = [], [], []
    for i, block in enumerate(extract_blocks(content), 1):
        block = block.strip()
        if not block or is_runtime_template(block, path):
            continue
        try:
            data = json.loads(block)
        except ValueError as e:
            crit.append(f"Block {i}: invalid JSON ({e})")
            continue
        label = f"Block {i}"
        if isinstance(data, dict):
            check_node(data, label, False, (crit, warn, info))
        elif isinstance(data, list):
            for j, item in enumerate(data, 1):
                if isinstance(item, dict):
                    check_node(item, f"{label}[{j}]", False, (crit, warn, info))
                else:
                    crit.append(f"{label}: list members must be objects")
        else:
            crit.append(f"{label}: root must be an object or a list of objects")
    return crit, warn, info


def check_file(path):
    if not path or not path.lower().endswith(EXTENSIONS) or not os.path.isfile(path):
        return None
    if os.path.getsize(path) > MAX_FILE_BYTES:
        return None
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
    if "ld+json" not in content.lower():
        return None
    return validate(content, path)


def render(path, result):
    crit, warn, info = result
    lines = [f"jsonld-guard: {os.path.basename(path)}"]
    if crit:
        lines.append("Critical, fix before continuing:")
        lines += [f"  - {m}" for m in crit]
    if warn:
        lines.append("Warnings:")
        lines += [f"  - {m}" for m in warn]
    if info:
        lines.append("Info:")
        lines += [f"  - {m}" for m in info]
    return "\n".join(lines)


def hook_main():
    if os.environ.get("MASTER_JSONLD_GUARD_OFF", "").lower() in ("1", "true", "yes", "on"):
        return 0
    start = time.monotonic()
    raw = sys.stdin.read()
    if not raw.strip():
        return 0
    event = json.loads(raw)
    path = (event.get("tool_input") or {}).get("file_path")
    if not isinstance(path, str):
        return 0
    result = check_file(path)
    if result is None or time.monotonic() - start > BUDGET_S * 4:
        return 0
    crit, warn, info = result
    if not (crit or warn or info):
        return 0
    text = render(path, result)
    if crit:
        sys.stderr.write(text + "\n")
        return 2
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}},
                     ensure_ascii=False))
    return 0


SELF_TESTS = [
    ("valid", '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"Acme"}</script>', "ok"),
    ("graph members inherit context", '<script type="application/ld+json" nonce="x">{"@context":"https://schema.org","@graph":[{"@type":"WebSite","name":"Acme"},{"@type":"Person","name":"Ada"}]}</script>', "ok"),
    ("bad json", '<script type="application/ld+json">{"@context": "https://schema.org",}</script>', "crit"),
    ("missing context", '<script type="application/ld+json">{"@type":"Organization","name":"Acme"}</script>', "crit"),
    ("missing type", '<script type="application/ld+json">{"@context":"https://schema.org","name":"Acme"}</script>', "crit"),
    ("placeholder", '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"[Business Name]"}</script>', "crit"),
    ("retired type", '<script type="application/ld+json">{"@context":"https://schema.org","@type":"SpecialAnnouncement","name":"x"}</script>', "crit"),
    ("info only", '<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage","name":"x"}</script>', "info"),
    ("relative logo warns", '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"A","logo":"/l.png"}</script>', "warn"),
    ("no ld+json", "<html><body>hi</body></html>", "ok"),
    ("php template skipped", '<script type="application/ld+json"><?php echo json_encode($s); ?></script>', "ok"),
]


def self_test():
    failed = 0
    for name, html, want in SELF_TESTS:
        crit, warn, info = validate(html, "page.html")
        got = "crit" if crit else "warn" if warn else "info" if info else "ok"
        if got != want:
            failed += 1
            print(f"FAIL {name}: want {want}, got {got} {crit or warn or info}")
        else:
            print(f"ok   {name}")
    return 1 if failed else 0


def main():
    args = sys.argv[1:]
    if args and args[0] == "--self-test":
        return self_test()
    if args and args[0] == "check":
        code = 0
        for p in args[1:]:
            res = check_file(p)
            if res and any(res):
                print(render(p, res))
                if res[0]:
                    code = 2
        return code
    return hook_main()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        sys.exit(0)
