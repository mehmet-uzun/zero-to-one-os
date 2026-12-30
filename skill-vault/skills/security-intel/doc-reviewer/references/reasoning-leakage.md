# Reasoning-transcript leakage

Leakage is prose whose vantage point is the authoring session instead of the repository: it cites artifacts only that session could see, narrates the change instead of the current state, or argues with a reviewer who is no longer there. The fix is never deletion alone when the passage carries a fact: restate each fact so it stands on its own, then delete the transcript around it. A passage with no fact (an audit code, control-flow narration) is deleted outright.

## The one test

For every suspect passage ask: could a reader of the current commit, with no access to any chat transcript, PR thread or uncommitted draft, resolve every reference and verify every claim?

- No: restate the surviving facts from the repository's point of view and delete the rest.
- Yes: it is not leakage, however historical it sounds. On current-state pages (READMEs, docs, API docs) a resolvable change story is still change narration (class 3) and belongs in the changelog, the PR or a decision record.

## Eight classes

| # | Class | Leaked example | Fixed |
|---|---|---|---|
| 1 | Dead session citations: `(decision 7)`, `(audit C2)`, `design §4.7`, `plan §1.4`, phase labels (`T4`, `W3`) | "The registry rejects duplicate names (decision 7: names are flat)." | "The registry rejects duplicate names; names are flat, with no namespacing." If a committed decision record exists, cite it by name and path. |
| 2 | Stack or PR vantage: "this PR adds", "a later PR in this stack", "the previous commit" | "This PR adds cursor pagination to the session list." | "The session list paginates by cursor." Deferred work moves to a `TODO` marker or an issue. |
| 3 | Change narration and version stamps: "used to", "no longer", "the old X", "this cut", "v1", "today", "now" contrasted with the past | "This used to double-encode multibyte labels." | "Without the byte-length guard, multibyte labels double-encode." (present-tense counterfactual) |
| 4 | Review choreography: "rejected in review", "the reviewer confirmed", draft numbers | "Rejected in review: caching the resolved spec." | In a decision record's alternatives section: "Caching the resolved spec: rejected because the spec depends on the per-call working directory." |
| 5 | Reviewer-addressed justification: "the cast is safe, it simply...", "this is correct because..." | "The cast is safe, the SDK simply doesn't declare the optionals." | "The SDK populates every optional field; the declared type is looser than the runtime guarantee." Or delete if the code shows it. |
| 6 | Restatement and derivation transcripts: control-flow narration, test walkthroughs | "First we normalize the label, then truncate it, then wrap it." | Delete; keep only a non-obvious invariant. |
| 7 | Hedges and planning residue: "probably fine for now", "should be enough", deferrals without a marker | "A 64 KiB buffer should be enough for most cases." | "64 KiB holds the largest observed frame (48 KiB); a larger frame fails in `decode`." |
| 8 | Authoring-language slips: untranslated working-language fragments or session separators in otherwise single-language prose | "The renderer runs on the client 端." | "The renderer runs on the client side." |

Correctness claims cite invariants or tests, never people.

## Not leakage (keep)

- **Issue references** (`#1470`, `TODO(name):`, "issue #N owns the follow-up") resolve from any surface, including READMEs.
- **Merged-PR and issue citations inside decision records and postmortems** are evidence there.
- **Suppression justifications** (lint-disable reasons, coverage-ignore reasons, empty-catch explanations) are required prose; fix a false reason, never delete it.
- **Counterfactual-present regression pins:** "without X, Y happens", "a naive X would...".
- **Measured bounds:** "(measured: 512 nests take about 0.15 s)". The word "measured" is load-bearing.
- **Runtime old and new:** "the old connection drains before the new one accepts" names live objects, not repository history.
- **External references that resolve outside the repository by design:** standards sections (an RFC section number), committed docs that own their section numbering, named design frames.
- **Project voice and genre forms:** "we" as project voice, an alternatives-considered section in a decision record.

## Search probes

Probes over-match by design and under-match by nature. Judge every hit semantically, and also read the densest prose in scope (module headers, READMEs, decision records) without a pattern.

Invocation rules:

- Search hidden directories too (`rg --hidden --glob '!.git/**'`); agent and tooling folders often hold the most leakage.
- Put exclusions last so a later include cannot re-admit them: vendored code, `node_modules`, archived records, recorded fixtures and snapshots, and any file that quotes leaked wording on purpose (like this one).
- Natural-language patterns use `-i`; code-token patterns stay case-sensitive.
- Bound complete phrases: `\bthis PR\b` must match "this PR adds" without matching "this project".

```sh
rg -n --hidden '\(decision \d|\(audit [A-Z]\d|design §|plan §|\bW\d\b|\bT\d\b' <scope>
rg -n --hidden -i '\bthis PR\b|\bthis branch\b|\bthis stack\b|\blater PRs?\b|\bprevious commits?\b|\bthis commit\b' <scope>
rg -n --hidden -i '\bused to\b|\bno longer\b|\bpreviously\b|\bthe old\b|\bwas renamed\b|\bwas moved\b' <scope>
rg -n --hidden -i '\bv1\b|this cut|\btoday\b|\bfor now\b|roadmap' <scope>
rg -n --hidden -i 'rejected in review|review round|reviewer|as of v\d' <scope>
rg -n --hidden -i 'probably |should be enough|should suffice|it simply|is safe because' <scope>
rg -n --hidden '§\d' <scope>
```

For working-language slips, search the opposite language's script in otherwise single-language files (for example CJK characters in English Markdown and code comments: `rg -n --hidden '[\p{Han}]' --glob '*.md'`).

### Calibrate before trusting

A zero-hit pattern proves nothing until it matches a known positive; a noisy pattern proves nothing until it rejects a near-miss negative. Before scanning, write one positive and one near-miss line to a scratch file in `$TMPDIR` and run the pattern on it.

### Known false-positive families

- Instrumental "used to": "the key used to sign requests". The temporal form has a past state before it ("colors used to come from...").
- "This PR" in process docs: a PR template or a contributing guide legitimately talks about PRs.
- `v1` as a protocol or path segment (`/v1/chat`).
- `§N` with a committed owner or an external standard.
- Runtime "today": a prompt or test that asks for the current date.
- "Rejected" inside an alternatives-considered section.

## Overcorrection traps

Each of these is a real failure mode of trimming passes. Enumerate a passage's propositions before cutting it.

| Trap | Original | Overcorrected | Right |
|---|---|---|---|
| Obligation flipped into endorsement | "These direct registrations are exceptions pending migration to slots." | "These direct registrations are sanctioned exceptions." | Keep the original. |
| Hypothetical promoted to a shipped feature | "A future IPC-based shell subclasses the executor." | "An IPC-based shell subclasses the executor." | "A hypothetical IPC-based shell (none exists) would subclass the executor." |
| True fact deleted with the narration | "The notice narrates the check order; the notice text is also what the doc typecheck compiles against." | Whole sentence deleted | "The notice text is what the doc typecheck compiles against." Delete clauses, not sentences. |
| Measurement source dropped | "The 4 MiB ceiling is measured: the largest generated module is 3.1 MiB." | "The ceiling is 4 MiB; the largest module is 3.1 MiB." | Keep "measured". |

## Model-visible and generated text

- Text that reaches a model or a user (prompts, tool descriptions, UI strings) is behavior. A prose-only review may flag it but must not propose silent wording changes without the owning test or snapshot; report it as `defer` with the owner.
- Generated catalogs and snapshots are derivatives: point the finding at the source (docstring, schema, generator template), never at the generated file.
