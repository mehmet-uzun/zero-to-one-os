#!/usr/bin/env python3
"""Validate a fine-tuning JSONL dataset before training. Standard library only.

Checks: row shape for the chosen format, empty content, conversation structure (ends on an assistant turn),
exact-duplicate rate, KTO label balance, golden overlap (by task_id and by normalized prompt text),
secret-like strings, and (with --card) the six required dataset card fields. With --eval, a contamination report
between the train file and a held-out file: exact normalized-input matches and shared group keys, as counts
(warnings, never silent deletion). Near-duplicate similarity is NOT checked and the report says so.

Usage:
  python3 check_dataset.py --data train.jsonl --format messages [--goldens eval/goldens.jsonl] [--card card.json]
                           [--eval heldout.jsonl] [--group-keys task_id,trace_id,conversation_id,seed_id]
Formats: instruct, messages, dpo, kto, grpo, auto (detect from the first row).
Exit 0 when no errors; 1 when errors; 2 on unreadable input. Warnings do not fail the run.
"""
import argparse
import hashlib
import json
import re
import sys

CARD_FIELDS = ["provenance", "counts", "synthetic_real_ratio", "dedup_method", "template", "packing_config"]
SECRET_PATTERNS = [
    ("api-key-like", re.compile(r"\b(?:sk|pk|hf|ghp|xox[abp])[-_][A-Za-z0-9_-]{16,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("bearer-token", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}")),
]
VALID_ROLES = {"system", "user", "assistant", "tool"}


def norm(text):
    return re.sub(r"\s+", " ", str(text).strip().lower())


def detect(row):
    if "messages" in row:
        return "messages"
    if "chosen" in row and "rejected" in row:
        return "dpo"
    if "label" in row and "completion" in row:
        return "kto"
    if "instruction" in row or ("prompt" in row and "completion" in row):
        return "instruct"
    if "prompt" in row:
        return "grpo"
    return None


def row_text(row, fmt):
    if fmt == "messages":
        return json.dumps(row["messages"], sort_keys=True, ensure_ascii=False)
    return json.dumps(row, sort_keys=True, ensure_ascii=False)


def prompt_text(row, fmt):
    if fmt == "messages":
        users = [m.get("content", "") for m in row.get("messages", []) if m.get("role") == "user"]
        return users[0] if users and isinstance(users[0], str) else ""
    return row.get("prompt") or row.get("instruction") or ""


DEFAULT_GROUP_KEYS = "task_id,trace_id,conversation_id,seed_id"


def contamination(train_rows, eval_rows, fmt, keys):
    """Counts of eval rows that share a normalized input or a group key value with the train file."""
    t_text = {norm(prompt_text(r, fmt)) for r in train_rows if isinstance(r, dict) and prompt_text(r, fmt)}
    t_keys = {k: {str(r[k]) for r in train_rows if isinstance(r, dict) and r.get(k) not in (None, "")} for k in keys}
    by_input, by_key = 0, {k: 0 for k in keys}
    for r in eval_rows:
        if not isinstance(r, dict):
            continue
        by_input += bool(prompt_text(r, fmt)) and norm(prompt_text(r, fmt)) in t_text
        for k in keys:
            by_key[k] += r.get(k) not in (None, "") and str(r[k]) in t_keys[k]
    return {"eval_rows": len(eval_rows), "input_matches": by_input, "group_key_matches": by_key,
            "not_checked": "near-duplicate similarity"}


def check_row(row, fmt, errs, i):
    def err(msg):
        errs.append("row %d: %s" % (i, msg))
    if fmt == "instruct":
        has_pair = ("instruction" in row and "output" in row) or ("prompt" in row and "completion" in row)
        if not has_pair:
            err("instruct row needs instruction+output or prompt+completion")
        for k in ("output", "completion"):
            if k in row and not str(row[k]).strip():
                err("empty %s" % k)
    elif fmt == "messages":
        msgs = row.get("messages")
        if not isinstance(msgs, list) or len(msgs) < 2:
            return err("messages must be a list of at least 2 turns")
        for m in msgs:
            if not isinstance(m, dict) or m.get("role") not in VALID_ROLES or "content" not in m:
                return err("each message needs role in %s and content" % sorted(VALID_ROLES))
            if isinstance(m["content"], str) and not m["content"].strip():
                err("empty content for role %s" % m["role"])
        if msgs[-1]["role"] != "assistant":
            err("conversation must end on an assistant turn")
        if not any(m["role"] == "assistant" for m in msgs):
            err("no assistant turn: nothing to train on")
    elif fmt == "dpo":
        for k in ("prompt", "chosen", "rejected"):
            if k not in row or not str(row[k]).strip():
                err("missing or empty %s" % k)
        if row.get("chosen") == row.get("rejected"):
            err("chosen equals rejected")
    elif fmt == "kto":
        for k in ("prompt", "completion"):
            if k not in row or not str(row[k]).strip():
                err("missing or empty %s" % k)
        if not isinstance(row.get("label"), bool):
            err("label must be a JSON boolean")
    elif fmt == "grpo":
        if "prompt" not in row or not row["prompt"]:
            err("missing prompt")


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except ValueError as exc:
                    raise SystemExit("%s line %d: invalid JSON (%s)" % (path, n, exc))
    return rows


