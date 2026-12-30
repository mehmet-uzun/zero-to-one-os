---
name: threat-model
description: "Explicit request for a threat model of a repo or design: STRIDE, attack trees, trust boundaries, assets, entry points, abuse cases, prioritized mitigations. Türkçe: tehdit modeli çıkar, güven sınırları, saldırı ağacı, kötüye kullanım senaryoları."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Threat model

Produce a threat model that is specific to one repository, path or design, where every architectural claim is anchored to evidence, assumptions are confirmed with the user before the model is final, and every high-priority threat ends in a mitigation someone can implement and track.

## When to use

- The user asks to threat model a codebase, a service, a sub-path or a written design (RFC, architecture doc, diagram).
- They want trust boundaries, assets, entry points, abuse paths or attack trees mapped before building, before a security review, or before an audit.
- A security scan needs focus: the model's focus paths become the scope of the `security-scan` workflow.

## When not to use

| The user wants | Use instead |
|---|---|
| Concrete vulnerabilities found and verified in code (repo, branch, PR, commit) | `security-scan` workflow |
| Secure-by-default rules while writing code, or one snippet judged | `secure-coding` |
| Server-side authentication or authorization designed and implemented | `backend-access-control` |
| Dependency, lockfile, CI or container image supply-chain risk | `supply-chain-audit` |
| A leaked secret, rotation, `.env` handling | `secrets-management` |
| Controls for an LLM, RAG or agent application | `llm-app-security` (model the system here first, then design controls there) |
| Testing a running application with written authorization | `authorized-dynamic-testing` |
| A third-party skill, plugin, hook or MCP server checked before install | `agent-extension-security-audit` |
| General architecture design or critique with no security focus | `system-design`, `architecture-critic` |

If a request spans lanes ("secure this new architecture"), build the threat model here first: its prioritized threats tell you which sibling to load next. Do not load several security skills speculatively.

## Inputs

Collect what you can, infer the rest and mark it as an assumption:

- Repository root and in-scope paths; explicit out-of-scope items.
- Intended usage and users; deployment model; internet exposure; authentication and authorization expectations; data sensitivity; multi-tenancy.
- Any existing architecture summary, design document or earlier threat model (update it rather than starting over).

## Steps

