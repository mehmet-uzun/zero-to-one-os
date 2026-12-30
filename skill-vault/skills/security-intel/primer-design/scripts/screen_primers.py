#!/usr/bin/env python3
"""Bounded in-silico PCR screen: find every ungapped primer binding site in a local FASTA
and list all inward-facing products (F/R, R/F, F/F, R/R). Standard library only, no network.

Exit codes: 0 screen completed (read the status), 2 invalid input or a cap was hit (screen discarded).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

COMP = str.maketrans("ACGTRYSWKMBDHVN", "TGCAYRSWMKVHDBN")
IUPAC = {"A": "A", "C": "C", "G": "G", "T": "T", "R": "AG", "Y": "CT", "S": "GC", "W": "AT",
         "K": "GT", "M": "AC", "B": "CGT", "D": "AGT", "H": "ACT", "V": "ACG", "N": "ACGT"}


class Incomplete(ValueError):
    """The screen cannot support a completed-search result."""


def revcomp(seq):
    return seq.translate(COMP)[::-1]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_fasta(path):
    records, name = {}, None
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(">"):
            name = line[1:].split()[0] if line[1:].split() else ""
            if not name or name in records:
                raise ValueError("FASTA IDs must be nonempty and unique")
            records[name] = []
        elif name is None:
            raise ValueError("Sequence before first FASTA header")
        else:
            records[name].append(line.upper())
    out = {k: "".join(v) for k, v in records.items()}
    for k, v in out.items():
        if not v or set(v) - set(IUPAC):
            raise ValueError(f"Record {k}: empty or non-IUPAC symbols (digits, gaps and RNA U are rejected)")
    if not out:
        raise ValueError("Empty FASTA")
    return out


def read_pairs(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if not {"pair_id", "forward", "reverse"} <= set(reader.fieldnames or []):
            raise ValueError("Pairs TSV needs columns pair_id, forward, reverse (tab-separated)")
        pairs, seen = [], set()
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("Malformed pairs row")
            pid = row["pair_id"].strip()
            if not pid or pid in seen:
                raise ValueError("pair_id must be unique and nonempty")
            seen.add(pid)
            for key in ("forward", "reverse"):
                row[key] = row[key].strip().upper()
                if not row[key] or set(row[key]) - set("ACGT"):
                    raise ValueError(f"{pid}: {key} must be unambiguous ACGT, 5'->3' as ordered (annealing core only)")
            pairs.append({"pair_id": pid, "forward": row["forward"], "reverse": row["reverse"]})
    if not pairs:
        raise ValueError("No primer pairs")
    return pairs


def read_expected(path, pairs, refs, circular):
    result = {p["pair_id"]: [] for p in pairs}
    if not path:
        return result
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if set(reader.fieldnames or []) != {"pair_id", "record_id", "start", "end"}:
            raise ValueError("Expected TSV needs exactly pair_id, record_id, start, end (0-based, half-open)")
        for row in reader:
            pid, rec = row["pair_id"], row["record_id"]
            if pid not in result or rec not in refs:
                raise ValueError("Unknown pair_id or record_id in expected TSV")
            start, end = int(row["start"]), int(row["end"])
            limit = len(refs[rec]) * (2 if rec in circular else 1)
            if not (0 <= start < len(refs[rec]) and start < end <= limit):
                raise ValueError("Expected interval outside the molecule")
            result[pid].append((rec, start, end))
    return result


def window(seq, start, length, circular):
    if circular:
        if length > len(seq):
            return None
        start %= len(seq)
        end = start + length
        return seq[start:end] if end <= len(seq) else seq[start:] + seq[:end - len(seq)]
    return seq[start:start + length] if 0 <= start and start + length <= len(seq) else None


def score(primer, win, strand, args):
    oriented = win if strand == "+" else revcomp(win)
    mism = [i for i, (p, r) in enumerate(zip(primer, oriented), 1) if p not in IUPAC[r]]
    ambig = [i for i, r in enumerate(oriented, 1) if r not in "ACGT"]
    boundary = len(primer) - args.three_prime_bases
    term = [i for i in mism if i > boundary]
    if len(mism) > args.max_mismatches or len(term) > args.max_three_prime_mismatches:
        return None
    return {"mismatches": len(mism), "mismatch_positions_from_3prime": sorted(len(primer) - i + 1 for i in mism),
            "three_prime_mismatches": len(term), "unresolved_ambiguity": bool(ambig)}


def find_hits(primers, refs, circular, args):
    work = sum((len(s) if r in circular else max(0, len(s) - len(p) + 1)) * len(p) * 2
               for p in primers for r, s in refs.items() if len(p) <= len(s))
    if work > args.max_comparisons:
        raise Incomplete(f"Needs {work:,} base comparisons, cap is {args.max_comparisons:,}; raise it deliberately or use BLAST/Primer-BLAST")
    hits, total = {p: [] for p in primers}, 0
    for p in primers:
        for rec, seq in refs.items():
            circ = rec in circular
            if len(p) > len(seq):
                continue
            for strand in "+-":
                for start in range(len(seq) if circ else len(seq) - len(p) + 1):
                    sc = score(p, window(seq, start, len(p), circ), strand, args)
                    if sc:
                        total += 1
                        if total > args.max_hits:
                            raise Incomplete("Binding-hit cap exceeded; screen discarded, not truncated")
                        hits[p].append({"record_id": rec, "start": start, "end": start + len(p), "strand": strand, **sc})
    return hits, work


def products(pair, hits, refs, circular, expected, args):
    labeled = []
    for role in ("F", "R"):
        for h in hits[pair["forward" if role == "F" else "reverse"]]:
            labeled.append({**h, "role": role})
    by_rec = defaultdict(lambda: {"+": [], "-": []})
    for h in labeled:
        by_rec[h["record_id"]][h["strand"]].append(h)
    if sum(len(g["+"]) * len(g["-"]) for g in by_rec.values()) > args.max_product_combinations:
        raise Incomplete(f"{pair['pair_id']}: product-combination cap exceeded")
    found, out, hit_exp = [], [], set()
    for rec, g in by_rec.items():
        length = len(refs[rec])
        for a in g["+"]:
            for b in g["-"]:
                bs, be = b["start"], b["end"]
                if rec in circular and bs < a["end"]:
                    bs, be = bs + length, be + length
                if bs < a["end"]:
                    continue
                size = be - a["start"]
                if (rec in circular and size > length) or not args.min_product <= size <= args.max_product:
                    continue
                kind = a["role"] + "/" + b["role"]
                coord = (rec, a["start"], be)
                intended = coord in expected and kind in ("F/R", "R/F")
                if intended:
                    hit_exp.add(coord)
                out.append({"record_id": rec, "start": a["start"], "end": be, "length": size, "roles": kind,
                            "left_mismatches": a["mismatches"], "right_mismatches": b["mismatches"],
                            "left_3prime_mismatches": a["three_prime_mismatches"],
                            "right_3prime_mismatches": b["three_prime_mismatches"],
                            "class": "intended" if intended else ("potential_off_target" if expected else "unclassified")})
                if len(out) > args.max_products:
                    raise Incomplete(f"{pair['pair_id']}: product cap exceeded")
    missing = [e for e in expected if e not in hit_exp]
    unresolved = any(h["unresolved_ambiguity"] for h in labeled)
    if unresolved:
        status = "incomplete"
    elif not expected:
        status = "no_expected_target"
    elif missing:
        status = "intended_target_not_found"
    elif any(p["class"] == "potential_off_target" for p in out):
        status = "potential_off_target"
    else:
        status = "no_off_target_found_within_search_scope"
    return {"pair_id": pair["pair_id"], "status": status, "hit_count": len(labeled), "products": out,
            "missing_expected": [list(m) for m in missing], "unresolved_ambiguity": unresolved}


def build_parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pairs", required=True, type=Path, help="TSV: pair_id, forward, reverse (annealing cores, 5'->3')")
    p.add_argument("--reference", required=True, type=Path, help="FASTA with unique record IDs")
    p.add_argument("--expected", type=Path, help="TSV: pair_id, record_id, start, end (0-based half-open)")
    p.add_argument("--output", required=True, type=Path, help="New JSON report path (never overwritten)")
    p.add_argument("--circular", action="append", default=[], metavar="RECORD_ID")
    p.add_argument("--min-product", type=int, default=40)
    p.add_argument("--max-product", type=int, default=2000)
    p.add_argument("--max-mismatches", type=int, default=2)
    p.add_argument("--three-prime-bases", type=int, default=5)
    p.add_argument("--max-three-prime-mismatches", type=int, default=0)
    p.add_argument("--max-comparisons", type=int, default=100_000_000)
    p.add_argument("--max-hits", type=int, default=100_000)
    p.add_argument("--max-products", type=int, default=100_000)
    p.add_argument("--max-product-combinations", type=int, default=1_000_000)
    return p


def run(args):
    if args.output.exists():
        raise ValueError("Output exists; choose a new path")
    for path in (args.pairs, args.reference, args.expected):
        if path and path.resolve() == args.output.resolve():
            raise ValueError("Output must not overwrite an input")
    if args.min_product > args.max_product or min(args.max_mismatches, args.max_three_prime_mismatches) < 0:
        raise ValueError("Invalid product-size or mismatch bounds")
    if args.max_three_prime_mismatches > args.three_prime_bases:
        raise ValueError("3-prime mismatch limit exceeds its window")
    pairs, refs = read_pairs(args.pairs), read_fasta(args.reference)
    circular = set(args.circular)
    if circular - set(refs):
        raise ValueError("Unknown --circular record ID")
    primers = sorted({p[k] for p in pairs for k in ("forward", "reverse")})
    if any(args.three_prime_bases > len(p) for p in primers):
        raise ValueError("3-prime window exceeds a primer length")
    expected = read_expected(args.expected, pairs, refs, circular)
    hits, work = find_hits(primers, refs, circular, args)
    results = [products(p, hits, refs, circular, expected[p["pair_id"]], args) for p in pairs]
    order = ["incomplete", "intended_target_not_found", "potential_off_target", "no_expected_target",
             "no_off_target_found_within_search_scope"]
    status = next(s for s in order if s in {r["status"] for r in results})
    return {"status": status, "exhaustive_within_model": True, "settings": {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
            "reference_sha256": sha256(args.reference), "pairs_sha256": sha256(args.pairs),
            "record_lengths": {k: len(v) for k, v in refs.items()}, "base_comparisons": work, "pairs": results,
            "limitations": ["Ungapped bounded-mismatch model; not experimental specificity.",
                            "Only supplied reference records are screened; indels, absent haplotypes and tails are not.",
                            "Reference ambiguity is treated as unresolved and makes the pair incomplete."]}


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        report = run(args)
    except (ValueError, OSError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{report['status']}: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
