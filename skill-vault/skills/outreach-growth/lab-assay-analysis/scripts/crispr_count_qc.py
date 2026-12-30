#!/usr/bin/env python3
"""QC for a pooled CRISPR screen count table before any statistical test. Standard library only.

Checks: count table and library agree, no numeric sample labels, contrast groups are explicit and
disjoint, control guides are consistent, then per-sample depth, zero fraction, Gini and
within-condition replicate correlation. Flags are review prompts, never acceptance thresholds.
Exit 0 when the table is valid (read the warnings), 1 on invalid input.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path


def is_number(text):
    try:
        float(text)
        return True
    except ValueError:
        return False


def bad_id(text):
    return not text or any(c.isspace() for c in text)


def read_counts(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.reader(handle, delimiter="\t"))
    if len(rows) < 2 or len(rows[0]) < 4 or [x.lower() for x in rows[0][:2]] != ["sgrna", "gene"]:
        raise ValueError("Count table needs a header starting sgRNA, Gene and at least two sample columns")
    samples = rows[0][2:]
    if len(set(samples)) != len(samples) or any(bad_id(s) or "," in s for s in samples):
        raise ValueError("Sample labels must be unique, nonempty, without whitespace or commas")
    if any(is_number(s) for s in samples):
        raise ValueError("Numeric sample labels are read as indices or counts by MAGeCK; rename (for example c1, t1)")
    guides, genes, matrix = [], [], []
    for n, row in enumerate(rows[1:], 2):
        if len(row) != len(rows[0]) or bad_id(row[0]) or bad_id(row[1]):
            raise ValueError(f"Row {n}: missing fields or whitespace in guide/gene ID")
        try:
            values = [int(v) for v in row[2:]]
        except ValueError:
            raise ValueError(f"Row {n}: counts must be integers") from None
        if min(values) < 0:
            raise ValueError(f"Row {n}: negative count")
        guides.append(row[0]); genes.append(row[1]); matrix.append(values)
    if len(set(guides)) != len(guides):
        raise ValueError("Duplicate guide IDs")
    if any(sum(col) == 0 for col in zip(*matrix)):
        raise ValueError("A sample has zero total reads")
    return samples, guides, genes, matrix


def read_library(path):
    """Headerless TSV: guide, sequence, gene."""
    lib, seqs = {}, set()
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        for n, row in enumerate(csv.reader(handle, delimiter="\t"), 1):
            if len(row) != 3 or not all(row):
                raise ValueError(f"Library row {n}: expected guide, sequence, gene (no header)")
            guide, seq, gene = row[0], row[1].upper(), row[2]
            if bad_id(guide) or bad_id(gene) or set(seq) - set("ACGT") or guide in lib or seq in seqs:
                raise ValueError(f"Library row {n}: invalid ID, ambiguous or duplicate sequence")
            lib[guide] = gene
            seqs.add(seq)
    if not lib:
        raise ValueError("Empty library")
    return lib


def gini(values):
    ordered = sorted(values)
    total = sum(ordered)
    if total == 0:
        return None
    n = len(ordered)
    return 2 * sum(i * x for i, x in enumerate(ordered, 1)) / (n * total) - (n + 1) / n


def log_corr(a, b):
    x, y = [math.log2(v + 1) for v in a], [math.log2(v + 1) for v in b]
    mx, my = statistics.fmean(x), statistics.fmean(y)
    num = sum((p - mx) * (q - my) for p, q in zip(x, y))
    den = math.sqrt(sum((p - mx) ** 2 for p in x) * sum((q - my) ** 2 for q in y))
    return num / den if den else None


def inspect(counts, library, control, treatment, control_guides, paired):
    samples, guides, genes, matrix = read_counts(counts)
    if not control or not treatment or set(control) & set(treatment) or len(set(control + treatment)) != len(control + treatment):
        raise ValueError("--control and --treatment must be nonempty, disjoint, without duplicates")
    if not set(control + treatment) <= set(samples):
        raise ValueError("Unknown sample label in the contrast")
    if paired and len(control) != len(treatment):
        raise ValueError("--paired needs equal group sizes in matching biological order")
    if library:
        lib = read_library(library)
        if set(lib) != set(guides):
            raise ValueError("Count and library guide sets differ (zero-count library guides must stay in the table)")
        if any(lib[g] != gene for g, gene in zip(guides, genes)):
            raise ValueError("Gene annotation differs between count table and library")
    ctrl = []
    if control_guides:
        ctrl = Path(control_guides).read_text(encoding="utf-8").split()
        if len(ctrl) < 2 or len(set(ctrl)) != len(ctrl) or not set(ctrl) <= set(guides):
            raise ValueError("Control-guide file: at least two unique known guide IDs, one per line (guide IDs, not gene names)")
        cs = set(ctrl)
        cgenes = {gn for g, gn in zip(guides, genes) if g in cs}
        if any(gn in cgenes and g not in cs for g, gn in zip(guides, genes)):
            raise ValueError("A gene cannot mix control and non-control guides")
        if any(sum(col) == 0 for col in zip(*[r for g, r in zip(guides, matrix) if g in cs])):
            raise ValueError("Control guides have zero counts in a sample")
    cols = dict(zip(samples, zip(*matrix)))
    per_sample = {s: {"reads": sum(v), "zero_fraction": v.count(0) / len(v),
                      "median_reads_per_guide": statistics.median(v), "gini_raw_counts": gini(v)}
                  for s, v in cols.items()}
    corr = {f"{a} vs {b}": log_corr(cols[a], cols[b])
            for grp in (control, treatment) for a, b in itertools.combinations(grp, 2)}
    per_gene = Counter(genes)
    warn = []
    if min(len(control), len(treatment)) < 2:
        warn.append("A condition has no biological replicate: dispersion and reproducibility are not estimable")
    if any(v["zero_fraction"] > 0.1 for v in per_sample.values()):
        warn.append("More than 10% zero-count guides in a sample: review bottleneck and mapping (review prompt, not a rule)")
    if any(v is None for v in corr.values()):
        warn.append("A replicate correlation is undefined (constant counts)")
    if any(v is not None and v < 0.8 for v in corr.values()):
        warn.append("Within-condition log2 count correlation below 0.8: inspect replicate effects (high correlation can still hide artifacts)")
    if min(per_gene.values()) < 3:
        warn.append("Some genes have fewer than three guides: check guide concordance")
    return {"guides": len(guides), "genes": len(per_gene), "samples": per_sample,
            "within_condition_log2_count_correlations": corr, "control": control, "treatment": treatment,
            "paired": paired, "control_guides": len(ctrl), "warnings": warn,
            "note": "Read depth is not cell coverage; the Gini here uses raw counts and is not MAGeCK's count-summary Gini."}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--counts", required=True, type=Path, help="TSV with header sgRNA, Gene, sample columns")
    p.add_argument("--library", type=Path, help="headerless TSV: guide, sequence, gene")
    p.add_argument("--control", nargs="+", required=True, help="control sample labels (the baseline group)")
    p.add_argument("--treatment", nargs="+", required=True, help="treatment sample labels")
    p.add_argument("--control-guides", type=Path, help="negative-control guide IDs, one per line")
    p.add_argument("--paired", action="store_true")
    p.add_argument("--output", type=Path, help="new JSON path (never overwritten)")
    a = p.parse_args(argv)
    try:
        if a.output and a.output.exists():
            raise ValueError("Output exists; choose a new path")
        report = inspect(a.counts, a.library, a.control, a.treatment, a.control_guides, a.paired)
        if a.output:
            a.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
