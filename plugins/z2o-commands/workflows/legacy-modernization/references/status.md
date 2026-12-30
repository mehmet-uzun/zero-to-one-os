# Phase: status (and the front door)

Report where the modernization of `<system>` stands in one screen. Inspect only; the one write is refreshing `analysis/<system>/REPORT.html` (`python3 <kit>/scripts/build_report.py <system>`, convenience; if it fails say so in one line). If nothing exists yet, the answer is the front door below.

## Front door (intent capture)

Find where things stand: use the given system, else look at `analysis/` and `legacy/` (one system: use it; several: ask which; none: ask where the code is). If `analysis/<system>/` has files this is a return visit: do status in five lines and end on the exact next step.

Find the code: it is `legacy/<system>` (copy or symlink). If missing ask where it is (this folder, another folder, or a git URL: clone into `legacy/<name>` after they agree). Pick a short name (letters, digits, `-`, `_`). Say in one line what you found (languages and rough size).

Ask two short questions at most (interactive question tool; without it pick defaults and record them as open items; four options per question at most, free text always allowed):
1. What do you want to do with it? Move to a newer version of the same technology; rewrite it in a different technology one piece at a time while the old system keeps running; rebuild from scratch on a new architecture; understand it first (map it and list what it does; also the right choice when unsure: the assessment then recommends one of the other three).
2. What must stay true? Any of: the old system keeps running during the move; behavior must match exactly including known quirks; fix known bugs as we go; a security review comes first.
Then, only for the three build goals, one more: what should it become (target versions, target technology or architecture), tailored to what you found.

Write `analysis/<system>/INTENT.md` once: goal, from and to (or target and vision), what must stay true, today's date, answers word for word. Later phases read it so nobody is asked twice; the brief takes its target from it. Show the road in at most eight lines (preflight, assess, map, rules, review when flagged, brief, then uplift, transform or reimagine, then verify and harden), naming where a person decides; "understand it first" stops after the brief; "security review first" puts harden right after assess. Give the exact first step (phase `preflight` with everything filled in) and ask whether to start it.

## 1: inventory

Check `analysis/<system>/` and `modernized/<system>*/`; one row per stage with presence and modification time:

| Stage | Artifacts |
|---|---|
| intent | `INTENT.md` |
| preflight | `PREFLIGHT.md` (are the five human answers and the check 6 scope finding there?); where `legacy/<system>` points |
| assess | `ASSESSMENT.md`, `ARCHITECTURE.mmd` |
| map | `topology.json`, `*.mmd`, `extract_topology.*` |
| rules | `BUSINESS_RULES.md`, `DATA_OBJECTS.md` |
| review | `RULE_REVIEWS.json`: how many flagged rules a person decided (confirmed, wrong, discuss), how many open |
| brief | `MODERNIZATION_BRIEF.md` (is the approval block signed?) |
| harden | `SECURITY_FINDINGS.md`, `security_remediation.patch` |
| uplift | `DELTA_CATALOG.md`, `BASELINE.md`, `PLAYBOOK.md` (none means the pilot has not happened, so the fan-out must not), `modernized/<system>-uplifted/UPLIFT_NOTES.md` (per unit: builds on target? baseline reproduced?) |
| transform | each `modernized/<system>/<module>/`: tests present? `TRANSFORMATION_NOTES.md` (its completion marker)? |
| reimagine | `modernized/<system>-reimagined/`: per-service acceptance tests and the `CLAUDE.md` handoff (its completion marker) |
| equivalence | `EQUIVALENCE.json`: cases executed, same, differs (any differing or missing case, or zero executed, is a failure) |
| verify | `VERIFICATION.md`: verdict per built module and whether a person signed it. A built module with no `VERIFICATION.md`, or one older than the module's code or tests, is not proven yet |

## 2: stale

Flag any artifact older than one it derives from: the brief older than `ASSESSMENT.md`, `topology.json` or `BUSINESS_RULES.md` (rerun brief); an uplift's brief older than `DELTA_CATALOG.md` or with no catalog (rerun brief); `TRANSFORMATION_NOTES.md` older than `BUSINESS_RULES.md` (list which modules may miss the latest rules).

## 3: secrets hygiene

Does `analysis/.gitignore` exist and cover `SECRETS.local.md` and `*.local.patch` (`git check-ignore`)? If `SECRETS.local.md` exists, confirm it is NOT tracked (`git ls-files --error-unmatch` should fail) and never committed (`git log --all --oneline -- <path>` empty). If either fails say so prominently and recommend rotation and history scrubbing.

## 4: verdict (three lines)

- Where you are: the furthest completed stage and how much it covers ("mapped 100%, 2 of 14 modules transformed, 1 proven").
- What is stale: or "nothing".
- Next step: the single most useful phase with a one-line reason. Order: preflight, assess, map, rules, review (when rules are flagged), brief (needs approval), then the brief's Phase 1 build phase (transform, uplift, reimagine), then verify for what was built, then harden. Never call a built module done until verify says PROVEN and a person has signed it: put verify ahead of building the next module.
