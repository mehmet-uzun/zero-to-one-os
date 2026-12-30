#!/usr/bin/env python3
"""citecheck.py - deterministic citation checks for evidence-first reading.

Stdlib only, no network, reads local files only.

answer   Closed-corpus check. Every sentence of an answer must carry at least
         one marker [file:location] (or [file]) that names a file inside the
         corpus folder. Quoted passages ("...", 20+ characters) must appear
         verbatim (whitespace and case normalized) in one of the files the
         sentence cites. Lines that say the answer is not in the sources are
         allowed without a marker. Exit 1 when anything fails.

refs     Reference reconciliation. Extracts DOIs, numbered reference lines
         ([n] ...) and author-year citations from a source document and
         reports counts; with --bibliography, compares the DOI sets and the
         number of numbered entries. Exit 1 on mismatch.

Marker examples: [report.md:p4]  [notes/interview.md:§2.1]  [a.md:p3; b.md:l120]

Usage:
  python3 citecheck.py answer --corpus sources/ --answer answer.md [--json]
  python3 citecheck.py refs --source paper.md [--bibliography summary.md] [--json]
  python3 citecheck.py --selftest
"""

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

EXT = r"\.(?:md|markdown|txt|csv|json|html?|pdf|docx?|pptx?|xlsx?|epub)"
MARKER = re.compile(r"\[([^\[\]:;]+?" + EXT + r")(?::[^\]\[;]*)?((?:;\s*[^\[\];:]+?" + EXT + r"(?::[^\]\[;]*)?)*)\]", re.I)
TEXT_SUFFIXES = {".md", ".markdown", ".txt", ".csv", ".json", ".htm", ".html"}
NOT_IN_SOURCES = re.compile(r"^\W*(not in the sources|the sources do not (say|cover|address)|kaynakta yok|kaynaklarda yok)\b", re.I)
QUOTE = re.compile(r"[\"“]([^\"”]{20,})[\"”]")
DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"'<>\]\[),;]+)", re.I)
NUMBERED = re.compile(r"^\s*\[(\d{1,4})\]\s+\S", re.M)
AUTHOR_YEAR = re.compile(r"\b([A-Z][A-Za-z'\-]+(?:\s(?:&|and)\s[A-Z][A-Za-z'\-]+|\set al\.)?),?\s\(?((?:19|20)\d{2})[a-z]?\)?")


def norm(text):
    return " ".join(text.replace("’", "'").split()).lower()


def corpus_files(folder):
    root = Path(folder)
    files = {}
    for p in root.rglob("*"):
        if p.is_file() and not p.name.startswith("."):
            rel = p.relative_to(root).as_posix()
            files[rel] = p
    return files


def resolve(name, files):
    name = name.strip()
    if name in files:
        return name
    matches = [k for k in files if k.endswith("/" + name) or k == name]
    return matches[0] if len(matches) == 1 else None


def units(text):
    """Yield (line_no, sentence) for prose; skip headings, tables, code and blank lines.

    A fragment made only of markers ("Claim. [a.md:p2]") is attached to the
    sentence before it on the same line.
    """
    in_code = False
    for no, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not s or s.startswith("#") or s.startswith("|"):
            continue
        s = re.sub(r"^(>\s*)+", "", s)
        s = re.sub(r"^([-*+]|\d+[.)])\s+", "", s)
        merged = []
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"\u201c(\[])", s):
            bare = re.sub(r"\[[^\]]*\]", "", sent).strip(" .;,")
            if not bare and merged:
                merged[-1] += " " + sent
            elif len(bare) >= 3:
                merged.append(sent)
        for sent in merged:
            yield no, sent


def markers_in(sentence):
    names = []
    for m in MARKER.finditer(sentence):
        names.append(m.group(1))
        if m.group(2):
            for extra in m.group(2).split(";"):
                extra = extra.strip()
                if extra:
                    names.append(extra.split(":", 1)[0].strip())
    return names


def check_answer(corpus, answer_text):
    files = corpus_files(corpus)
    cache = {}
    report = {"sentences": 0, "cited": 0, "uncited": [], "unknown_files": [], "unverified_quotes": [],
              "corpus_files": len(files)}
    for no, sent in units(answer_text):
        report["sentences"] += 1
        if NOT_IN_SOURCES.search(sent):
            report["cited"] += 1
            continue
        names = markers_in(sent)
        if not names:
            report["uncited"].append({"line": no, "text": sent[:160]})
            continue
        report["cited"] += 1
        resolved = []
        for n in names:
            r = resolve(n, files)
            if r is None:
                report["unknown_files"].append({"line": no, "file": n})
            else:
                resolved.append(r)
        for q in QUOTE.findall(sent):
            hay = []
            for r in resolved:
                if files[r].suffix.lower() not in TEXT_SUFFIXES:
                    continue  # binary original: quote cannot be verified, cite the converted text
                if r not in cache:
                    cache[r] = norm(files[r].read_text(encoding="utf-8", errors="replace"))
                hay.append(cache[r])
            if not any(norm(q) in h for h in hay):
                report["unverified_quotes"].append({"line": no, "quote": q[:120]})
    report["ok"] = not (report["uncited"] or report["unknown_files"] or report["unverified_quotes"])
    return report


