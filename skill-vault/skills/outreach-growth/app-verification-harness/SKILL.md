---
name: app-verification-harness
description: "Build and maintain a standing harness that proves a running app works: one control CLI, a user-POV feature map, an evidence ledger, daily delta passes. Uygulamayı gerçek çalışırken doğrula, özellik haritası, kanıt defteri."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# App verification harness

Prove what a user sees in the real, running app, repeatably. Three parts work together: a control CLI that launches and drives an isolated copy of the app, a feature map written from the user's point of view, and an append-only evidence ledger. The harness outlives any single check: it maps a code change to the features it can affect and keeps a record of what was proven and what was not.

## When to use

- A web or desktop app needs a standing way to verify features in the real app, not just CI or a rendered route.
- A change or PR must be mapped to the user-visible features it touches, then driven.
- A daily or weekly pass should check what changed since the last pass and keep the map honest.
- A feature map exists but has drifted from the app, or evidence lives in scattered screenshots.

## When not to use

- One-off exploratory testing of a running web app with no reusable map: use exploratory-qa-auditor (it can take its charters from this harness's map).
- Writing or healing automated browser tests: use e2e-test-authoring and e2e-test-healer.
- Driving a browser ad hoc: use browser-cli-driver.
- Checking a single claim before saying "done": use verification-before-completion.
- Terminal layout checks: use tui-visual-qa.

## Steps

1. **Build the lever first.** One control CLI per app (an existing script is fine) with these verbs, each printing one JSON object and using exit codes 0 ok, 1 action failed, 2 usage, 3 environment: `launch`, `doctor`, `drive` (click, fill, wait, screenshot, snapshot against stable handles), `evidence`, `stop`. Every run gets its own HOME, state directory, port block and session key, so runs never touch a real profile or each other. Details: [references/control-cli.md](references/control-cli.md). Prove one feature end to end (launch, doctor, drive, screenshot, evidence, stop, evidence file still exists) before mapping anything.
2. **Write the feature map.** One file per user-facing job, named `Fnn-slug.md`, stable IDs `Fnn.sub-feature`. Each file: H1, one paragraph, one `Source:` line of implementation paths, then four sections (Sub-features, How to get to it, Driving it, Gotchas). Rules and a template: [references/feature-map.md](references/feature-map.md).
3. **Prove every recipe live**, top to bottom on a fresh run, and record each sub-feature with the ledger. A recipe that was never run is a draft, not an entry.
4. **Verify a change.** Map the changed paths to families, widen shared paths to their consumers, drive every entry point of each affected feature (desktop and phone viewports for UI):
   ```bash
   python3 <skill>/scripts/map_affected.py --map feature-map --base <ref> --shared src/components/ --shared src/api/
   ```
   Output separates families, shared paths, unmapped paths (a map gap: new surface to map) and non-user-facing paths.
5. **Record evidence** with the ledger, never by hand:
   ```bash
   python3 <skill>/scripts/evidence_ledger.py add --ledger run/evidence/ledger.jsonl --feature F14.create \
     --result pass --entry "Settings > Secrets > Add" --expected "form opens" --actual "form opens" \
     --artifact run/evidence/F14.create/form.png --map feature-map
   python3 <skill>/scripts/evidence_ledger.py report --ledger run/evidence/ledger.jsonl --baseline yesterday.jsonl
   ```
   Result is `pass`, `fail`, `blocked` or `not-run`. A blocked row names the missing prerequisite and the route tried. Unreachable is never a pass.
6. **Run the daily delta pass** (static checks, changed families, a smoke row per family, a date-derived rotation) and the weekly full pass: [references/daily-and-weekly-pass.md](references/daily-and-weekly-pass.md).
7. **Triage every finding** into exactly one of: map drift (fix the entry with live evidence), harness gap (the app works but the CLI cannot drive it: extend the CLI, re-drive), product defect (keep the evidence, report it separately, never rewrite the expectation), blocked (name the prerequisite).
8. **Report** with the contract in [references/report.md](references/report.md) and stop the run; check that evidence survived the stop.

## Verification

- `map_affected.py --check --root <repo>` reports zero problems: every `Source:` path exists and IDs are unique.
- Every sub-feature in scope has a ledger row with entry point, expected, actual and an artifact path; blocked rows have notes.
- The control CLI's `doctor` was green before driving, and evidence files exist after `stop`.
- The report lists fail and blocked rows first and states what was not covered.
- Script tests pass: `python3 -m unittest discover -s tests -v` from this folder.

## Pitfalls

- **Arrange, do not fake.** Setting up preconditions (a configured profile, a fixture repo, a dummy secret) is fine and never counts as proof that the UI path works. Never intercept routes or add mock responses to turn a live check green.
- **Driving someone else's run.** With several live runs, name yours explicitly (env var or `--run`); never stop processes by name pattern, only the process group you started.
- **Leaky evidence.** An accessibility snapshot can contain a password's value even when the screenshot shows dots; review every artifact before sharing, mask secret-named fields, keep keys and logs in a private folder.
- **A passing CI is not a verdict.** It is an input.
- **Rewriting the expected result** to bless broken behavior, or an unreachable feature recorded as a pass.
- **Moving the baseline early.** The recorded baseline advances only when every affected family was driven.
- **Model-backed steps.** They cost money; keep prompts small, honor the spend cap, and record them blocked when no key exists rather than mocking.

## Requirements

- Python 3 (standard library) for the two scripts. The control CLI is app-specific: any language; a browser driver (Playwright or similar) for web apps.
- No paid service. Real LLM calls are optional, only for features that need a model, and are bounded by your budget.

## References

- [references/control-cli.md](references/control-cli.md): verbs, isolation, selectors, state control, cleanup safety.
- [references/feature-map.md](references/feature-map.md): inventory, grouping, entry format, ordering rules.
- [references/daily-and-weekly-pass.md](references/daily-and-weekly-pass.md): tiers, baseline, rotation, intent ledger, base-versus-target comparison.
- [references/report.md](references/report.md): run identity, coverage ledger, verdict.
- `scripts/map_affected.py`, `scripts/evidence_ledger.py`, `tests/test_harness_scripts.py`.