def run(args):
    rows = load(args.data)
    if not rows:
        raise SystemExit("no rows in %s" % args.data)
    fmt = args.format if args.format != "auto" else detect(rows[0])
    if fmt is None:
        raise SystemExit("could not detect format from the first row; pass --format")
    errors, warnings = [], []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            errors.append("row %d: not an object" % i)
            continue
        check_row(row, fmt, errors, i)
    # duplicates
    seen, dups = set(), 0
    for row in rows:
        h = hashlib.sha256(norm(row_text(row, fmt)).encode()).hexdigest()
        dups += h in seen
        seen.add(h)
    dup_rate = dups / len(rows)
    if dup_rate >= 0.01:
        errors.append("exact duplicate rate %.2f%% (limit is under 1%%)" % (100 * dup_rate))
    if fmt in ("instruct", "messages") and len(rows) < 1000:
        warnings.append("only %d rows; about 1,000 is the recommended SFT floor" % len(rows))
    if fmt == "kto":
        pos = sum(1 for r in rows if r.get("label") is True)
        if pos == 0 or pos == len(rows):
            errors.append("KTO set has only one label value")
    # secrets
    secret_hits = {}
    for i, row in enumerate(rows, 1):
        blob = json.dumps(row, ensure_ascii=False)
        for name, pat in SECRET_PATTERNS:
            if pat.search(blob):
                secret_hits.setdefault(name, []).append(i)
    for name, idx in secret_hits.items():
        errors.append("secret-like string (%s) in rows %s" % (name, idx[:10]))
    # goldens
    overlap = 0
    if args.goldens:
        gids, gtext = set(), set()
        for g in load(args.goldens):
            if "task_id" in g:
                gids.add(str(g["task_id"]))
            for k in ("prompt", "input", "question"):
                if g.get(k):
                    gtext.add(norm(g[k]))
        for i, row in enumerate(rows, 1):
            if str(row.get("task_id", "")) in gids or (prompt_text(row, fmt) and norm(prompt_text(row, fmt)) in gtext):
                overlap += 1
                errors.append("row %d overlaps the golden set" % i) if overlap <= 20 else None
    # train/eval contamination: warn with real counts, never drop rows silently
    contam = None
    if args.eval:
        keys = [k for k in args.group_keys.split(",") if k]
        contam = contamination(rows, load(args.eval), fmt, keys)
        if contam["input_matches"] or any(contam["group_key_matches"].values()):
            warnings.append("train/eval overlap: %d input matches, group key matches %s; re-split by group, do not delete silently"
                            % (contam["input_matches"], contam["group_key_matches"]))
    # card
    card_missing = []
    if args.card:
        with open(args.card, encoding="utf-8") as f:
            card = json.load(f)
        card_missing = [k for k in CARD_FIELDS if card.get(k) in (None, "", [], {})]
        if card_missing:
            errors.append("dataset card missing fields: %s" % card_missing)
        else:
            ratio = card.get("synthetic_real_ratio")
            real = ratio.get("real") if isinstance(ratio, dict) else None
            if isinstance(real, (int, float)) and real < 0.25:
                errors.append("real share %.2f is below the 0.25 floor (state which replay rows count as real)" % real)
    return {"format": fmt, "rows": len(rows), "duplicate_rate": round(dup_rate, 4), "golden_overlap_rows": overlap,
            "errors": errors[:50], "error_count": len(errors), "warnings": warnings,
            "contamination_report": contam}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--format", default="auto", choices=["auto", "instruct", "messages", "dpo", "kto", "grpo"])
    ap.add_argument("--goldens")
    ap.add_argument("--card")
    ap.add_argument("--eval", help="held-out JSONL to compare against the train file")
    ap.add_argument("--group-keys", default=DEFAULT_GROUP_KEYS)
    args = ap.parse_args(argv)
    try:
        out = run(args)
    except (OSError, SystemExit) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 1 if out["error_count"] else 0


if __name__ == "__main__":
    sys.exit(main())