def extract_refs(text):
    dois = sorted({d.rstrip(".").lower() for d in DOI.findall(text)})
    numbered = sorted({int(n) for n in NUMBERED.findall(text)})
    author_year = sorted({f"{a} ({y})" for a, y in AUTHOR_YEAR.findall(text)})
    return {"dois": dois, "numbered": numbered, "author_year": author_year}


def check_refs(source_text, bib_text=None):
    src = extract_refs(source_text)
    out = {"source": {"doi_count": len(src["dois"]), "numbered_count": len(src["numbered"]),
                      "author_year_count": len(src["author_year"]), "dois": src["dois"],
                      "numbered_gaps": [n for n in range(1, (max(src["numbered"]) if src["numbered"] else 0) + 1)
                                        if n not in src["numbered"]]}}
    ok = True
    if bib_text is not None:
        bib = extract_refs(bib_text)
        missing = sorted(set(src["dois"]) - set(bib["dois"]))
        extra = sorted(set(bib["dois"]) - set(src["dois"]))
        out["bibliography"] = {"doi_count": len(bib["dois"]), "numbered_count": len(bib["numbered"]),
                               "dois_missing_from_bibliography": missing, "dois_not_in_source": extra}
        ok = not missing and not extra and (not src["numbered"] or len(bib["numbered"]) in (0, len(src["numbered"])))
    out["ok"] = ok
    return out


def selftest():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "src").mkdir()
        (root / "src" / "report.md").write_text("Revenue grew 12% in 2025 according to the audited accounts.\n", encoding="utf-8")
        (root / "src" / "memo.md").write_text("The pilot ran for six weeks in two regions.\n", encoding="utf-8")
        good = ('# Answer\n\nRevenue grew 12% in 2025 [report.md:p1]. The pilot ran six weeks [memo.md].\n'
                '- The report says "Revenue grew 12% in 2025 according to the audited" [report.md:p1].\n'
                'Not in the sources: the 2026 forecast.\n')
        r = check_answer(root / "src", good)
        assert r["ok"] and r["sentences"] == 4, r
        r = check_answer(root / "src", "The pilot lasted six weeks. [memo.md:l1]\nSee Figure 2.1 [memo.md].\n")
        assert r["ok"] and r["sentences"] == 2, r
        bad = ('Revenue grew 12% [report.md]. Costs fell sharply.\n'
               'See [missing.md:p2] for detail.\n'
               'It "grew by an amazing twenty percent overall" [report.md].\n')
        r = check_answer(root / "src", bad)
        assert not r["ok"] and len(r["uncited"]) == 1 and len(r["unknown_files"]) == 1, r
        assert len(r["unverified_quotes"]) == 1, r
        src = "As shown by Doe et al. (2021) and doi:10.1234/ABC.1.\n[1] First ref\n[2] Second ref\n[4] Fourth\n"
        rr = check_refs(src, "Bibliography: https://doi.org/10.1234/abc.1\n[1] a\n[2] b\n[3] c\n")
        assert rr["source"]["numbered_gaps"] == [3] and rr["ok"], rr
        rr = check_refs(src, "No references here.")
        assert not rr["ok"] and rr["bibliography"]["dois_missing_from_bibliography"] == ["10.1234/abc.1"], rr
    return "selftest OK"


def main(argv):
    ap = argparse.ArgumentParser(description="Citation checks for closed-corpus answers and reference lists.")
    ap.add_argument("command", nargs="?", choices=["answer", "refs"])
    ap.add_argument("--corpus", help="(answer) folder with the converted source files")
    ap.add_argument("--answer", help="(answer) Markdown answer to check")
    ap.add_argument("--source", help="(refs) source document as text or Markdown")
    ap.add_argument("--bibliography", help="(refs) your output whose reference list should match")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        print(selftest())
        return 0
    try:
        if args.command == "answer" and args.corpus and args.answer:
            out = check_answer(args.corpus, Path(args.answer).read_text(encoding="utf-8"))
        elif args.command == "refs" and args.source:
            bib = Path(args.bibliography).read_text(encoding="utf-8") if args.bibliography else None
            out = check_refs(Path(args.source).read_text(encoding="utf-8", errors="replace"), bib)
        else:
            ap.print_help()
            return 2
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json or args.command == "refs":
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        print(f"Sentences: {out['sentences']}, cited: {out['cited']}, corpus files: {out['corpus_files']}")
        for u in out["uncited"]:
            print(f"UNCITED line {u['line']}: {u['text']}")
        for u in out["unknown_files"]:
            print(f"UNKNOWN FILE line {u['line']}: {u['file']}")
        for u in out["unverified_quotes"]:
            print(f"QUOTE NOT FOUND line {u['line']}: \"{u['quote']}\"")
        print("OK" if out["ok"] else "FAIL")
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
