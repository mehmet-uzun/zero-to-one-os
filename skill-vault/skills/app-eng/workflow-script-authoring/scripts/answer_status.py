#!/usr/bin/env python3
"""answer_status: mechanical verdict on worker answer files for a file-based round.

Workers write DIR/<Q>.answer.md and must end it with the line
    === END OF ANSWER <Q> ===
A file whose last meaningful line is not that end line was cut off (output limit, stall, quota).
The orchestrator never reads answer prose; it only acts on this script's verdict.

    answer_status.py DIR Q1 [Q2 ...] [--floor-ratio 0.3]

Per query: "answered" (finished file), "partial" (unfinished file, moved to Q.partial.md; an older and
longer Q.partial.md stays and the new one goes to Q.partial.prev.md), or "no answer" (missing or empty;
an empty file is deleted). Idempotent. Last line: TOTAL, then FLOOR OK or FLOOR STOP.
FLOOR STOP means fewer than floor-ratio of the queries (rounded down, at least 1) came back answered or
partial: treat it as a systemic problem (quota, outage), stop the run, do not relaunch blindly.
Exit 0 normally, 3 on FLOOR STOP, 2 on bad arguments.

    answer_status.py --self-test
Stdlib only, no network.
"""
import re
import sys
import tempfile
from pathlib import Path

ENC = {"encoding": "utf-8", "errors": "replace"}
TAG_ONLY = re.compile(r"(?:\s*</?[A-Za-z_][\w:.-]*\s*/?>)+\s*")


def last_line(text):
    for ln in reversed(text.splitlines()):
        if re.search(r"[A-Za-z0-9]", ln) and not TAG_ONLY.fullmatch(ln):
            return ln
    return ""


def is_end_line(line, stem):
    """Tolerant match: case, rails, markdown dressing, '<stem>.md' or '<stem>.answer.md' forms."""
    if re.search(r"\[[ xX]\]", line):  # a checklist item is a plan, not an end line
        return False
    t = re.sub(r"[^A-Za-z0-9_./ -]+", " ", line.replace("\\_", "_"))
    t = " ".join(t.split()).strip("_- ")
    name = rf"(?:[A-Za-z0-9_./-]*/)?{re.escape(stem)}(?:\.answer\.md|\.md)?"
    return bool(re.fullmatch(rf"END OF ANSWER {name} ?\.?", t, re.IGNORECASE))


def classify(d, stem):
    a, p = d / f"{stem}.answer.md", d / f"{stem}.partial.md"
    if a.exists():
        text = a.read_text(**ENC)
        if not text.strip():
            a.unlink()
        elif is_end_line(last_line(text), stem):
            return "answered"
        else:
            if p.exists() and len(p.read_text(**ENC)) > len(text):
                a.replace(d / f"{stem}.partial.prev.md")
            else:
                if p.exists():
                    p.replace(d / f"{stem}.partial.prev.md")
                a.replace(p)
            return "partial"
    return "partial" if p.exists() and p.read_text(**ENC).strip() else "no answer"


def run(d, stems, ratio):
    counts = {"answered": 0, "partial": 0, "no answer": 0}
    lines = []
    for s in stems:
        st = classify(d, s)
        counts[st] += 1
        lines.append(f"{s}: {st}")
    floor = max(1, int(ratio * len(stems)))
    lines.append(f"TOTAL ({len(stems)}): answered {counts['answered']}, partial {counts['partial']}, no answer {counts['no answer']}")
    ok = counts["answered"] + counts["partial"] >= floor
    lines.append(f"FLOOR {'OK' if ok else 'STOP'} (need {floor})")
    return "\n".join(lines), ok


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "q1.answer.md").write_text("work\n\n**=== END OF ANSWER q1 ===**\n```\n")
        (d / "q2.answer.md").write_text("work cut off mid sen")
        (d / "q3.answer.md").write_text("  \n")
        (d / "q4.answer.md").write_text("text\n=== END OF ANSWER q1 ===\n")  # another query's end line
        want = {"q1": "answered", "q2": "partial", "q3": "no answer", "q4": "partial", "q5": "no answer"}
        out, ok = run(d, list(want), 0.3)
        got = dict(x.split(": ") for x in out.splitlines()[:5])
        assert got == want, (got, out)
        assert (d / "q2.partial.md").exists() and not (d / "q3.answer.md").exists()
        out2, _ = run(d, list(want), 0.3)  # idempotent
        assert out2 == out, out2
        _, ok = run(d, ["q3", "q5", "q6", "q7"], 0.3)
        assert not ok
    print("self-test ok")
    return 0


def main(argv):
    if argv[:1] == ["--self-test"]:
        return self_test()
    ratio = 0.3
    if "--floor-ratio" in argv:
        i = argv.index("--floor-ratio")
        try:
            ratio = float(argv[i + 1])
        except (IndexError, ValueError):
            print("bad --floor-ratio", file=sys.stderr)
            return 2
        argv = argv[:i] + argv[i + 2:]
    if len(argv) < 2 or not Path(argv[0]).is_dir():
        print(__doc__.strip().splitlines()[0], file=sys.stderr)
        return 2
    if not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", s) and ".." not in s for s in argv[1:]):
        print("query names may contain only letters, digits, '_', '.', '-' (no path separators)", file=sys.stderr)
        return 2
    out, ok = run(Path(argv[0]), argv[1:], ratio)
    print(out)
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
