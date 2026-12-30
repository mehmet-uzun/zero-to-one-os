#!/usr/bin/env python3
"""Static pre-check for Mermaid diagrams in Markdown and .mmd files (stdlib only).

Catches the breakages that most often stop a Mermaid fence from rendering:
reserved words used as ids, unquoted punctuation in labels, unbalanced blocks,
invalid ER cardinality and keys, angle-bracket generics, undeclared C4 aliases,
git-graph branches used before they exist. It is a linter, not a parser: a clean
result means none of these known traps are present, not that the diagram
renders. Run the real parser afterwards when it is available.

Usage:
    python3 mermaid_lint.py README.md docs/          # Markdown fences and .mmd files
    python3 mermaid_lint.py --strict diagram.mmd     # warnings also fail
    python3 mermaid_lint.py --json docs/             # machine-readable findings

Exit code: 1 when an error is found (or a warning with --strict), 2 on usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

MD_SUFFIXES = {".md", ".markdown", ".mdx"}
MMD_SUFFIXES = {".mmd", ".mermaid"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}

TYPES = {
    "flowchart": "flowchart", "graph": "flowchart",
    "sequencediagram": "sequence", "classdiagram": "class", "classdiagram-v2": "class",
    "statediagram": "state", "statediagram-v2": "state", "erdiagram": "er",
    "gantt": "gantt", "gitgraph": "gitgraph", "journey": "other", "pie": "other",
    "mindmap": "other", "timeline": "other", "quadrantchart": "other",
    "requirementdiagram": "other", "sankey-beta": "other", "sankey": "other",
    "xychart-beta": "other", "xychart": "other", "block-beta": "other", "block": "other",
    "packet-beta": "other", "packet": "other", "kanban": "other", "architecture-beta": "other",
    "radar-beta": "other", "treemap-beta": "other", "zenuml": "other",
    "c4context": "c4", "c4container": "c4", "c4component": "c4", "c4dynamic": "c4",
    "c4deployment": "c4",
}

SEQ_RESERVED = {
    "note", "end", "loop", "alt", "opt", "par", "and", "else", "rect", "critical", "break",
    "option", "activate", "deactivate", "box", "autonumber", "class", "state", "click",
    "link", "links", "participant", "actor", "over", "title",
}
SEQ_BLOCKS = {"alt", "opt", "loop", "par", "critical", "break", "rect", "box"}
STATE_RESERVED = {"end", "state", "note", "direction", "class", "classdef"}
ER_KEYS = {"PK", "FK", "UK"}
ARROW_RX = re.compile(r"(-->>|->>|-->|->|--x|-x|--\)|-\))")
BR_RX = re.compile(r"<br\s*/?>", re.I)

SHAPES = [  # (opener, closer) longest first
    ("(((", ")))"), ("[[", "]]"), ("[(", ")]"), ("([", "])"), ("((", "))"), ("{{", "}}"),
    ("[/", "/]"), ("[\\", "\\]"), ("[", "]"), ("(", ")"), ("{", "}"), (">", "]"),
]


@dataclass
class Finding:
    path: str
    line: int
    severity: str
    code: str
    message: str


@dataclass
class Block:
    path: str
    lines: list[tuple[int, str]]  # (1-based line number in file, text)


# ------------------------------------------------------------------ extraction
FENCE_RX = re.compile(r"^(\s*)(`{3,}|~{3,})\s*mermaid\b.*$")


def blocks_from_markdown(path: Path, text: str) -> list[Block]:
    out: list[Block] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = FENCE_RX.match(lines[i])
        if not m:
            i += 1
            continue
        fence = m.group(2)
        body: list[tuple[int, str]] = []
        i += 1
        while i < len(lines) and not lines[i].strip().startswith(fence):
            body.append((i + 1, lines[i]))
            i += 1
        out.append(Block(str(path), body))
        i += 1
    return out


def collect(paths: list[str]) -> list[Block]:
    blocks: list[Block] = []
    for raw in paths:
        p = Path(raw)
        files = []
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and not (set(f.parts) & SKIP_DIRS) and f.suffix.lower() in MD_SUFFIXES | MMD_SUFFIXES:
                    files.append(f)
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(raw)
        for f in files:
            text = f.read_text(encoding="utf-8", errors="replace")
            if f.suffix.lower() in MMD_SUFFIXES:
                blocks.append(Block(str(f), [(n + 1, line) for n, line in enumerate(text.splitlines())]))
            else:
                blocks.extend(blocks_from_markdown(f, text))
    return blocks


# ------------------------------------------------------------------ helpers
def strip_comment(line: str) -> str:
    return "" if line.lstrip().startswith("%%") else line


def strip_quotes(text: str) -> str:
    return re.sub(r'"[^"]*"', '""', text)


def header(block: Block, add) -> tuple[str | None, int]:
    """Return (diagram kind, index of the type line) and report header problems."""
    lines = block.lines
    idx = 0
    if idx < len(lines) and lines[idx][1].strip() == "---":
        idx += 1
        while idx < len(lines) and lines[idx][1].strip() != "---":
            idx += 1
        idx += 1
    type_idx = None
    in_directive = False
    for j in range(idx, len(lines)):
        s = lines[j][1].strip()
        if in_directive:
            in_directive = "}%%" not in s
            continue
        if not s:
            continue
        if s.startswith("%%{"):
            in_directive = "}%%" not in s
            if type_idx is not None:
                add(lines[j][0], "warn", "G2", "init directive after the diagram type; move it to the first line")
            continue
        if s.startswith("%%"):
            continue
        if type_idx is None:
            type_idx = j
    if type_idx is None:
        add(lines[0][0] if lines else 0, "error", "G1", "empty diagram: no diagram type line")
        return None, -1
    first = lines[type_idx][1].strip()
    word = first.split()[0].rstrip(":").lower()
    if word.startswith("---"):
        add(lines[type_idx][0], "error", "G3", "frontmatter must be the first thing in the fence")
        return None, -1
    kind = TYPES.get(word)
    if kind is None:
        add(lines[type_idx][0], "error", "G1", f"unknown diagram type '{first.split()[0]}'")
        return None, -1
    return kind, type_idx


# ------------------------------------------------------------------ flowchart
NODE_START_RX = re.compile(r"([A-Za-z0-9_]+(?:[.\-][A-Za-z0-9_]+)*)\s*(?=[\[\(\{>])")


def check_label(content: str, opener: str, closer: str) -> str | None:
    if content.startswith('"'):
        return None
    body = BR_RX.sub("", content)
    bad = sorted({c for c in body if c in "[](){};|<>"})
    if bad:
        return "".join(bad)
    return None


def scan_flowchart_line(text: str) -> tuple[list[str], str]:
    """Check node and edge labels on one line; return (problems, line with labels removed)."""
    problems: list[str] = []
    for m in re.finditer(r"\|([^|]*)\|", text):
        lab = m.group(1)
        if lab.startswith('"'):
            continue
        bad = sorted({c for c in BR_RX.sub("", lab) if c in "[](){};<>"})
        if bad:
            problems.append(f"warn:edge label '{lab}' contains {''.join(bad)}; wrap it in double quotes")
    work = re.sub(r"\|[^|]*\|", "||", text)
    stripped: list[str] = []
    pos = 0
    keep_from = 0
    while True:
        m = NODE_START_RX.search(work, pos)
        if not m:
            break
        start = m.end()
        opener = closer = None
        for o, c in SHAPES:
            if work.startswith(o, start):
                opener, closer = o, c
                break
        if opener is None:
            pos = m.end()
            continue
        inner_start = start + len(opener)
        closers = ["/]", "\\]"] if opener in ("[/", "[\\") else [closer]
        search_from = inner_start
        if work.startswith('"', inner_start):
            q = work.find('"', inner_start + 1)
            search_from = q + 1 if q != -1 else inner_start
        hits = [(work.find(c, search_from), c) for c in closers]
        hits = [h for h in hits if h[0] != -1]
        end, closer = min(hits) if hits else (-1, closer)
        if end == -1:
            problems.append(f"error:node '{m.group(1)}' opens '{opener}' without a matching '{closer}'")
            break
        content = work[inner_start:end]
        bad = check_label(content, opener, closer)
        if bad:
            problems.append(f"error:label of node '{m.group(1)}' contains {bad}; wrap the label in double quotes or rephrase")
        stripped.append(work[keep_from:start])
        keep_from = end + len(closer)
        pos = keep_from
    stripped.append(work[keep_from:])
    return problems, "".join(stripped)


def check_flowchart(block: Block, start: int, add) -> None:
    depth = 0
    for lineno, raw in block.lines[start + 1:]:
        line = strip_comment(raw)
        s = line.strip()
        if not s:
            continue
        if re.match(r"^subgraph\b", s):
            depth += 1
            continue
        if s == "end":
            depth -= 1
            if depth < 0:
                add(lineno, "error", "F4", "'end' without an open subgraph")
                depth = 0
            continue
        if re.match(r"^(classDef|class|style|linkStyle|click|direction)\b", s):
            continue
        problems, bare = scan_flowchart_line(line)
        for p in problems:
            sev, msg = p.split(":", 1)
            add(lineno, sev, "F3", msg)
        bare = re.sub(r'"[^"]*"', "", bare)
        if re.search(r"(?<![A-Za-z0-9_])end(?![A-Za-z0-9_])", bare):
            add(lineno, "error", "F1", "lowercase 'end' used as a node id breaks the parser; use End, END or another id")
        for m in re.finditer(r"(?<![-=.<o])(-{2,}|={2,}|-\.-?)([ox])([a-z][A-Za-z0-9_]*)", bare):
            add(lineno, "warn", "F2",
                f"'{m.group(0)}' reads as a {('circle' if m.group(2) == 'o' else 'cross')} edge into '{m.group(3)}'; "
                "if the id starts with o/x, add a space before it or capitalize it")
    if depth > 0:
        add(block.lines[-1][0], "error", "F4", f"{depth} subgraph(s) not closed with 'end'")


# ------------------------------------------------------------------ sequence
def seq_name(token: str) -> str:
    return token.strip().lstrip("+-").strip()


def check_sequence(block: Block, start: int, add) -> None:
    stack: list[tuple[str, int]] = []
    active: dict[str, int] = {}
    for lineno, raw in block.lines[start + 1:]:
        line = strip_comment(raw)
        s = line.strip()
        if not s:
            continue
        low = s.lower()
        first = low.split()[0]
        m = re.match(r"^(participant|actor)\s+(.+?)\s*$", s, re.I)
        if m:
            decl = m.group(2)
            decl = re.sub(r"@\{.*\}$", "", decl).strip()
            if re.search(r"\s+as\s+", decl):
                ident, alias = re.split(r"\s+as\s+", decl, maxsplit=1)
                if ident.strip().lower() in SEQ_RESERVED:
                    add(lineno, "error", "S2", f"participant id '{ident.strip()}' is a Mermaid keyword; rename it")
                if alias.strip().lower() in SEQ_RESERVED:
                    add(lineno, "warn", "S2", f"alias '{alias.strip()}' is a Mermaid keyword; pick another display name")
            else:
                if re.search(r"\s", decl):
                    add(lineno, "error", "S1", f"participant '{decl}' has spaces; declare an alias: participant X as {decl}")
                if decl.lower() in SEQ_RESERVED:
                    add(lineno, "error", "S2", f"participant '{decl}' is a Mermaid keyword; rename it (e.g. Notifier instead of Note)")
            continue
        if first in SEQ_BLOCKS:
            stack.append((first, lineno))
            continue
        if s == "end":
            if not stack:
                add(lineno, "error", "S3", "'end' without an open block")
            else:
                stack.pop()
            continue
        if first in {"else", "and", "option", "autonumber", "title"} or low.startswith("note ") or low.startswith("links ") or low.startswith("link "):
            if low.startswith("note "):
                note_text = s.split(":", 1)[1] if ":" in s else ""
                if ";" in note_text:
                    add(lineno, "error", "S5", "';' in note text ends the statement; rephrase or write #59;")
            continue
        m = re.match(r"^(activate|deactivate)\s+(\S+)", s, re.I)
        if m:
            who = m.group(2)
            active[who] = active.get(who, 0) + (1 if m.group(1).lower() == "activate" else -1)
            if active[who] < 0:
                add(lineno, "error", "S4", f"'{who}' deactivated while inactive")
                active[who] = 0
            continue
        am = ARROW_RX.search(s)
        if am and ":" in s[am.end():]:
            sender = seq_name(s[:am.start()])
            rest = s[am.end():]
            target_raw, text = rest.split(":", 1)
            receiver = seq_name(target_raw)
            for who in (sender, receiver):
                if who.lower() in SEQ_RESERVED:
                    add(lineno, "error", "S2", f"'{who}' is a Mermaid keyword and cannot be a participant; rename it")
            if ";" in text:
                add(lineno, "error", "S5", "';' inside message text ends the statement; rephrase or write #59;")
            if re.search(r"[<>]", BR_RX.sub("", text)):
                add(lineno, "warn", "S5", "'<' or '>' in message text may be read as HTML; write it out (e.g. 'Promise of User')")
            mark = target_raw.strip()[:1]
            if mark == "+":
                active[receiver] = active.get(receiver, 0) + 1
            elif mark == "-":
                active[sender] = active.get(sender, 0) - 1
                if active[sender] < 0:
                    add(lineno, "error", "S4", f"'{sender}' deactivated while inactive")
                    active[sender] = 0
    for name, ln in stack:
        add(ln, "error", "S3", f"'{name}' block not closed with 'end'")
    for who, n in active.items():
        if n > 0:
            add(block.lines[-1][0], "warn", "S4", f"'{who}' left active at the end ({n} open activation(s))")


# ------------------------------------------------------------------ class
def check_class(block: Block, start: int, add) -> None:
    for lineno, raw in block.lines[start + 1:]:
        line = strip_comment(raw)
        work = re.sub(r"<<[^>]*>>", "", line)
        work = re.sub(r"<\|--|<\|\.\.|<--|<\.\.|--\|>|\.\.\|>|-->|\.\.>|\*--|--\*|o--|--o", " ", work)
        work = strip_quotes(work)
        if re.search(r"[A-Za-z0-9_]<[A-Za-z0-9_, ]+>", work):
            add(lineno, "error", "C1", "generic written with angle brackets; use tildes, e.g. List~Order~")


# ------------------------------------------------------------------ state
def check_state(block: Block, start: int, add) -> None:
    braces = 0
    notes = 0
    for lineno, raw in block.lines[start + 1:]:
        line = strip_comment(raw)
        s = line.strip()
        if not s:
            continue
        if re.match(r"^note\b", s, re.I) and ":" not in s:
            notes += 1
            continue
        if s.lower() == "end note":
            notes -= 1
            continue
        braces += s.count("{") - s.count("}")
        m = re.match(r"^(\[\*\]|[A-Za-z0-9_]+)\s*-->\s*(\[\*\]|[A-Za-z0-9_]+)", s)
        if m:
            for tok in (m.group(1), m.group(2)):
                if tok.lower() in STATE_RESERVED:
                    add(lineno, "error", "T1", f"state id '{tok}' is a keyword; rename it")
            label = s.split(":", 1)[1] if ":" in s else ""
            if ";" in label:
                add(lineno, "warn", "T3", "';' in a transition label may end the statement; rephrase")
    if braces != 0:
        add(block.lines[-1][0], "error", "T2", "unbalanced '{' / '}' in composite states")
    if notes != 0:
        add(block.lines[-1][0], "error", "T2", "multi-line note not closed with 'end note'")


# ------------------------------------------------------------------ er
REL_RX = re.compile(
    r"^\s*(?P<a>[A-Za-z0-9_\-]+|\"[^\"]+\")\s+(?P<l>\|o|\|\||\}o|\}\|)(?P<line>--|\.\.)(?P<r>o\||\|\||o\{|\|\{)\s+"
    r"(?P<b>[A-Za-z0-9_\-]+|\"[^\"]+\")\s*:\s*(?P<label>.+?)\s*$"
)


def check_er(block: Block, start: int, add) -> None:
    in_entity = False
    for lineno, raw in block.lines[start + 1:]:
        line = strip_comment(raw)
        s = line.strip()
        if not s:
            continue
        if in_entity:
            if s.startswith("}"):
                in_entity = False
                continue
            attr = re.sub(r'"[^"]*"\s*$', "", s).strip()
            toks = attr.split(None, 2)
            if len(toks) < 2:
                add(lineno, "error", "E1", f"attribute '{s}' needs 'type name'")
                continue
            if len(toks) == 3:
                keys = [k.strip() for k in toks[2].split(",") if k.strip()]
                bad = [k for k in keys if k not in ER_KEYS]
                if bad:
                    add(lineno, "error", "E1", f"key(s) {', '.join(bad)} not allowed; use PK, FK, UK and put other constraints in a quoted comment")
            continue
        m = re.match(r"^([A-Za-z0-9_\-]+)\s*(\[[^\]]*\])?\s*\{\s*$", s)
        if m:
            in_entity = True
            continue
        if re.match(r"^(title|direction|style|classDef|class)\b", s):
            continue
        rm = REL_RX.match(s)
        if rm:
            label = rm.group("label")
            if not label.startswith('"') and re.search(r"\s", label):
                add(lineno, "error", "E3", f"relationship label '{label}' has spaces; wrap it in double quotes")
            continue
        if re.search(r"(--|\.\.)", s):
            add(lineno, "error", "E2", "relationship not recognised: cardinality markers are |o ||, }o }| on the left and o| || o{ |{ on the right, joined by -- or ..; a ': label' is required")
            continue
        if not re.match(r"^[A-Za-z0-9_\-]+$", s):
            add(lineno, "error", "E2", f"entity name '{s}' must be a single identifier-like token")


# ------------------------------------------------------------------ c4
C4_ELEM_RX = re.compile(
    r"^\s*(Person|Person_Ext|System|System_Ext|SystemDb|SystemDb_Ext|SystemQueue|SystemQueue_Ext|"
    r"Container|Container_Ext|ContainerDb|ContainerDb_Ext|ContainerQueue|ContainerQueue_Ext|"
    r"Component|Component_Ext|ComponentDb|ComponentDb_Ext|ComponentQueue|ComponentQueue_Ext|"
    r"Boundary|System_Boundary|Container_Boundary|Enterprise_Boundary|Node|Node_L|Node_R|Deployment_Node)\s*\(\s*([A-Za-z0-9_]+)"
)
C4_REL_RX = re.compile(
    r"^\s*(Rel|BiRel|Rel_U|Rel_D|Rel_L|Rel_R|Rel_Up|Rel_Down|Rel_Left|Rel_Right|Rel_Back)\s*\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)"
)


def check_c4(block: Block, start: int, add) -> None:
    declared: set[str] = set()
    rels: list[tuple[int, str, str]] = []
    braces = 0
    for lineno, raw in block.lines[start + 1:]:
        line = strip_comment(raw)
        m = C4_ELEM_RX.match(line)
        if m:
            declared.add(m.group(2))
        r = C4_REL_RX.match(line)
        if r:
            rels.append((lineno, r.group(2), r.group(3)))
        braces += strip_quotes(line).count("{") - strip_quotes(line).count("}")
    for lineno, a, b in rels:
        for who in (a, b):
            if who not in declared:
                add(lineno, "error", "K1", f"relationship uses '{who}', which is not declared in this diagram")
    if braces != 0:
        add(block.lines[-1][0], "error", "K2", "unbalanced '{' / '}' in boundaries")


# ------------------------------------------------------------------ git graph
def check_gitgraph(block: Block, start: int, add) -> None:
    branches = {"main"}
    commits_on: dict[str, int] = {"main": 0}
    ids: set[str] = set()
    current = "main"
    for lineno, raw in block.lines[start + 1:]:
        s = strip_comment(raw).strip()
        if not s:
            continue
        word = s.split()[0]
        if word == "commit":
            commits_on[current] = commits_on.get(current, 0) + 1
            m = re.search(r'id:\s*"([^"]+)"', s)
            if m:
                ids.add(m.group(1))
        elif word == "branch":
            name = s.split()[1].strip('"')
            if name in branches:
                add(lineno, "error", "R1", f"branch '{name}' already exists")
            branches.add(name)
            commits_on.setdefault(name, 0)
            current = name
        elif word in ("checkout", "switch"):
            name = s.split()[1].strip('"')
            if name not in branches:
                add(lineno, "error", "R1", f"checkout of unknown branch '{name}'")
            current = name
        elif word == "merge":
            name = s.split()[1].strip('"')
            if name not in branches:
                add(lineno, "error", "R1", f"merge of unknown branch '{name}'")
            elif name == current:
                add(lineno, "error", "R1", f"cannot merge '{name}' into itself")
            m = re.search(r'id:\s*"([^"]+)"', s)
            if m:
                ids.add(m.group(1))
        elif word == "cherry-pick":
            m = re.search(r'id:\s*"([^"]+)"', s)
            if not m or m.group(1) not in ids:
                add(lineno, "error", "R2", "cherry-pick needs the id of an existing commit")


CHECKERS = {
    "flowchart": check_flowchart, "sequence": check_sequence, "class": check_class,
    "state": check_state, "er": check_er, "c4": check_c4, "gitgraph": check_gitgraph,
}


def lint_block(block: Block) -> list[Finding]:
    findings: list[Finding] = []

    def add(line: int, severity: str, code: str, message: str) -> None:
        findings.append(Finding(block.path, line, severity, code, message))

    if not block.lines:
        add(0, "error", "G1", "empty mermaid block")
        return findings
    kind, idx = header(block, add)
    if kind in CHECKERS:
        CHECKERS[kind](block, idx, add)
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", help="Markdown files, .mmd/.mermaid files or directories")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    parser.add_argument("--json", action="store_true", help="print findings as JSON")
    args = parser.parse_args(argv)
    try:
        blocks = collect(args.paths)
    except FileNotFoundError as exc:
        print(f"mermaid-lint: no such file or directory: {exc}", file=sys.stderr)
        return 2
    findings: list[Finding] = []
    for block in blocks:
        findings.extend(lint_block(block))
    errors = sum(f.severity == "error" for f in findings)
    warnings = sum(f.severity == "warn" for f in findings)
    if args.json:
        print(json.dumps({"blocks": len(blocks), "errors": errors, "warnings": warnings,
                          "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        for f in findings:
            print(f"{f.path}:{f.line}: [{f.severity}] {f.code} {f.message}")
        print(f"mermaid-lint: {len(blocks)} block(s), {errors} error(s), {warnings} warning(s)")
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
