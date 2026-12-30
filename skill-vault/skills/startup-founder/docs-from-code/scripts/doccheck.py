#!/usr/bin/env python3
"""doccheck: mechanical checks for Markdown documentation written from code.

Commands
  links   PATH...            relative links and #anchors resolve (code fences ignored)
  mermaid PATH...            accTitle/accDescr present, no %%{init}, no inline style,
                             inline copy identical to its .mmd source when marked with
                             <!-- mermaid-source: diagrams/x.mmd --> on the line above the fence
  secrets PATH... | --staged live-format credentials in docs (staged: added lines only)
  selftest                   run built-in tests

PATH may be a file or a directory (scans *.md and *.mdx). Exit code: 0 clean, 1 findings,
2 usage error. Findings print as path:line: CODE message. Secrets are masked in output.
Python 3.8+ standard library only. No network access.
"""
import os
import re
import subprocess
import sys
import tempfile
import unicodedata

MD_EXT = (".md", ".mdx", ".markdown")
SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "dist", "build", "site", "__pycache__"}
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})\s*([^\s`]*)?.*$")


def md_files(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                out += [os.path.join(root, f) for f in sorted(files) if f.lower().endswith(MD_EXT)]
        elif os.path.isfile(p):
            out.append(p)
        else:
            print(f"{p}: E000 path not found", file=sys.stderr)
    return out


def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def split_fences(text):
    """Yield (lineno, line, in_fence, fence_lang) for every line."""
    fence, lang = None, ""
    for i, line in enumerate(text.splitlines(), 1):
        m = FENCE.match(line)
        if m and fence is None:
            fence, lang = m.group(1), (m.group(2) or "").lower()
            yield i, line, True, lang
            continue
        if fence is not None and line.strip().startswith(fence[0] * len(fence)) and line.strip().strip(fence[0]) == "":
            yield i, line, True, lang
            fence, lang = None, ""
            continue
        yield i, line, fence is not None, lang


# ---------------------------------------------------------------- links

LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
REFDEF = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s+.*)?$")
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
EXPLICIT_ID = re.compile(r"""(?:<[A-Za-z][^>]*?\s(?:id|name)=["']([^"']+)["'])|\{#([A-Za-z0-9_-]+)\}|\[#([A-Za-z0-9_-]+)\]""")
INLINE_CODE = re.compile(r"`+[^`]*`+")


def slugify(title):
    """GitHub-style heading slug."""
    t = re.sub(r"\{#[A-Za-z0-9_-]+\}|\[#[A-Za-z0-9_-]+\]", "", title)
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = t.replace("`", "").strip().lower()
    out = []
    for ch in t:
        cat = unicodedata.category(ch)
        if ch in "-_" or cat[0] in "LN" or cat == "Mn":
            out.append(ch)
        elif ch == " ":
            out.append("-")
    return "".join(out)


def anchors_of(path, cache={}):
    if path in cache:
        return cache[path]
    seen, result = {}, set()
    for _, line, in_fence, _ in split_fences(read(path)):
        if in_fence:
            continue
        for m in EXPLICIT_ID.finditer(line):
            result.add(next(g for g in m.groups() if g))
        h = HEADING.match(line)
        if h:
            base = slugify(h.group(2))
            n = seen.get(base, 0)
            result.add(base if n == 0 else f"{base}-{n}")
            seen[base] = n + 1
    cache[path] = result
    return result


def check_links(paths, root=None):
    findings = 0
    for f in md_files(paths):
        base_dir = os.path.dirname(os.path.abspath(f))
        for no, line, in_fence, _ in split_fences(read(f)):
            if in_fence:
                continue
            clean = INLINE_CODE.sub("", line)
            targets = [m.group(1) for m in LINK.finditer(clean)]
            rd = REFDEF.match(clean)
            if rd:
                targets.append(rd.group(1))
            for t in targets:
                if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", t) or t.startswith("//"):
                    continue  # external, mailto:, tel:, etc.
                path_part, _, anchor = t.partition("#")
                path_part = path_part.split("?")[0]
                if path_part.startswith("/"):
                    if not root:
                        continue  # site-absolute route; needs --root to resolve
                    target = os.path.join(os.path.abspath(root), path_part.lstrip("/"))
                elif path_part == "":
                    target = os.path.abspath(f)
                else:
                    target = os.path.normpath(os.path.join(base_dir, path_part))
                if not os.path.exists(target):
                    alt = [target + e for e in MD_EXT if os.path.exists(target + e)]
                    if not alt:
                        print(f"{f}:{no}: L001 missing link target: {t}")
                        findings += 1
                        continue
                    target = alt[0]
                if anchor and os.path.isfile(target) and target.lower().endswith(MD_EXT):
                    if anchor.lower() not in {a.lower() for a in anchors_of(target)}:
                        print(f"{f}:{no}: L002 anchor not found: {t}")
                        findings += 1
    return findings


# ---------------------------------------------------------------- mermaid

ACC_TYPES = {
    "flowchart", "graph", "sequencediagram", "classdiagram", "statediagram", "statediagram-v2",
    "erdiagram", "gantt", "pie", "journey", "requirementdiagram", "gitgraph",
    "c4context", "c4container", "c4component", "c4dynamic", "c4deployment",
}  # mindmap, timeline, quadrant, sankey, xychart, block, kanban, packet, architecture, radar, treemap: no acc support
SOURCE_MARK = re.compile(r"<!--\s*mermaid-source:\s*(\S+)\s*-->")


def mermaid_blocks(text):
    """Yield (start_line, block_lines, lines_above) for each mermaid fence."""
    lines = text.splitlines()
    block, start, above = None, 0, []
    for no, line, in_fence, lang in split_fences(text):
        if in_fence and lang == "mermaid":
            if block is None:
                block, start = [], no
                above = [x for x in lines[max(0, no - 6):no - 1] if x.strip()][-2:]
                continue
            if FENCE.match(line) and line.strip().strip("`~") == "":
                yield start, block, above
                block = None
                continue
            block.append(line)
    if block is not None:
        yield start, block, above


def check_mermaid(paths):
    findings = 0
    for f in md_files(paths):
        for start, block, above in mermaid_blocks(read(f)):
            body = [b for b in block if b.strip() and not b.strip().startswith("%%")]
            kind = body[0].split()[0].lower() if body else ""
            if kind == "---":  # YAML front matter inside the block
                rest = block[block.index(body[0]) + 1:]
                rest = rest[rest.index("---") + 1:] if "---" in [r.strip() for r in rest] else rest
                body = [b for b in rest if b.strip() and not b.strip().startswith("%%")]
                kind = body[0].split()[0].lower() if body else ""
            if any("%%{init" in b.replace(" ", "") for b in block):
                print(f"{f}:{start}: M001 %%{{init}} directive (breaks theme neutrality; use classDef)")
                findings += 1
            for off, b in enumerate(block, 1):
                if re.match(r"^\s*style\s+\S+\s+\S", b):
                    print(f"{f}:{start + off}: M002 inline style statement (use classDef + class)")
                    findings += 1
            joined = "\n".join(block)
            if kind in ACC_TYPES:
                for key in ("accTitle", "accDescr"):
                    if key not in joined:
                        print(f"{f}:{start}: M003 {kind} diagram without {key}")
                        findings += 1
            elif kind:
                prose = [x.strip() for x in above if not x.strip().startswith("<!--")]
                if not (prose and re.match(r"^([_*]).+\1$", prose[-1])):
                    print(f"{f}:{start}: M006 {kind} diagram (no accTitle support) without an italic description paragraph above it")
                    findings += 1
            m = SOURCE_MARK.search("\n".join(above))
            if m:
                src = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(f)), m.group(1)))
                if not os.path.isfile(src):
                    print(f"{f}:{start}: M004 mermaid-source file missing: {m.group(1)}")
                    findings += 1
                elif read(src).rstrip("\n") != joined.rstrip("\n"):
                    print(f"{f}:{start}: M005 inline diagram differs from {m.group(1)}")
                    findings += 1
    return findings


