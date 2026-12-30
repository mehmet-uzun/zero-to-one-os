#!/usr/bin/env python3
"""skill_opt: deterministic helpers for optimizing a skill or instruction file.

The model proposes edits; this script applies them, so what lands in the
candidate file never depends on a model copying text. Ideas follow the
SkillOpt training loop (bounded add/delete/replace edits, a frozen routing
surface, a protected slow-update block, a held-out split kept out of the optimizer prompt;
workflow agents keep file tools, so the split is not tool-isolated).

Subcommands
  split   assign train / holdout / test splits to an eval set (stable hash of seed + id)
  apply   apply bounded edits to the body of a skill file and write a candidate
  diff    unified diff between two files
  verify  check that a proposed file keeps the original frontmatter byte for byte
          and that the original file is unchanged (sha256)

Edit format (JSON list, or {"edits": [...]}), applied in order to the BODY only:
  {"op": "add",     "content": "new line(s)", "after": "<unique text of an existing line>"}  (no after: append)
  {"op": "replace", "anchor": "<unique text of one existing line>", "content": "replacement line(s)"}
  {"op": "delete",  "anchor": "<unique text of one existing line>"}
An anchor is matched after whitespace normalization, must be at least 8 characters
and must occur in exactly one body line outside the protected block. An edit that
changes nothing is reported as unmatched with a reason (anchor not found, ambiguous
anchor, protected, duplicate, no change, leak, over budget, invalid); it is never an
error, so the caller can log it apart from gate-rejected edits.

The edits file may also be {"edits": [...], "slow_block": "text"}; slow_block then
works like --slow-block. --edits-sha256 <hex> refuses (exit 2, nothing written) an
edits file whose stripped text has another sha256, so a caller that hands the JSON
to someone else to write can prove the file is exactly what it sent.

Protected block (written only with --slow-block or slow_block, never by edits):
  <!-- SLOW_UPDATE_START --> ... <!-- SLOW_UPDATE_END -->

Leak check (--evalset): an edit or slow block whose content contains a task id,
shares any 8-word sequence with a task prompt, criterion or reference answer, or
contains a whole eval text of 3-7 words, is refused ("leak"): principles, not
memorized answers. A refused slow block is not written (the old block stays) and
is reported as unmatched with op "slow-block".

Files are read and written byte for byte: a UTF-8 BOM and CRLF line endings are
kept, and every sha256 is over the file bytes (the same value as shasum -a 256).

Exit codes: 0 ok; 1 verify failed; 2 input error.

Usage
  skill_opt.py split --evalset evalset.json --holdout-ratio 0.34 --test-ratio 0 --seed 42 --write
  skill_opt.py apply --base cur.md --edits edits.json --out cand.md --max-edits 4 --evalset evalset.json
  skill_opt.py apply --base cur.md --edits '[]' --out cand.md --slow-block guidance.txt
  skill_opt.py apply --base cur.md --edits e.json --edits-sha256 <hex> --out cand.md --evalset evalset.json
  skill_opt.py diff --a original.md --b proposed.md --out proposed.diff
  skill_opt.py verify --original SKILL.md --proposed proposed/SKILL.md --sha <sha256 of the original>
"""
import argparse
import difflib
import hashlib
import json
import os
import re
import sys

SLOW_START = "<!-- SLOW_UPDATE_START -->"
SLOW_END = "<!-- SLOW_UPDATE_END -->"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
SPLITS = ("train", "holdout", "test")
MIN_ANCHOR = 8
SHINGLE = 8
MIN_PHRASE = 3


class InputError(Exception):
    pass


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read(path):
    """File text exactly as stored: no newline translation, a BOM stays as U+FEFF."""
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            return fh.read()
    except OSError as e:
        raise InputError(f"cannot read {path}: {e.strerror}")
    except UnicodeDecodeError as e:
        raise InputError(f"cannot read {path}: not UTF-8 ({e.reason})")


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def json_arg_text(value):
    """The text of a JSON value given inline or as a file path."""
    v = value.strip()
    return v if v.startswith("[") or v.startswith("{") else read(value)


def parse_json(text):
    try:
        return json.loads(text)
    except ValueError as e:
        raise InputError(f"not valid JSON: {e}")


def load_json_arg(value):
    """A JSON value given inline or as a file path."""
    return parse_json(json_arg_text(value))


def norm(text):
    return " ".join(str(text).split())


# ---------------------------------------------------------------------------
# frontmatter and protected block
# ---------------------------------------------------------------------------

FRONT_OPEN = re.compile(r"\ufeff?---\r?\n")
FRONT_CLOSE = re.compile(r"\n---(?:\r?\n|\r?\Z)")


