---
name: llm-capability-map
description: "Map a repository's LLM surface into source-anchored capability cards (purpose, prompts, tools with side effects, constraints, anchors) and derive a starter eval matrix. LLM yetenek envanteri, capability kartı, eval cold start, ajan yüzeyi haritası."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# LLM capability map

Turn a repository's LLM-facing code into a small set of capability cards: one card per purpose a user would name, ship or fail as a unit, every claim pinned to a source span, checked mechanically against the code, then reduced to a starter eval matrix.

## When to use

- You inherit or audit an LLM app, agent or multi-agent repo and need an inventory of what its AI actually does: prompts, tools, modes, output contracts.
- You must start evals or monitoring for an app that has none and want to know what to grade per capability.
- Before an LLM-specific review, cost analysis or red-team: the card is the shared description everyone reads.
- You want deterministic evidence that a model-written inventory is not invented (anchors exist, spans exist, tree unchanged).

## When not to use

- A general architecture survey of a large codebase (modules, data stores, entry points, C4 docs): `codebase-topology-map`.
- Querying who calls what, or building a code graph: `code-knowledge-graph`.
- Judging whether the LLM app is correct or safe to ship: `llm-app-reviewer` (it can consume these cards).
- Building the full eval harness (golden set, graders, calibrated judge, baseline): `llm-eval-harness`; this skill only seeds it.
- Repos with no LLM calls: report an empty capabilities list with one line of why and stop.

## Steps

1. **Scope and disclosure.** The work is local and read-only on the repo. The cards hold prompt text and tool schemas; if you will paste them into a third-party service, say so first and get the owner's go-ahead. Do not upload the repository.
2. **Freeze the tree.** `python3 scripts/capmap.py begin --root <repo>` records a fingerprint of tracked and untracked source (generated card files and `.capmap/` excluded). Keep source unchanged until verification; if `check` later reports a change, restart.
3. **Get the ground truth inventory.** `python3 scripts/capmap.py chassis --root <repo>` prints every function qualname from the AST. Copy anchors from it verbatim. For non-Python code build the equivalent list with the language's own tooling and keep the same rule: anchors are copied, never composed.
4. **Find the surface.** From the product entry (CLI command, HTTP handler, job, the class a user starts) walk to the harness that serves it. Grep for provider SDK imports and client calls, prompt literals and templates, tool or function-calling registries, agent and graph definitions, retrieval calls. Existing cards or a previous map are bind targets: reuse exact names and ids when the purpose matches.
5. **Decide capabilities** with these rules (examples in `references/card-schema.md`):
   - Definition: one purpose the user would name, ship or fail as a unit, with its own prompt identity and harness. One function that calls a model is not automatically a capability; neither is a shared transport or client.
   - Merge: one driver or state machine, one product entry, sequential stages consuming each other's artifacts, or a shared run object means one capability with several `modes`. Roles inside one orchestration (crew, graph of workers, supervisor with specialists) are modes of one capability unless each role is also its own product entry.
   - Split: only when product entries and terminals are independent and no harness path joins them except a shared utility.
   - Exclude: single-shot internal helpers (judges, rubric or schema compilers, rewriters, recommenders) go under `llm_utilities` with `called_by`; deterministic helpers are not listed.
   - When unsure whether it is one or two, report one: splitting later is cheap, a phantom node misrepresents the product.
   - Each capability gets a distinct `source_path` plus `entrypoint_fn`; never the shared pipeline kickoff.
6. **Write one card per capability, one at a time.** Create the file with `repo_summary`, `llm_utilities` and an empty `capabilities` array, then add capabilities in separate edits, keeping JSON valid after each. Start from `templates/capability-card.template.json`; field semantics are in `references/card-schema.md`. The essentials:
   - `task`, `modality`, `domain`, `input_schema`, `output_fields`, `expected_output` (what a good output row looks like, grounded in the code, plus quality signals).
   - `tool_spec` per tool: purpose, args, returns, `integration`, `cluster`, provenance, and `side_effect` of `read`, `write`, `external` or `none` (the trust signal: external includes any network or paid call).
   - `success_criteria`, `failure_modes`, `vocabulary`.
   - Prompts: literal in source means a `system_prompt_span` and no retyped text; built by code means the assembled text reconstructed with `{placeholders}`; never a span aimed at a `def` or `class`.
   - `output_schema`, `constraints` (type `tool_discipline`, `budget`, `ordering` or `output_format`, machine-checkable `params`) and `tool_protocol` only when the code declares them; empty otherwise. Each entry needs provenance.
   - `trajectory_map` entries with a claim class: `code_path` (control flow decides), `declared_task` (the architecture names the unit; quote it), `decision_surface` (a model decides at runtime; record only the decision point and never enumerate imagined intents). An entry whose interior is a free tool loop is `decision_surface` even when its trigger has a name. Anything that is not a real branch, a real name or a quoted declaration is fabrication: leave it out.
   - `anchors` and per-entry ordered anchor lists, copied from the inventory.
7. **Verify mechanically.** `python3 scripts/capmap.py verify capability-cards.json --root <repo> --receipt --stamp capability-cards.stamped.json`. It reports spans outside files, prompt spans on a def or class, anchors not in the AST, trajectory entries not reachable from their entry anchor, bad `side_effect` values, an invalid eval matrix, duplicate entrypoints, orphan `called_by`, and a changed working tree. Fix every ERROR in the card (not in the checker). Fabricated anchors are dropped in the stamped copy and entries that fail reachability are kept with `verified: false`; read the WARNs.
8. **Seed the eval matrix** per capability from its own card, following `references/eval-seed.md`: at most five metrics, exactly one bespoke judge with a complete self-contained rubric lifted from `success_criteria` and `failure_modes`, the rest from metrics your eval library already provides; trajectory-scope metrics only for tool-using capabilities; reference-needing metrics only when production data plausibly carries a reference. Fewer is better. The matrix states intent; it does not run anything.
9. **Hand off.** Give the verified cards to `llm-eval-harness` (error analysis and golden set per capability), `llm-app-reviewer` (scope per capability) and the owner. Report the number of cards, unverified entries, and anything you could not anchor.

## Verification

- `python3 scripts/capmap.py --selftest` passes (inventory, fingerprint, span and anchor checks).
- `verify` exits 0 with `--receipt`: no ERROR, tree unchanged since `begin`.
- Spot check three claims per card by opening the cited span; each must say what the card says.
- Every capability has a non-empty eval matrix with exactly one custom judge and at most five metrics.
- No prompt text is retyped when a literal span exists.

## Pitfalls

- Counting capabilities by number of model calls. Count purposes.
- Splitting a crew's roles into sibling capabilities, or promoting a rubric compiler to a capability.
- Spans that are approximate: wrong line numbers read as invented provenance and get discarded downstream.
- Reading a model's confident description as evidence. Only spans, anchors and quotes are evidence.
- Cards read from the repo enter your model context and any service you send them to; prompts and tool schemas can contain business logic or secrets. Redact before sharing, and never run a vendor's sync or upload step against a private repo without the owner's approval.
- Static name-based reachability over-approximates: it never drops a real path but can keep a fabricated one that reuses a real function name. Spot check.
- Do not guess ids or identifiers that a platform should assign.

## References

- `references/card-schema.md`: card fields, merge and split examples, trajectory claim classes, prompt capture.
- `references/eval-seed.md`: starter eval matrix rules, metric selection heuristics, cold-start threshold.
- `scripts/capmap.py`: fingerprint, AST inventory and card verifier (Python repos, stdlib only).
- `templates/capability-card.template.json`: starting card.
