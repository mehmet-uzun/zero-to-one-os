---
name: rnd-grant-workpackages
description: "Structure and audit R&D grant, Technopark, commissioned R&D, TUBITAK, and EU Horizon innovation proposals: technical novelty vs routine engineering, IP1-IPn work packages, person-month (adam-ay) capacity checks, risk/B-plan matrix, and milestone deliverables. Teknokent, Siparis Ar-Ge, TUBITAK, hibe basvurusu ve is paketi."
metadata:
  source: "community:original"
  license: "Apache-2.0"
  upstream: "original"
---

# R&D Grant, Technopark & Work-Package Architecture

Turn a technical R&D concept into a referee-ready innovation dossier with clear scientific/engineering uncertainty, non-overlapping work packages (`IP1..IPn`), realistic person-month (`adam-ay`) allocations, and verifiable technical KPIs.

## When to use

- Preparing a Technopark R&D entry/project dossier, commissioned R&D (`Siparis Ar-Ge`), national grant (`TUBITAK 1501/1507/1707`), or EU Horizon / EIC proposal.
- Reviewing an existing R&D draft to separate genuine technical novelty from routine CRUD/UI software work that referees reject.
- Auditing work-package timelines, researcher FTE allocations, deliverables, and risk/B-plan tables.

## When not to use

- Pure commercial client SOWs without R&D novelty criteria (`effort-scope-estimation`).
- Equity investor pitch decks (`board-investor-pack`).

## Steps

1. **Separate R&D novelty from routine work:** State the exact technical bottleneck, state-of-the-art baseline (with quantified gap), why off-the-shelf integration fails, and the measurable target metric (latency, accuracy, throughput, energy, error rate).
2. **Structure Work Packages (`IP1..IPn` / `WP1..WPn`):** Every work package must have start/end month, owner role, concrete verifiable deliverable, acceptance metric, and a Risk + Plan-B row.
3. **Run the deterministic person-month & timeline validator:**
   ```bash
   python3 scripts/workpackage_person_month_check.py --self-test
   ```
   Verify zero researcher over-allocation (> `1.0` FTE in any month), no timeline gaps, and clear deliverable coverage across all packages.
4. **Audit budget & commercialization alignment:** Tie personnel, equipment, and consultancy costs directly to specific work packages and verify post-project commercialization or commissioning deliverables (see `references/guide.md`).

## Verification

- `python3 scripts/workpackage_person_month_check.py --self-test` exits 0 and target project JSON passes with 0 FTE overload and 0 missing deliverables/B-plans.
- Every novelty claim cites a measurable baseline vs target metric (no unbacked marketing adjectives).