def split_frontmatter(text):
    """Return (frontmatter including its closing line and newline, body).

    A leading UTF-8 BOM and CRLF line endings belong to the frontmatter, so the
    frozen routing surface is found (and kept byte for byte) in those files too.
    """
    m = FRONT_OPEN.match(text)
    if not m:
        return "", text
    end = FRONT_CLOSE.search(text, m.end() - 1)
    if not end:
        raise InputError("frontmatter opened with --- but never closed")
    return text[:end.end()], text[end.end():]


def protected_range(lines):
    """Return (start, end) line indexes of the protected block, or None."""
    starts = [i for i, l in enumerate(lines) if l.strip() == SLOW_START]
    ends = [i for i, l in enumerate(lines) if l.strip() == SLOW_END]
    if not starts and not ends:
        return None
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        raise InputError("malformed protected block: expected exactly one SLOW_UPDATE_START before one SLOW_UPDATE_END")
    return starts[0], ends[0]


def set_slow_block(lines, content):
    rng = protected_range(lines)
    if rng:
        lines = lines[:rng[0]] + lines[rng[1] + 1:]
    while lines and not lines[-1].strip():
        lines.pop()
    body = [l for l in content.strip("\n").split("\n")] if content.strip() else []
    if body:
        lines = lines + ["", SLOW_START] + body + [SLOW_END]
    return lines


# ---------------------------------------------------------------------------
# leak check
# ---------------------------------------------------------------------------

def words(text):
    return re.findall(r"\w+", str(text).lower())


def shingles(text, n=SHINGLE):
    w = words(text)
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def leak_index(evalset):
    """(task ids, 8-word shingles, whole short texts of 3-7 words) of an eval set."""
    ids, grams, phrases = set(), set(), set()
    for t in tasks_of(evalset):
        tid = str(t.get("id", ""))
        if len(tid) >= 3:
            ids.add(tid.lower())
        texts = [t[f] for f in ("prompt", "reference", "answer") if t.get(f)] + list(t.get("criteria") or [])
        for text in texts:
            w = words(text)
            if len(w) >= SHINGLE:
                grams |= shingles(text)
            elif len(w) >= MIN_PHRASE:
                phrases.add(" ".join(w))
    return ids, grams, phrases


def leaks(content, index):
    ids, grams, phrases = index
    low = str(content).lower()
    for tid in ids:
        if re.search(r"(?<![\w-])" + re.escape(tid) + r"(?![\w-])", low):
            return f"contains task id {tid}"
    if shingles(content) & grams:
        return "repeats an 8-word sequence from the eval set"
    padded = " " + " ".join(words(content)) + " "
    for ph in phrases:
        if " " + ph + " " in padded:
            return "repeats a whole short eval text"
    return ""


# ---------------------------------------------------------------------------
# apply
# ---------------------------------------------------------------------------

def find_line(lines, anchor, prot):
    a = norm(anchor)
    if len(a) < MIN_ANCHOR:
        return None, f"anchor shorter than {MIN_ANCHOR} characters"
    hits = [i for i, l in enumerate(lines) if a in norm(l)]
    free = [i for i in hits if not (prot and prot[0] <= i <= prot[1])]
    if not hits:
        return None, "anchor not found"
    if not free:
        return None, "protected"
    if len(free) > 1:
        return None, f"ambiguous anchor ({len(free)} lines)"
    return free[0], ""


