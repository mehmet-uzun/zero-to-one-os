---
name: supply-chain-audit
description: "Dependency, package, lockfile, CI workflow or container image risk: malicious or typosquat packages, version pinning, CVE triage, SBOM, provenance. Türkçe: bağımlılık denetimi, tedarik zinciri, zararlı paket, kilit dosyası, CVE önceliği, CI iş akışı riski."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Supply chain audit

Audit what a project pulls in from outside (dependencies, lockfiles, package sources, CI actions, base images) for supply chain risk, and return findings ranked by real exploitability, each with how to verify it and the exact fix command.

## When to use

- "Audit our dependencies", "are we exposed to this CVE?", "is this package safe?", "check the lockfile".
- Triage of a vulnerability backlog from `npm audit`, `pip-audit`, `osv-scanner`, `trivy` or `grype`: what to fix first and by when.
- Before adding a dependency suggested by an assistant, a tutorial or a pull request (typosquat and hallucinated-name gate).
- A pull request changes `package.json`, `requirements*.txt`, a lockfile, `.github/workflows/` or a `Dockerfile` and needs a supply chain review.
- Checking CI workflows for unpinned actions, broad token permissions, script injection, privileged triggers that run fork code, or AI coding agent steps fed by issue, PR or comment text.
- SBOM and provenance questions: do we produce one, can we answer "are we affected?" quickly.
- Before enabling any third-party item (package, CLI, container image, self-hosted service version, plugin, skill package, MCP server): the five-step install review (pin, review, record the diff, enable in scope, canary) and its row in the user's log ([references/install-review-log.md](references/install-review-log.md)). For plugins, hooks and MCP servers the review step itself is agent-extension-security-audit; the log row stays the same.

## When not to use

- Carrying out a batch of upgrades (inventory of outdated packages, major bumps, migration): dependency-upgrade. This skill decides what must change and why; that method does the upgrade work.
- Writing a new CI workflow or repairing a failing pipeline: ci-pipelines. Writing or slimming a Dockerfile: container-images.
- A credential found in a lockfile, `.npmrc`, CI log or image layer: secrets-management (revoke first).
- Designing controls for an LLM or agent app (allowlists, approvals, runner isolation): llm-app-security; this skill only audits how CI invokes such agents.
- Vulnerabilities in the project's own code: security-scan. Third-party skills, plugins, hooks or MCP servers: agent-extension-security-audit.
- SaaS vendors and suppliers (not code dependencies): vendor-risk-review.

## Requirements

