# Delivery contract

One self-contained folder per source:

```text
<project>-deliverables/
  analysis/        opportunity inventory, ledgers, boundary audits
  longform/  midform/  shortform/  micro/  carousels/   (optional, only produced modules)
  packaging/  written/  distribution/                    (optional)
  delivery-manifest.json
```

Paths inside the folder are relative. For a local source record the absolute read-only path and its SHA-256. The manifest uses `schema_version: 1` and declares `project`, `source` (`path`, `sha256`), `requested_modules`, `opportunity_inventory`, `outputs` and `documents`.

Every rendered video declares: master path, hash, render version (a positive integer), caption state, edit mode, edit record or script, exact-source transcript, boundary audit when cuts were made, post-render join audit, caption and hook-overlay QC, package, media QC. Every carousel declares editable source, slides, hashes, dimensions, contact sheet, copy, caption, sources, alt text and QC.

Validate:

```bash
python3 scripts/validate_delivery.py --root <delivery-folder>
```

The validator checks that referenced paths exist and stay inside the folder, that hashes match, and selected manifest fields. A PASS does not establish playable media, caption quality, editorial approval, rights clearance or publication readiness; keep pending and failed human or agent review gates visible. It does not enforce every field above.

After an external delivery, save a readback beside, never inside, the folder: account, destination, sharing state, observed status, expected and observed counts, basenames, a representative preview. Delivery never authorizes publication. Publishing, scheduling, uploading, changing sharing, spending quota and activating a campaign each need explicit approval and an authoritative readback; track "review candidate", "scheduled", "publishing", "published" only with matching evidence.

Final report contents: scores, mode, opportunity counts, portfolio map, runtimes, packages, sources, outputs, QC results, verified destination, publication status, and a measurement plan (24 hours, 72 hours, 7 days; record missing metrics as null, never zero; compare only similar topics, durations, audiences and post ages; keep organic and paid separate). One post is a lead for the next experiment; promote a rule only after repeated comparable results.

## Learning record per asset

Asset id and hash, source timestamps, format, hook text and treatment, style version, caption, call to action, audience or account, post id, publication time, duration; observations at comparable ages: reach, plays, average watch seconds, starts, completions, shares, saves, qualified responses, source. Store creator preferences separately from performance findings; a clear human preference is not discarded because one unrelated post did better.