def apply_edits(text, edits, max_edits=None, leak=None, slow_block=None):
    front, body = split_frontmatter(text)
    # A body with CRLF endings only is edited as LF and written back as CRLF;
    # a mixed body is left as it is (norm() ignores the stray \r).
    crlf = "\r\n" in body and body.count("\r\n") == body.count("\n")
    if crlf:
        body = body.replace("\r\n", "\n")
    trailing = body.endswith("\n")
    lines = body[:-1].split("\n") if trailing else body.split("\n")
    if body == "":
        lines = []
    protected_range(lines)  # a malformed block is an input error even with no edits
    before = len(lines)
    applied, unmatched = [], []
    for i, e in enumerate(edits):
        op = str((e or {}).get("op", "")).lower() if isinstance(e, dict) else ""
        rec = {"index": i, "op": op}
        if op not in ("add", "delete", "replace"):
            unmatched.append(dict(rec, reason="invalid op"))
            continue
        if max_edits is not None and len(applied) >= max_edits:
            unmatched.append(dict(rec, reason="over budget"))
            continue
        content = str(e.get("content") or "")
        if op in ("add", "replace") and not content.strip():
            unmatched.append(dict(rec, reason="invalid: empty content"))
            continue
        if SLOW_START in content or SLOW_END in content:
            unmatched.append(dict(rec, reason="protected"))
            continue
        if leak and op != "delete":
            why = leaks(content, leak)
            if why:
                unmatched.append(dict(rec, reason="leak: " + why))
                continue
        prot = protected_range(lines)
        new = content.strip("\n").split("\n")
        if op == "add":
            existing = {norm(l) for l in lines}
            if all(norm(n) in existing for n in new if n.strip()):
                unmatched.append(dict(rec, reason="duplicate"))
                continue
            if e.get("after"):
                at, why = find_line(lines, e["after"], prot)
                if at is None:
                    unmatched.append(dict(rec, reason="after " + why))
                    continue
                lines = lines[:at + 1] + new + lines[at + 1:]
            else:
                at = prot[0] if prot else len(lines)
                while at > 0 and not lines[at - 1].strip():
                    at -= 1
                lines = lines[:at] + new + lines[at:]
        else:
            at, why = find_line(lines, e.get("anchor") or "", prot)
            if at is None:
                unmatched.append(dict(rec, reason=why))
                continue
            if op == "delete":
                lines = lines[:at] + lines[at + 1:]
            else:
                if new == [lines[at]]:
                    unmatched.append(dict(rec, reason="no change"))
                    continue
                lines = lines[:at] + new + lines[at + 1:]
        applied.append(rec)
    if slow_block is not None and leak:
        why = leaks(slow_block, leak)
        if why:
            unmatched.append({"index": None, "op": "slow-block", "reason": "leak: " + why})
            slow_block = None
    if slow_block is not None:
        lines = set_slow_block(lines, slow_block)
    out_body = "\n".join(lines) + ("\n" if trailing or slow_block is not None else "")
    if crlf:
        out_body = out_body.replace("\n", "\r\n")
    return front + out_body, applied, unmatched, before, len(lines)


# ---------------------------------------------------------------------------
# split
# ---------------------------------------------------------------------------

def tasks_of(evalset):
    tasks = evalset.get("tasks") if isinstance(evalset, dict) else evalset
    if not isinstance(tasks, list):
        raise InputError("eval set must be a list of tasks or an object with a tasks list")
    return tasks


def validate_tasks(tasks):
    seen = set()
    for n, t in enumerate(tasks):
        if not isinstance(t, dict):
            raise InputError(f"task #{n} is not an object")
        tid = str(t.get("id", ""))
        if not ID_RE.match(tid):
            raise InputError(f"task #{n} id {tid!r} must match {ID_RE.pattern}")
        if tid in seen:
            raise InputError(f"duplicate task id {tid}")
        seen.add(tid)
        if not str(t.get("prompt", "")).strip():
            raise InputError(f"task {tid} has no prompt")
        crit = t.get("criteria")
        if not isinstance(crit, list) or not crit or not all(isinstance(c, str) and c.strip() for c in crit):
            raise InputError(f"task {tid} needs a non-empty list of criteria strings")
        if t.get("split") not in (None, "") and t["split"] not in SPLITS:
            raise InputError(f"task {tid} has split {t['split']!r}; expected one of {SPLITS}")


def bucket(seed, tid):
    return int(hashlib.sha256((str(seed) + ":" + tid).encode()).hexdigest(), 16) % 100


def assign_splits(tasks, holdout_ratio=0.34, test_ratio=0.0, seed=42):
    """Stable split: the same task stays in the same split across runs.

    Tasks that already carry a split keep it. Guarantees a non-empty holdout and
    train split when there are at least two free tasks, never by moving a test task.
    """
    if not 0 < holdout_ratio < 1 or not 0 <= test_ratio < 1 or holdout_ratio + test_ratio >= 1:
        raise InputError("need 0 < holdout_ratio < 1, 0 <= test_ratio < 1 and holdout_ratio + test_ratio < 1")
    hcut = int(round(holdout_ratio * 100))
    tcut = hcut + int(round(test_ratio * 100))
    free = []
    for t in tasks:
        if t.get("split") in SPLITS:
            continue
        b = bucket(seed, t["id"])
        t["split"] = "holdout" if b < hcut else ("test" if b < tcut else "train")
        free.append(t)
    order = sorted(free, key=lambda t: (bucket(seed, t["id"]), t["id"]))
    if len(free) >= 2 and not any(t["split"] == "holdout" for t in tasks):
        cand = [t for t in order if t["split"] == "train"]
        if cand:
            cand[0]["split"] = "holdout"
    if len(free) >= 2 and not any(t["split"] == "train" for t in tasks):
        cand = [t for t in order if t["split"] == "holdout"]
        if len(cand) > 1:
            cand[-1]["split"] = "train"
    return tasks


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------

