#!/usr/bin/env python3
"""Stdlib-only helper for .ipynb files: new, summary, check, clean, to-script.

Usage:
  python3 nb_tool.py new OUT.ipynb --title "Title" [--kind experiment|tutorial] [--force]
  python3 nb_tool.py summary NB.ipynb
  python3 nb_tool.py check NB.ipynb            # exit 1 on problems
  python3 nb_tool.py clean NB.ipynb [--out OUT.ipynb] [--keep-metadata]
  python3 nb_tool.py to-script NB.ipynb [--out OUT.py]   # percent format
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SECRET_RE = re.compile(
    r"(api[_-]?key|secret|passwd|password|token)\s*[=:]\s*['\"][^'\"]{8,}['\"]"
    r"|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----",
    re.I,
)


def src(cell: dict) -> str:
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else str(s)


def load(path: Path) -> dict:
    try:
        nb = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise SystemExit(f"cannot read notebook {path}: {e}")
    if not isinstance(nb, dict) or not isinstance(nb.get("cells"), list):
        raise SystemExit(f"{path}: not a notebook (no cells list)")
    return nb


def save(nb: dict, path: Path) -> None:
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def cmd_summary(a) -> int:
    nb = load(a.nb)
    print(f"nbformat {nb.get('nbformat')}.{nb.get('nbformat_minor')}, {len(nb['cells'])} cells")
    for i, c in enumerate(nb["cells"]):
        first = (src(c).strip().splitlines() or [""])[0][:70]
        extra = ""
        if c.get("cell_type") == "code":
            extra = f" exec={c.get('execution_count')} outputs={len(c.get('outputs', []))}"
        print(f"[{i:02d}] {c.get('cell_type'):8s} id={c.get('id', '-')}{extra} | {first}")
    return 0


def cmd_check(a) -> int:
    nb = load(a.nb)
    problems: list[str] = []
    fmt = nb.get("nbformat")
    if fmt != 4:
        problems.append(f"nbformat is {fmt}, expected 4")
    ids: set[str] = set()
    counts: list[tuple[int, int]] = []
    for i, c in enumerate(nb["cells"]):
        t = c.get("cell_type")
        if t not in ("code", "markdown", "raw"):
            problems.append(f"cell {i}: unknown cell_type {t!r}")
        if "metadata" not in c:
            problems.append(f"cell {i}: missing metadata")
        cid = c.get("id")
        if fmt == 4 and nb.get("nbformat_minor", 0) >= 5:
            if not cid:
                problems.append(f"cell {i}: missing id (required for nbformat 4.5+)")
            elif cid in ids:
                problems.append(f"cell {i}: duplicate id {cid}")
            ids.add(cid or "")
        if t == "code":
            if "outputs" not in c or "execution_count" not in c:
                problems.append(f"cell {i}: code cell needs outputs and execution_count")
            ec = c.get("execution_count")
            if ec is not None:
                counts.append((i, ec))
            elif src(c).strip():
                counts.append((i, -1))
            if SECRET_RE.search(src(c)):
                problems.append(f"cell {i}: possible secret in source")
            for o in c.get("outputs", []):
                text = "".join(o.get("text", [])) if isinstance(o.get("text"), list) else str(o.get("text", ""))
                if SECRET_RE.search(text):
                    problems.append(f"cell {i}: possible secret in output")
            try:
                compile(_strip_magics(src(c)), f"cell{i}", "exec")
            except SyntaxError as e:
                if nb.get("metadata", {}).get("language_info", {}).get("name", "python") == "python":
                    problems.append(f"cell {i}: syntax error: {e.msg} (line {e.lineno})")
    run = [(i, e) for i, e in counts if e != -1]
    last = 0
    for i, e in run:
        if e < last:
            problems.append(f"cell {i}: execution_count {e} runs out of order (previous {last}); rerun top to bottom")
        last = max(last, e)
    if run and any(e == -1 for _, e in counts):
        skipped = [i for i, e in counts if e == -1]
        problems.append(f"cells never executed but non-empty: {skipped}")
    for p in problems:
        print("PROBLEM:", p)
    print(f"{len(problems)} problem(s)")
    return 1 if problems else 0


def _strip_magics(code: str) -> str:
    out = []
    for line in code.splitlines():
        out.append("pass" if line.lstrip().startswith(("%", "!", "?")) else line)
    return "\n".join(out)


def cmd_clean(a) -> int:
    nb = load(a.nb)
    for c in nb["cells"]:
        if c.get("cell_type") == "code":
            c["outputs"] = []
            c["execution_count"] = None
        if not a.keep_metadata:
            keep = {k: v for k, v in c.get("metadata", {}).items() if k in ("tags", "slideshow", "jupyter")}
            if "jupyter" in keep:
                keep["jupyter"] = {k: v for k, v in keep["jupyter"].items() if k not in ("outputs_hidden",)}
                if not keep["jupyter"]:
                    del keep["jupyter"]
            c["metadata"] = keep
    if not a.keep_metadata:
        md = nb.get("metadata", {})
        nb["metadata"] = {k: md[k] for k in ("kernelspec", "language_info") if k in md}
        li = nb["metadata"].get("language_info")
        if li:
            nb["metadata"]["language_info"] = {k: li[k] for k in ("name", "version") if k in li}
    out = a.out or a.nb
    save(nb, out)
    print(f"cleaned -> {out}")
    return 0


def cmd_to_script(a) -> int:
    nb = load(a.nb)
    parts = []
    for c in nb["cells"]:
        s = src(c).rstrip("\n")
        if c.get("cell_type") == "markdown":
            parts.append("# %% [markdown]\n" + "\n".join("# " + l if l else "#" for l in s.splitlines()))
        elif c.get("cell_type") == "code":
            parts.append("# %%\n" + "\n".join(("# " + l) if l.lstrip().startswith(("%", "!")) else l for l in s.splitlines()))
    out = a.out or a.nb.with_suffix(".py")
    Path(out).write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    print(f"script -> {out} ({len(parts)} cells; magics commented out)")
    return 0


TEMPLATES = {
    "experiment": [
        ("markdown", "# Experiment: {title}\n\nObjective:\n- State the question.\n- Define the success criteria."),
        ("code", "# Setup: imports and reproducibility\nimport random\n\nSEED = 7\nrandom.seed(SEED)\nSEED"),
        ("markdown", "## Plan\n\n- Hypothesis:\n- Variables to sweep:\n- Metrics to record:"),
        ("code", "# Minimal baseline: smallest runnable example\nresults = {}\nresults"),
        ("markdown", "## Results and notes\n\n- Findings:\n\n## Next steps\n\n- Continue, pivot or stop:"),
    ],
    "tutorial": [
        ("markdown", "# Tutorial: {title}\n\nAudience and prerequisites:\n\nBy the end you will be able to:\n\n## Outline\n1. Step one"),
        ("code", "# Setup\nimport math\nmath.pi"),
        ("markdown", "## Step 1\n\nShort explanation, then one small runnable cell."),
        ("code", "# Exercise: replace the placeholder\nanswer = None\nanswer"),
        ("markdown", "## Pitfalls and extensions\n\n- Common mistake and its fix:\n- Optional extension:"),
    ],
}


def cmd_new(a) -> int:
    if a.out.exists() and not a.force:
        raise SystemExit(f"refusing to overwrite {a.out} (use --force)")
    cells = []
    for n, (t, text) in enumerate(TEMPLATES[a.kind]):
        cell = {"cell_type": t, "id": f"c{n:03d}", "metadata": {}, "source": text.replace("{title}", a.title).splitlines(keepends=True)}
        if t == "code":
            cell.update({"execution_count": None, "outputs": []})
        cells.append(cell)
    nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                      "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    save(nb, a.out)
    print(f"wrote {a.out} ({a.kind})")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("new"); s.add_argument("out", type=Path); s.add_argument("--title", required=True)
    s.add_argument("--kind", choices=list(TEMPLATES), default="experiment"); s.add_argument("--force", action="store_true"); s.set_defaults(f=cmd_new)
    for name, f in (("summary", cmd_summary), ("check", cmd_check)):
        s = sp.add_parser(name); s.add_argument("nb", type=Path); s.set_defaults(f=f)
    s = sp.add_parser("clean"); s.add_argument("nb", type=Path); s.add_argument("--out", type=Path); s.add_argument("--keep-metadata", action="store_true"); s.set_defaults(f=cmd_clean)
    s = sp.add_parser("to-script"); s.add_argument("nb", type=Path); s.add_argument("--out", type=Path); s.set_defaults(f=cmd_to_script)
    a = p.parse_args()
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
