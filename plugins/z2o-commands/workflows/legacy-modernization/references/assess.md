# Phase: assess

Assess `legacy/<system>` so an engineering lead can take a fact-grounded brief into a budget meeting. Arguments: `<system> [--show-secrets]` (flags after the name) or `--portfolio <parent-dir>`. Print where `legacy/<system>` points first; if it does not exist, stop (create it with `--source` in preflight). Run subagents in the foreground.

## Single-system mode

**Step 1, inventory.** `scc legacy/<system>` and `scc --by-file -s complexity legacy/<system> | head -25`. Use scc's COCOMO figure only as a relative scale index; ignore its schedule and dollar lines (they project human-team timelines and cost, invalid for agentic work). Without `scc`: `cloc`, then compute the index yourself (`2.94 x KSLOC^1.10`); without that, `find` + `wc -l` by extension and rank complexity by decision keywords (`IF`/`EVALUATE`/`PERFORM` for COBOL, `if`/`for`/`while`/`case`/`catch` for C-family). Say which tool you used.

**Step 2, technology fingerprint** with file evidence: languages, frameworks, runtime versions; build system and manifest locations; data stores (schemas, copybooks, DDL, ORM configs); integration points (queues, APIs, batch interfaces, screen maps); test presence and rough coverage signal.

**Step 3, deep analysis: three subagents in parallel** (roles in `roles.md`):
1. legacy-analyst: "Build a structural map of legacy/<system>: the 5 to 12 major functional domains (optional subsystems under one umbrella), which files belong to each, how they depend on each other (control flow and shared data). Return a markdown table and a Mermaid `graph TD` of the domains clustered with `subgraph`, at most ~40 edges. Cite repo-relative paths. Flag dangling references."
2. legacy-analyst: "Identify technical debt: dead code, deprecated APIs, duplication, god objects, missing error handling, hardcoded config. Top 10 by remediation value, each with file:line. Mask credential values."
3. security-auditor: "Scan for injection, auth weaknesses, hardcoded secrets, vulnerable dependencies, missing input validation. CWE-tagged table with file:line and severity. Mask every credential (file:line plus a 2 to 4 character preview)."

**Step 4, production runtime overlay (optional).** If telemetry exists (APM connection, batch logs, runtime exports the user supplies): p50, p95, p99 for the key jobs or routes, tag each domain with wall-clock cost and p99/p50 variance, call out the highest-variance domain as the operational risk, include a small Runtime Profile table. If none exists, say so and move on.

**Step 5, documentation gaps.** Compare what the code does with what README, docs and comments say: top 5 behaviors or subsystems a new engineer would need explained.

**Step 6, write the assessment.** Secrets first: the assessment is shared and committed, so credential values never appear. If credentials were found: ensure `analysis/.gitignore` has `SECRETS.local.md` and `*.local.patch`; in git verify `git check-ignore -q analysis/<system>/SECRETS.local.md` before writing any finding; under no git, refuse `--show-secrets` and write to `~/.modernize/<system>/`. `SECRETS.local.md` lists per credential a masked preview, `file:line`, type, what it grants, production or test guess, rotation advice; only with `--show-secrets` add a raw-value column in that file alone. Masking applies to every section whichever agent produced it. Security Findings points to "Credential inventory in SECRETS.local.md (gitignored; not for sharing)".

`analysis/<system>/ASSESSMENT.md` sections: Executive Summary (3 to 4 sentences: what it is, how big, how risky, headline recommendation); System Inventory; Architecture at a Glance (domain table); Production Runtime Profile (or "no telemetry available"); Technical Debt (top 10); Security Findings (CWE table); Documentation Gaps (top 5); Relative Scale (index and KSLOC for ranking; state it is not a timeline or cost; print no person-months, schedule, cost or date); Recommended Modernization Pattern: one of Rehost, Replatform, Refactor, Rearchitect, Rebuild, Replace, with a paragraph of rationale and the route: newer version of the same technology (or its platform) means phase `uplift`; rewrite in another technology piece by piece means `transform`; rebuild on a new architecture means `reimagine`. Rehost and Replace change no code, so no build phase applies; say what the analysis is still good for. Also write `ARCHITECTURE.mmd` (the domain diagram).

**Step 7, finish.** Refresh the report: `python3 <kit>/scripts/build_report.py <system>` (convenience; if it fails say so in one line and carry on). Next step: phase `map`.

## Portfolio mode (`--portfolio <parent-dir>`)

Sweep every immediate subdirectory for a steering committee heat-map. List the subdirectories yourself (`ls -d <parent-dir>/*/ | xargs -n1 basename`; workflows have no filesystem access), state the count (30 systems means 30 agents), then call the workflow with `phase: "portfolio"`:

```
Workflow({ name: "legacy-modernization", args: { phase: "portfolio", parentDir: "<parent-dir>", systems: ["<sub1>", "<sub2>"] } })
```

Each agent returns one metrics row (SLOC, dominant language, file count, complexity measured one way for every system, dependency freshness, documentation coverage, risk notes); the workflow computes the index `2.94 x KSLOC^1.10` in code. Resume a dead sweep with `resumeFromRunId`. Write `analysis/portfolio.html` (one row per system; columns System, Lang, KSLOC, Files, Complexity per KSLOC, Most complex file, Dep freshness, Doc coverage %, Complexity index, Risk; index and Risk cells graded green to red; a 2 to 3 sentence recommendation of which system goes first and why). Label the index column "index", never print person-months, dates or durations. Mark unmeasured systems as unmeasured.