- `python3` (standard library only) for the scripts in `scripts/`. They read files and make no network calls, except `typosquat_screen.py enrich`.
- Optional, free and open source: the ecosystem's own audit tool (`npm audit`, `pip-audit`, `govulncheck`, `cargo audit`/`cargo deny`, `bundle audit`, `composer audit`, `dotnet list package --vulnerable`), multi-ecosystem scanners (`osv-scanner`, `trivy`, `grype`), SBOM generators (`syft`, `cdxgen`), CI analyzers (`actionlint`, `zizmor`). Use whatever is installed; never install a tool by piping a remote script into a shell.
- Optional feeds for prioritization, downloaded by the user: the CISA KEV JSON feed and the FIRST EPSS daily CSV.
- Data egress: several audit tools send package names and versions to public services ([references/ecosystem-commands.md](references/ecosystem-commands.md#data-egress)). If the project has private package or module names, say which tool sends what where and wait for a yes; otherwise prefer local-database scanners (`trivy`, `grype`).

## Steps

1. **Scope and ground rules.** Confirm the target (repo, sub-directory, one PR diff, one package name), which ecosystems, whether CI and images are in scope, and whether dev dependencies count (they do for CI runners and developer machines). Audit from files: never run `npm install`, `pip install` or the project's build to "see what happens", because install scripts execute.
2. **Structural check (offline).** Run the bundled checker from this skill's folder:
   ```bash
   SKILL_DIR=<directory containing this SKILL.md>
   python3 "$SKILL_DIR/scripts/supply_chain_check.py" <path> --format json > "$TMPDIR/sc.json"; echo "exit=$?"
   python3 "$SKILL_DIR/scripts/supply_chain_check.py" <path>          # readable report
   ```
   It inventories manifests, lockfiles, workflows and container files, and flags: missing or git-ignored lockfiles, `*`/`latest`/open ranges, git/URL/file sources without a commit pin, plain http, `--extra-index-url` and non-default registries (dependency confusion), lockfile packages that run install scripts or lack integrity hashes, literal tokens in `.npmrc`, possible typosquats, unpinned actions, default or `write-all` token permissions, untrusted event fields inside `run:`, privileged triggers that check out PR code, `curl | sh`, echoed secrets, base images without digest, unverified remote `ADD`, and no SBOM. Exit 1 means at least one high or critical finding (`--fail-on` changes the threshold).
3. **Known vulnerabilities.** Run the ecosystem audit tools that are available (commands in [references/ecosystem-commands.md](references/ecosystem-commands.md)) and keep their JSON output, for example `pip-audit -r requirements.txt -f json -o "$TMPDIR/pip.json"`, `npm audit --json > "$TMPDIR/npm.json"`, `osv-scanner scan source -r --format json . > "$TMPDIR/osv.json"`. Note which tools you ran and which you could not run; the structural check does not cover CVEs.
4. **Prioritize by exploitation, then reachability.**
   ```bash
   python3 "$SKILL_DIR/scripts/cve_prioritize.py" "$TMPDIR/osv.json" --kev kev.json --epss epss.csv.gz [--reach reach.json]
   ```
   It accepts pip-audit, npm audit, osv-scanner or a normalized list and assigns P1 (48 h) to P5 (90 d): KEV-listed or EPSS > 0.5 with CVSS >= 9 is P1. For every P1-P3 item, check reachability: does the code import or call the vulnerable function or module named in the advisory (`govulncheck` does this for Go)? Record `reachable: false` only with evidence (the search command and its empty result); the script then lowers it to P4 (P3 if in KEV). Rules and evidence standard: [references/prioritization.md](references/prioritization.md).
5. **Suspicious and look-alike packages.** For each `SC-TYPOSQUAT` and `SC-INSTALL-SCRIPTS` finding, and for every new dependency name in the diff or in a suggested list:
   ```bash
   git diff origin/main -- package.json requirements.txt | python3 "$SKILL_DIR/scripts/typosquat_screen.py" screen --ecosystem npm --stdin
   python3 "$SKILL_DIR/scripts/typosquat_screen.py" enrich --ecosystem npm --name <flagged-name>   # online: ask first
   ```
   Judge with the triage signals (age, downloads, install scripts, maintainer, repository link) and, if still unclear, download the tarball and read it without installing. A suggested name that does not exist on the registry is a warning, not something to try. Details and malicious indicators: [references/typosquatting.md](references/typosquatting.md).
6. **CI and images.** Review every `CI-*` and `IMG-*` finding against [references/ci-and-containers.md](references/ci-and-containers.md); run `actionlint` or `zizmor` if installed. Check the manual items the script cannot see: environment protection on deploy jobs, OIDC instead of stored cloud keys, `CODEOWNERS` on workflow files, signature or attestation verification for published images. Read every step that runs an AI coding agent by hand (entry point, payload path, agent tools and token, impact): [references/ci-and-containers.md](references/ci-and-containers.md#ai-coding-agents-in-ci).
7. **SBOM and provenance.** Report whether an SBOM is produced per release and whether builds publish signed provenance. Recommend the smallest step that closes the gap (for example `syft dir:. -o cyclonedx-json` in the release job, `npm audit signatures` after `npm ci`).
8. **Report.** Severity tiers CRITICAL, HIGH, MEDIUM, LOW. Every finding states what was detected (file:line or package@version), why it matters, how to verify it, and the exact remediation command or edit. End with the plan: Fix now (P1 and critical structural findings), Fix this sprint (P2-P3, high), Monitor (P4-P5, medium), Nice to have (low hardening). List what was not checked and why. Template: [references/prioritization.md](references/prioritization.md#report-format).
9. **Fix with approval, then re-scan.** Changing manifests, lockfiles, CI or Dockerfiles is a code change: show the diff and get a yes. Apply in risk order (security patches first; patch, then minor; each major is its own task via dependency-upgrade), regenerate the lockfile with the frozen-install command in CI, run the tests, then re-run steps 2-4. Repeat until nothing at or above the agreed threshold remains, or each remaining item is a recorded exception with owner and expiry.

## Verification

- `supply_chain_check.py <path> --fail-on high` exits 0, or each remaining high or critical finding is listed as an accepted exception with owner and expiry date.
- The native audit re-run after fixes feeds `cve_prioritize.py --fail-on P2`, which exits 0 (no P1 or P2 left), or the exceptions are listed.
- Every unreachable verdict cites a command and its result; no finding was lowered on "probably not used".
- Lockfiles are committed and CI installs with the frozen command (quote the CI line).
- Every reported finding has a verify step and an exact fix; the report names the tools run and the checks skipped.
- Script self-tests pass: `python3 -m unittest discover -s "$SKILL_DIR/tests" -v`.

## Pitfalls

- **Installing to inspect.** `npm install` and `pip install` run third-party code; inspect tarballs and lockfiles instead.
- **CVSS-only ranking.** A KEV-listed medium beats an unreachable critical. Absence from KEV is not safety.
- **Unproven "unreachable".** Without a search result or call-graph output, treat the finding as reachable.
- **Range panic.** `^1.2.3` with a committed lockfile is normal; the risk is no lockfile, `*`/`latest`, or a lockfile that CI ignores (`npm install` instead of `npm ci`).
- **Pinning without updates.** SHA-pinned actions and digest-pinned images rot without a dependency bot; pin and automate updates together.
- **Seed false positives.** The typosquat screen flags look-alikes, not malware; legitimate packages near popular names exist. Verify before replacing anything.
- **Leaking private names.** Online audit tools and `enrich` send names to public services.
- **Silent suppressions.** Ignore lists without owner and expiry hide real risk; every exception expires.
- **Extra indexes.** `--extra-index-url` and unmapped npm scopes let a public package with your private name win.
- **Overrides without tests.** Forcing a transitive version (`overrides`, `resolutions`) can break the parent package at runtime; test, and remove the override when upstream fixes it. In Yarn Berry target only the vulnerable descriptors, one entry per range, not the bare name.

## References

- [references/ecosystem-commands.md](references/ecosystem-commands.md): per-ecosystem frozen installs, audit tools, integrity checks, SBOM and scanner commands, data egress table, license note.
- [references/prioritization.md](references/prioritization.md): KEV, EPSS and CVSS matrix, SLA, reachability evidence, upgrade risk order, exceptions, re-scan loop, report format.
- [references/typosquatting.md](references/typosquatting.md): mutation primitives, pre-install gate for suggested names, triage signals, safe inspection, malicious indicators, what to do after a bad install.
- [references/ci-and-containers.md](references/ci-and-containers.md): GitHub Actions checklist with fixes, untrusted contexts, container image provenance and pinning.
- [references/install-review-log.md](references/install-review-log.md): five-step install gate for third-party items, log columns, removal rows, a template to start the log (profile key `queues.supply_chain_log`).
- `scripts/supply_chain_check.py`: offline structural checker (text or JSON, `--fail-on`, `--corpus`).
- `scripts/cve_prioritize.py`: KEV, EPSS and reachability prioritization of audit output.
- `scripts/typosquat_screen.py`: `screen` and `mutate` offline, `enrich` online.
- `tests/`: unit tests for the three scripts (`python3 -m unittest discover -s tests -v`).
