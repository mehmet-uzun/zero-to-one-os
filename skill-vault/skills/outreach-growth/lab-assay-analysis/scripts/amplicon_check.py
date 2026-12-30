#!/usr/bin/env python3
"""Pre-flight and post-run checks for paired-end 16S amplicon runs. Standard library only.

  overlap    predicted merge overlap from truncation lengths and the longest primer-free insert
  validate   manifest, metadata, FASTQ pairing and primer-prefix profile (reads every record)
  retention  stage-by-stage read retention from an exported DADA2 stats.tsv

Overlap and retention figures are geometry and review heuristics, not proof of merging or quality.
Exit 0 on success, 1 on invalid input.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import itertools
import json
import math
import re
import sys
from pathlib import Path

IUPAC = dict(zip("ACGTRYSWKMBDHVN", ["A", "C", "G", "T", "AG", "CT", "GC", "AT", "GT", "AC", "CGT", "AGT", "ACT", "ACG", "ACGT"]))
MANIFEST = ["sample-id", "forward-absolute-filepath", "reverse-absolute-filepath"]
ID_HEADERS = {"id", "sampleid", "sample id", "sample-id", "featureid", "feature id", "feature-id"}


def overlap(trunc_f, trunc_r, amplicon_max, minimum=12):
    if min(trunc_f, trunc_r, amplicon_max) <= 0 or minimum < 12:
        raise ValueError("Lengths must be positive and the minimum overlap at least 12")
    value = trunc_f + trunc_r - amplicon_max
    if value < minimum:
        raise ValueError(f"Predicted overlap {value} bp is below {minimum}; lengths are positions after primer removal, "
                         "amplicon_max is the longest primer-free insert")
    return {"predicted_overlap_bp": value, "note": "geometry only; says nothing about quality or successful merging"}


def fastq(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="ascii") as handle:
        while True:
            head = handle.readline()
            if not head:
                return
            seq, plus, qual = (handle.readline().rstrip("\r\n") for _ in range(3))
            if not head.startswith("@") or not plus.startswith("+") or not seq or len(seq) != len(qual):
                raise ValueError(f"Malformed four-line FASTQ record in {path}")
            if set(seq.upper()) - set("ACGTN") or any(not 33 <= ord(c) <= 126 for c in qual):
                raise ValueError(f"Invalid base or Phred+33 character in {path}")
            token = head[1:].split()
            ident = re.sub(r"/[12]$", "", token[0]) if token else ""
            if not ident:
                raise ValueError(f"Empty read ID in {path}")
            yield ident, seq.upper()


def primer_match(seq, primer):
    return len(seq) >= len(primer) and all(b in IUPAC[p] for b, p in zip(seq, primer))


def metadata_ids(path):
    with Path(path).open(encoding="utf-8-sig") as handle:
        rows = [[c.strip() for c in r] for r in csv.reader(handle, delimiter="\t")]
    rows = [r for r in rows if any(r) and not r[0].startswith("#q2:")]
    if not rows or rows[0][0].lower() not in ID_HEADERS:
        raise ValueError("Metadata must start with a sample-id column")
    if any(len(r) != len(rows[0]) for r in rows):
        raise ValueError("Metadata rows differ in length from the header")
    ids = [r[0] for r in rows[1:]]
    if not ids or len(set(ids)) != len(ids) or any(not i or i.lower() in ID_HEADERS for i in ids):
        raise ValueError("Metadata sample IDs are empty, reserved or duplicated")
    return set(ids)


def validate(manifest, metadata, primer_f, primer_r, trunc_f, trunc_r, amplicon_max):
    primers = (primer_f.upper(), primer_r.upper())
    if any(not p or set(p) - set(IUPAC) for p in primers):
        raise ValueError("Primers must be IUPAC DNA, 5'->3' as sequenced")
    result = overlap(trunc_f, trunc_r, amplicon_max)
    with Path(manifest).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if reader.fieldnames != MANIFEST:
            raise ValueError(f"Manifest must be tab-separated with columns {MANIFEST}")
        rows = list(reader)
    seen, used, samples = set(), set(), []
    for row in rows:
        if None in row or any(not (row[k] or "").strip() for k in MANIFEST):
            raise ValueError("Manifest rows need exactly three nonempty tab-separated cells")
        sid = row["sample-id"].strip()
        if sid.startswith("#") or sid.lower() in ID_HEADERS or sid in seen:
            raise ValueError(f"Reserved or duplicate sample ID: {sid}")
        seen.add(sid)
        files = [Path(row[k].strip()) for k in MANIFEST[1:]]
        if any(not f.is_absolute() or not f.is_file() for f in files):
            raise ValueError(f"{sid}: FASTQ paths must be absolute existing files")
        if len({f.resolve() for f in files}) != 2 or any(f.resolve() in used for f in files):
            raise ValueError(f"{sid}: a FASTQ file is repeated")
        used.update(f.resolve() for f in files)
        count = eligible = 0
        hit, short = [0, 0], [0, 0]
        for fwd, rev in itertools.zip_longest(fastq(files[0]), fastq(files[1])):
            if fwd is None or rev is None or fwd[0] != rev[0]:
                raise ValueError(f"{sid}: read IDs, order or counts differ between mates")
            count += 1
            lens = (len(fwd[1]) - len(primers[0]), len(rev[1]) - len(primers[1]))
            eligible += lens[0] >= trunc_f and lens[1] >= trunc_r
            for i, read in enumerate((fwd, rev)):
                if count <= 1000:
                    hit[i] += primer_match(read[1], primers[i])
                short[i] += lens[i] < (trunc_f, trunc_r)[i]
        if eligible == 0:
            raise ValueError(f"{sid}: no pair reaches the truncation lengths after primer removal")
        samples.append({"sample_id": sid, "raw_pairs": count, "length_eligible_pairs": eligible,
                        "exact_primer_prefix_fraction_first_1000": [h / min(count, 1000) for h in hit],
                        "short_fraction": [s / count for s in short]})
    if not seen or metadata_ids(metadata) != seen:
        raise ValueError("Manifest and metadata sample IDs must match exactly")
    warn = [f"{s['sample_id']}: under 80% exact primer-prefix matches; check orientation, adapters, already-trimmed reads"
            for s in samples if min(s["exact_primer_prefix_fraction_first_1000"]) < 0.8]
    return {**result, "samples": samples, "warnings": warn}


def retention(stats, raw_counts=None):
    with Path(stats).open(encoding="utf-8") as handle:
        rows = list(csv.DictReader((l for l in handle if not l.startswith("#q2:")), delimiter="\t"))
    out, warn = [], []
    for row in rows:
        sid = (row.get("sample-id") or row.get("sampleid") or row.get("#SampleID") or "").strip()
        if not sid:
            raise ValueError("Stats table lacks sample IDs")
        if "concatenated" in row:
            raise ValueError("Merged-only statistics expected (retain_unmerged=False)")
        vals = [float(row[k]) for k in ("input", "filtered", "denoised", "merged", "non-chimeric")]
        if any(not math.isfinite(v) or v < 0 or not v.is_integer() for v in vals):
            raise ValueError("Invalid read counts")
        if any(b > a for a, b in zip(vals, vals[1:])):
            raise ValueError("Counts increase between stages")
        raw = raw_counts[sid] if raw_counts else int(vals[0])
        frac = vals[-1] / raw if raw else 0.0
        if frac < 0.5:
            warn.append(f"{sid}: {frac:.1%} retained; inspect filtering (input to filtered), reverse denoising and merging "
                        "(denoised to merged) and chimeras (merged to non-chimeric)")
        out.append({"sample_id": sid, "denominator": "raw pairs" if raw_counts else "DADA2 input pairs",
                    "non_chimeric": int(vals[-1]), "retained_fraction": frac})
    if not out or len({o["sample_id"] for o in out}) != len(out):
        raise ValueError("Empty or duplicate samples in stats")
    return {"samples": out, "warnings": warn,
            "note": "The 50% flag is a review heuristic. Compare loss by batch, treatment and controls before relaxing any setting."}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    for name in ("overlap", "validate"):
        s = sub.add_parser(name)
        s.add_argument("--trunc-f", type=int, required=True)
        s.add_argument("--trunc-r", type=int, required=True)
        s.add_argument("--amplicon-max", type=int, required=True, help="longest expected insert AFTER primer removal")
        if name == "validate":
            s.add_argument("--manifest", type=Path, required=True)
            s.add_argument("--metadata", type=Path, required=True)
            s.add_argument("--primer-f", required=True)
            s.add_argument("--primer-r", required=True)
    r = sub.add_parser("retention")
    r.add_argument("stats_tsv", type=Path)
    a = p.parse_args(argv)
    try:
        if a.action == "overlap":
            result = overlap(a.trunc_f, a.trunc_r, a.amplicon_max)
        elif a.action == "validate":
            result = validate(a.manifest, a.metadata, a.primer_f, a.primer_r, a.trunc_f, a.trunc_r, a.amplicon_max)
        else:
            result = retention(a.stats_tsv)
    except (ValueError, OSError, KeyError, EOFError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