1. **Discover the repository with evidence.** Identify languages, frameworks, how the system runs (server, CLI, library, worker, daemon), entry points and build artifacts. Search for the surfaces and controls in [references/discovery-checklist.md](references/discovery-checklist.md). Separate runtime behaviour from CI, build and dev tooling, and from tests and examples. Every claim about a component, flow or control needs an evidence anchor: a repo path plus a symbol, config key or short quoted snippet. Do not invent components, data stores, endpoints or controls. Never output secrets; name their location only. For a large or unfamiliar system, first build a bottom-up ledger of invariants, assumptions, trust boundaries, data ownership, state transitions and reasoning hazards for the critical functions ([references/context-and-accepted-risks.md](references/context-and-accepted-risks.md#1-bottom-up-context-ledger-before-stride)) and use it as input to the next steps.

2. **Model the system.** List the primary components (runtime first, then the build and CI pieces that matter). Write data flows and trust boundaries as arrow bullets (`Internet -> API server`). For each boundary record: data types crossing it, channel or protocol, security guarantees (authentication, origin checks, encryption, rate limits) and the validation or schema enforcement applied. Draw one compact Mermaid flowchart following the rules in [references/stride-and-attack-trees.md](references/stride-and-attack-trees.md#mermaid-rules).

3. **Name assets and security objectives.** Table: asset, why it matters, objective (C, I, A). Pick only categories that apply from [references/assets-and-controls.md](references/assets-and-controls.md).

4. **Define the attacker model.** Capabilities: realistic attackers given exposure and usage. Non-capabilities: what attackers cannot plausibly do, written down to avoid inflated severity. Classify inputs as attacker-controlled, operator-controlled or developer-controlled; a threat that needs attacker control that real usage does not give is downgraded, and you say so.

5. **Enumerate threats with STRIDE per element, then turn them into abuse paths.** For each DFD element apply the STRIDE categories that fit its type (matrix and per-category questions in [references/stride-and-attack-trees.md](references/stride-and-attack-trees.md#stride-per-element)). Do not skip a category for an element without a reason. Then write 5 to 10 abuse paths: attacker goal, numbered steps, impact. Prefer multi-step paths tied to an entry point, a boundary and an asset over single-line generic threats. Keep the list small and high quality.

6. **Build attack trees for the top one to three attacker goals.** Root = goal; OR nodes (any child suffices) and AND nodes (all children needed); leaves are atomic steps with cost, skill, time and detection risk. Compute the cheapest and easiest path (OR takes the minimum child, AND sums cost and takes the maximum difficulty) and the critical nodes that sit on the most paths: those are where one mitigation blocks the most attacks. Method and worked example: [references/stride-and-attack-trees.md](references/stride-and-attack-trees.md#attack-trees).

7. **Prioritize.** For each threat give likelihood and impact (low, medium, high), each with a one to two sentence justification, then priority from the matrix below, adjusted for existing controls that you found evidence for. State which assumptions most change the ranking. Write a criticality calibration for this repo: what counts as critical, high, medium and low here, with two or three tailored examples each.

   | Likelihood \ Impact | low | medium | high |
   |---|---|---|---|
   | low | low | low | medium |
   | medium | low | medium | high |
   | high | medium | high | critical |

   Illustrative anchors: high or critical for pre-auth code execution, authentication bypass, cross-tenant access, sensitive data exfiltration, key or token theft, model or config integrity compromise, sandbox escape; medium for targeted denial of service of a critical component, partial data exposure, rate-limit bypass with measurable impact, log poisoning that hides attacks; low for low-sensitivity leaks, noisy denial of service with an easy fix, threats needing unlikely preconditions.

7b. **Separate accepted risks from threats.** Behaviour that is intended, documented and gated by an administrator permission goes into an accepted-risks register (`AR-xx`) with its reason, who can trigger it, residual impact, operator mitigation, review trigger and a named owner; anything an unprivileged attacker can reach stays a threat. Dangerous capabilities get their own permission, independent of generic edit or manage rights. See [references/context-and-accepted-risks.md](references/context-and-accepted-risks.md#2-accepted-risks-and-non-issues-register).

8. **Check assumptions with the user before finalizing (required gate).** List the 3 to 6 assumptions that most affect scope or ranking and ask 1 to 3 targeted questions (owner and environment, scale and users, deployment model, authentication and authorization, internet exposure, data sensitivity, multi-tenancy). Wait for the answer. If the user cannot answer, proceed, mark the dependent conclusions as conditional, and say which assumptions remain.

9. **Mitigate and make it trackable.** For every high and critical threat: existing mitigations with evidence anchors, gaps, recommended mitigations tied to a concrete location (component, boundary or entry point) and control type (authorization check, input validation, schema enforcement, sandboxing, rate limit, secrets isolation, audit logging), and detection ideas (logs, metrics, alerts). Prefer specific implementation hints ("enforce the upload schema at the gateway before the parser") over generic advice ("validate inputs"); phrasing patterns are in [references/assets-and-controls.md](references/assets-and-controls.md#mitigation-phrasing). Turn each recommended mitigation into a security requirement (`SR-01`, ...) linked to its threat IDs, with an owner and a status, so it can be followed to implementation. Record the residual risk that remains after the mitigation.

10. **List focus paths.** 2 to 30 repo-relative files or directories that merit manual review or a scoped `security-scan`, each with a one-sentence reason and the threat IDs it relates to.

11. **Quality check, then write the file.** Confirm the checks under Verification, then write `<repo-or-dir-name>-threat-model.md` (basename of the repo root, or of the in-scope directory) using [references/output-template.md](references/output-template.md). Report the file path and the top three risks to the user.

## Output contract

Sections in this order (full template with table columns in [references/output-template.md](references/output-template.md)):

1. Executive summary: one paragraph on the top risk themes and highest-risk areas.
2. Scope and assumptions: in-scope paths, out-of-scope items, assumptions, open questions that would change the ranking.
3. System model: components; data flows and trust boundaries; one Mermaid diagram.
4. Assets and security objectives (table).
5. Attacker model: capabilities and non-capabilities.
6. Entry points and attack surfaces (table with evidence).
7. Top abuse paths (5 to 10, numbered steps).
8. Attack trees for the top goals (Mermaid plus cheapest path and critical nodes).
9. Threat table: stable IDs `TM-001`, `TM-002`, ...; priority one of critical, high, medium, low.
10. Criticality calibration for this repo.
11. Security requirements and mitigation tracking (`SR-xx`, owner, status, residual risk).
12. Accepted risks and non-issues (when any; `AR-xx`).
13. Focus paths for security review.
14. Quality check.

## Verification

The model is done only when all of these hold; write the checklist into the file:

- Every discovered entry point appears in the entry-point table and in at least one threat or a stated non-threat.
- Every trust boundary is represented in at least one threat.
- Every DFD element had each applicable STRIDE category considered.
- Every architectural claim has an evidence anchor; nothing is described that the repo does not show.
- Runtime, CI or build, and test or example code are separated.
- The assumption check-in happened, and the answers (or the explicit non-answer) are reflected.
- Every high and critical threat has a mitigation tied to a location, a security requirement with an owner, and a residual-risk note.
- Every accepted risk has an owner, a reason, the permission that gates it and a review trigger; none is reachable by an unprivileged attacker.
- The Mermaid diagrams follow the conservative rules and contain no paths, URLs or secrets.

## Pitfalls

- A generic checklist ("use HTTPS, add MFA") instead of threats specific to this system: anchor each threat to an entry point, boundary and asset.
- Inflating severity by assuming attacker control the real usage does not give; write the non-capabilities down.
- Treating CI scripts, examples or tests as production attack surface, or the reverse.
- Finalizing before the assumption check-in; the ranking usually depends on deployment facts only the user knows.
- Long lists of low-value threats. Fewer, concrete, prioritized threats are more useful.
- Mitigations with no location or owner never get implemented; trace each to a requirement.
- Filing intended, admin-gated behaviour as a vulnerability again and again, or the reverse: hiding an attacker-reachable flaw in the accepted-risks list.
- A threat model is a living document: update it when the architecture changes, and re-run it before major releases.

## References

- [references/output-template.md](references/output-template.md): the report template and table columns.
- [references/discovery-checklist.md](references/discovery-checklist.md): what to search for during repository discovery, adapted per project type.
- [references/stride-and-attack-trees.md](references/stride-and-attack-trees.md): STRIDE questions and per-element and per-interaction matrices, attack tree method and path math, Mermaid rules.
- [references/assets-and-controls.md](references/assets-and-controls.md): asset and control categories and mitigation phrasing patterns.
- [references/context-and-accepted-risks.md](references/context-and-accepted-risks.md): bottom-up invariant and assumption ledger, accepted-risks register.