# ---------------------------------------------------------------- secrets

SECRET_PATTERNS = [
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{20,}")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("llm-api-key", re.compile(r"(?<![A-Za-z0-9_-])sk-(?:ant-|proj-)?[A-Za-z0-9_-]{32,}")),
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("url-credentials", re.compile(r"[a-z][a-z0-9+.-]*://[^/\s:@]+:([^/\s@]{6,})@")),
    ("assigned-secret", re.compile(
        r"(?i)\b[A-Z0-9_]*(?:password|passwd|secret|token|api[_-]?key|access[_-]?key)[A-Z0-9_]*\s*[:=]\s*[\"']?([A-Za-z0-9/+_.\-]{16,})")),
]
PLACEHOLDER = re.compile(
    r"(?i)(example|sample|dummy|placeholder|changeme|change_me|your[_-]|<[^>]*>|\$\{|\{\{|xxxx|\*\*\*\*|\.\.\.|redacted|fake|test[_-]?key|not[_-]?a[_-]?real)")


def is_placeholder(s):
    if PLACEHOLDER.search(s):
        return True
    core = re.sub(r"[^A-Za-z0-9]", "", s)
    return len(set(core)) <= 3  # aaaa..., 0000..., abab...


def mask(s):
    return s[:4] + "…" + s[-2:] if len(s) > 8 else "…"


def scan_text(label, lines):
    findings = 0
    for no, line in lines:
        spans = []  # one finding per value: specific patterns win over the generic ones listed later
        for name, rx in SECRET_PATTERNS:
            for m in rx.finditer(line):
                grp = 1 if m.groups() and m.group(1) else 0
                value, (s, e) = m.group(grp), m.span(grp)
                if is_placeholder(m.group(0)) or is_placeholder(value):
                    continue
                if any(s < pe and ps < e for ps, pe in spans):
                    continue
                spans.append((s, e))
                print(f"{label}:{no}: S001 possible {name}: {mask(value)}")
                findings += 1
    return findings