def cmd_split(a):
    data = load_json_arg(a.evalset)
    tasks = tasks_of(data)
    validate_tasks(tasks)
    assign_splits(tasks, a.holdout_ratio, a.test_ratio, a.seed)
    counts = {s: sum(1 for t in tasks if t["split"] == s) for s in SPLITS}
    if a.write:
        write(a.evalset, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"ok": True, "counts": counts, "seed": a.seed,
                      "tasks": [{"id": t["id"], "split": t["split"]} for t in tasks]}))
    return 0


def cmd_apply(a):
    base = read(a.base)
    edits_text = json_arg_text(a.edits).strip()
    if a.edits_sha256 and sha256_text(edits_text) != a.edits_sha256.strip().lower():
        raise InputError("edits file sha256 " + sha256_text(edits_text) + " does not match --edits-sha256; "
                         "it is not the JSON the caller sent (rewritten, reformatted or cut)")
    raw = parse_json(edits_text)
    edits = raw.get("edits", []) if isinstance(raw, dict) else raw
    if not isinstance(edits, list):
        raise InputError("edits must be a JSON list or an object with an edits list")
    leak = leak_index(load_json_arg(a.evalset)) if a.evalset else None
    slow = read(a.slow_block) if a.slow_block else None
    if slow is None and isinstance(raw, dict) and raw.get("slow_block") is not None:
        if not isinstance(raw["slow_block"], str):
            raise InputError("slow_block must be a string")
        slow = raw["slow_block"]
    out, applied, unmatched, before, after = apply_edits(base, edits, a.max_edits, leak, slow)
    if split_frontmatter(out)[0] != split_frontmatter(base)[0]:
        raise InputError("internal: frontmatter changed")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    write(a.out, out)
    print(json.dumps({"ok": True, "out": os.path.abspath(a.out), "sha256": sha256_text(out),
                      "base_sha256": sha256_text(base), "changed": out != base,
                      "applied": applied, "unmatched": unmatched,
                      "lines_before": before, "lines_after": after,
                      "frontmatter_sha256": sha256_text(split_frontmatter(out)[0])}))
    return 0


def cmd_diff(a):
    x, y = read(a.a), read(a.b)
    d = "".join(difflib.unified_diff(x.splitlines(True), y.splitlines(True),
                                     fromfile="a/" + os.path.basename(a.a), tofile="b/" + os.path.basename(a.b)))
    if a.out:
        write(a.out, d)
        print(json.dumps({"ok": True, "out": os.path.abspath(a.out), "changed_lines":
                          sum(1 for l in d.splitlines() if l[:1] in "+-" and l[:3] not in ("+++", "---"))}))
    else:
        sys.stdout.write(d)
    return 0


def cmd_verify(a):
    orig, prop = read(a.original), read(a.proposed)
    problems = []
    if split_frontmatter(orig)[0] != split_frontmatter(prop)[0]:
        problems.append("frontmatter differs from the original")
    if a.sha and sha256_text(orig) != a.sha:
        problems.append("original file changed since the run started (sha256 mismatch)")
    lines = split_frontmatter(prop)[1].split("\n")
    try:
        protected_range(lines)
    except InputError as e:
        problems.append(str(e))
    print(json.dumps({"ok": not problems, "problems": problems,
                      "original_sha256": sha256_text(orig), "proposed_sha256": sha256_text(prop)}))
    return 0 if not problems else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Deterministic helpers for skill optimization runs.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("split")
    s.add_argument("--evalset", required=True)
    s.add_argument("--holdout-ratio", type=float, default=0.34)
    s.add_argument("--test-ratio", type=float, default=0.0)
    s.add_argument("--seed", type=int, default=42)
    s.add_argument("--write", action="store_true", help="write the splits back into the eval set file")
    s = sub.add_parser("apply")
    s.add_argument("--base", required=True)
    s.add_argument("--edits", required=True, help="JSON file or inline JSON")
    s.add_argument("--out", required=True)
    s.add_argument("--max-edits", type=int)
    s.add_argument("--evalset", help="eval set used for the leak check")
    s.add_argument("--slow-block", help="file whose text replaces the protected slow-update block")
    s.add_argument("--edits-sha256", help="refuse unless the stripped edits text has this sha256")
    s = sub.add_parser("diff")
    s.add_argument("--a", required=True)
    s.add_argument("--b", required=True)
    s.add_argument("--out")
    s = sub.add_parser("verify")
    s.add_argument("--original", required=True)
    s.add_argument("--proposed", required=True)
    s.add_argument("--sha", help="sha256 of the original recorded at the start of the run")
    a = ap.parse_args(argv)
    try:
        return {"split": cmd_split, "apply": cmd_apply, "diff": cmd_diff, "verify": cmd_verify}[a.cmd](a)
    except InputError as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