def check_secrets(paths, staged=False):
    if staged:
        try:
            diff = subprocess.run(["git", "diff", "--cached", "-U0", "--no-color"], capture_output=True,
                                  text=True, check=True).stdout
        except (OSError, subprocess.CalledProcessError) as exc:
            print(f"E002 git diff failed: {exc}", file=sys.stderr)
            return 1
        findings, current, no, added = 0, None, 0, {}
        for line in diff.splitlines():
            if line.startswith("+++ "):
                current = line[6:] if line.startswith("+++ b/") else None
            elif line.startswith("@@"):
                m = re.search(r"\+(\d+)", line)
                no = int(m.group(1)) if m else 0
            elif current and line.startswith("+") and not line.startswith("+++"):
                added.setdefault(current, []).append((no, line[1:]))
                no += 1
        for path, lines in added.items():
            findings += scan_text(path, lines)
        return findings
    findings = 0
    for f in md_files(paths) if paths else []:
        findings += scan_text(f, list(enumerate(read(f).splitlines(), 1)))
    return findings


# ---------------------------------------------------------------- selftest

def selftest():
    import contextlib
    import io

    ok = True

    def expect(name, cond):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name)
        ok = ok and cond

    def run(fn, *a, **k):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            n = fn(*a, **k)
        return n, buf.getvalue()

    expect("slug basic", slugify("Install & Run `cli`!") == "install--run-cli")
    expect("slug unicode", slugify("Kurulum Adımları") == "kurulum-adımları")
    with tempfile.TemporaryDirectory() as d:
        a = os.path.join(d, "a.md")
        b = os.path.join(d, "b.md")
        with open(b, "w", encoding="utf-8") as fh:
            fh.write("# Guide\n\n## Set up\n\n## Set up\n\n<a id=\"pinned\"></a>\n")
        with open(a, "w", encoding="utf-8") as fh:
            fh.write("# A\n\nSee [ok](b.md#set-up-1), [pin](b.md#pinned), [self](#a), [web](https://x.test).\n"
                     "[bad](missing.md) and [badanchor](b.md#nope)\n\n```md\n[ignored](nowhere.md)\n```\n"
                     "[ref]: b.md#guide\n")
        n, out = run(check_links, [d])
        expect("links finds 2 problems", n == 2 and "missing.md" in out and "#nope" in out)

        m = os.path.join(d, "m.md")
        os.makedirs(os.path.join(d, "diagrams"))
        src = "flowchart LR\n    accTitle: Flow\n    accDescr: A to B.\n    a --> b"
        with open(os.path.join(d, "diagrams", "f.mmd"), "w", encoding="utf-8") as fh:
            fh.write(src + "\n")
        with open(m, "w", encoding="utf-8") as fh:
            fh.write("<!-- mermaid-source: diagrams/f.mmd -->\n```mermaid\n" + src + "\n```\n\n"
                     "```mermaid\n%%{init: {'theme':'base'}}%%\nsequenceDiagram\n    style a fill:#f00\n    a->>b: hi\n```\n\n"
                     "_Mind map of the three onboarding topics._\n\n```mermaid\nmindmap\n  root((Onboarding))\n```\n\n"
                     "```mermaid\ntimeline\n  2024 : v1\n```\n")
        n, out = run(check_mermaid, [m])
        expect("mermaid clean pair passes, bad blocks flagged",
               "M005" not in out and "M001" in out and "M002" in out and out.count("M003") == 2
               and out.count("M006") == 1 and "timeline" in out)

        s = os.path.join(d, "s.md")
        fake_key = "".join(("AKIA", "Q7W3E9R2T5Y8U1I4"))  # built at runtime, never a literal
        fake_tok = "".join(("gh", "p_", "aB3dE5gH7jK9mN1pQ3sT5vX7zA9cE1gH3jK5"))
        with open(s, "w", encoding="utf-8") as fh:
            fh.write(f"key = {fake_key}\ntoken: {fake_tok}\nAPI_KEY=your_api_key_here_0123456789\n"
                     "password: <your-password-here-please>\n")
        n, out = run(check_secrets, [s])
        expect("secrets finds 2 live-format values, skips placeholders", n == 2 and fake_key not in out)
    print("selftest:", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) >= 2 else 2
    cmd, rest = argv[1], argv[2:]
    if cmd == "selftest":
        return selftest()
    if cmd == "links":
        root = None
        if "--root" in rest:
            i = rest.index("--root")
            root = rest[i + 1] if i + 1 < len(rest) else None
            rest = rest[:i] + rest[i + 2:]
        n = check_links(rest or ["."], root)
    elif cmd == "mermaid":
        n = check_mermaid(rest or ["."])
    elif cmd == "secrets":
        n = check_secrets([r for r in rest if r != "--staged"], staged="--staged" in rest)
    else:
        print(f"unknown command: {cmd}", file=sys.stderr)
        return 2
    print(f"doccheck {cmd}: {n} finding(s)", file=sys.stderr)
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
