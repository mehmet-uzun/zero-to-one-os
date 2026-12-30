# Output contract

What each mode returns, how editing passes are counted, and how verification is reported. The report describes the text actually delivered, never a plan or an earlier candidate.

## Editing budget

- At most **two editing passes** per request: the initial edit and, only if review finds another justified in-scope edit, one corrective pass. `--iterate 1` limits the work to the first pass; "iterate", "keep going until it's clean" and `--iterate 2` use the same ceiling and stop early when nothing justified remains. Nothing adds passes beyond two.
- One editing pass is one stage that changes the returned text or the named file. A requested voice, structure or mechanics transformation belongs to that pass. The marks pass planned with the rewrite belongs to the same pass.
- Audits, re-reading, detector runs and preservation checks do not consume a pass. A no-op uses none.
- A corrective edit and a preservation repair share the budget. Once it is spent, report the residual or the verification failure instead of changing the text again. A later repair that restores original wording still keeps the passes actually used.

## Before drafting: the no-op decision

Decide first whether any justified, authorized edit remains after context exceptions. If none remains and no separate transformation was requested, return the source exactly, report **0 editing passes**, and say no justified in-scope edit was found. Do not merge sentences, add contractions or polish wording because it could read more smoothly; an inferred voice or context does not authorize that. If the text stays unchanged because every finding is intentional, protected or source-blocked, list those residuals instead of calling the text clean.

## Rewrite mode (default)

Return, in this order:

1. **Issues found** only when the user asked for a detailed or exhaustive audit: each justified finding quoted, protected and source-blocked findings marked. Never a second copy of the text.
2. **Final rewrite**: the full text, exactly once. Never publish a first-pass draft and then supersede it.
3. **Changes** when a short summary helps: derived from the actual differences between source and final text. A planned edit missing from the final text is not a completed change; do not report a phrase as removed while it is still in an editable span.
4. **Verification** with four items (below).

Before delivery, account for every changed span: it must address a justified finding or belong to an explicitly requested transformation. Check an explicit transformation against the whole editable text (a request for no first person applies to every singular and plural reference, including reasons and uncertainty clauses), not only the opening sentence.

## Detect mode

1. **Issues found**, grouped P0, P1, P2, each with the offending text quoted. Keep Tier 1B clarity edits visually separate from Tier 1A markers and label them as writing suggestions, not evidence about who wrote the text.
2. **Assessment**: for each flag, clear problem or judgment call, and why. Say so plainly if the text is clean.
3. Detector status: whether the detector ran (score, label and issue types when it did) or the audit is model-only. Zero editing passes; no marks pass.

## Edit mode (a named file, changed in place)

- Prose files only. Refuse source code, configuration and generated data, and say why: prose rewrites can corrupt structured content.
- Make minimal, targeted Edit-tool changes to justified, authorized spans. Leave paragraphs with no applicable finding untouched. On a large file, work on the requested section or the narrowest clearly relevant scope; ask only when scope is genuinely ambiguous.
- Keep a before snapshot for verification. Report the file as changed only after a write actually succeeded; if the write failed or was not attempted, say so.
- Return a short report, not the file: **Edits made** (location, before and after, only touched spans) and **Verification** (re-read done, whether another justified in-scope edit remains, what was left alone and why).

## Recreate mode (rebuild from the source's facts)

Use only when the user permits broad restructuring, typically after a structural diagnosis (five or more vocabulary findings across categories, three or more pattern categories, uniform rhythm) on text short enough that surgery costs more than rebuilding.

1. Extract a bare list of the facts, claims, quantities, attributions, conditions and intent in the original. Show it when the user wants to review it.
2. Verify the list against the source: nothing added, nothing dropped.
3. Write fresh under the domain rules from that list only.
4. Compare the new text with the list and the source (validator plus a model-only semantic check). Report any fact that could not be placed.

## Interpret mode

Follow `interpretation.md`. Return what the text shows, what it may suggest, what it cannot establish, which evidence came from executed tooling and which is model-only, and what additional evidence would reduce uncertainty. No rewrite unless the user separately asks for one.

## Embedded use

When another task uses this skill on a pull request, commit message, release note or document it is producing, return only the final text. Run the same contract silently; mention residuals only if they matter to that task.

## Verification block

Four explicit items, every time:

- **Editing passes:** used and limit ("1 of 2").
- **Checks:** which ran and how: deterministic (detector, preservation validator, marks normalizer, style checker) or model-only. Name each unavailable tool ("detector, marks normalizer and preservation validator did not run; assessment is model-only"), including for unchanged text. A check being unnecessary does not mean it ran.
- **Residuals:** findings left in place and why: intentional, protected, source-blocked, out of scope, pass limit reached, or verification failure. Cover the whole supplied text, including protected regions: name the pattern found inside a quotation and why it stayed. Listing protected region types alone is not a residual report. "No editable findings remain" does not mean "no residuals".
- **Stop reason:** no further justified in-scope edit, requested limit reached, or unresolved verification failure. A pass count alone is not a stop reason.

When the validator's mechanical checks pass, report "no mechanical preservation errors found", not "meaning verified". Check facts, added or removed claims, quantities, uncertainty and authorized changes separately and label that check model-only. A difference in a protected span the user specifically asked to edit is reported as requiring scope review, not auto-restored and not called a pass.

## Unattended runs

When the caller says the run is unattended, never stop to ask. A finding that needs a decision (a missing fact, a structural rebuild, a protected span) is left as is and listed on a `Deferred:` line with quoted evidence and "needs human". When the caller declared protected ranges (`file:line` or `file:start-end`, resolved against the text as received), findings inside them go on a `Protected:` line identified by quoted words, never fixed. Silence and a skipped finding are different facts; keep them apart.

```text
Deferred: <section name> - "<quoted evidence>" - needs human | none
Protected: <section name> - "<quoted evidence>" | none
```

## Rendering surfaces

Before delivering to a surface, check how it renders single newlines. For issue and PR bodies, chat and web copy, unwrap hard-wrapped paragraphs only when single newlines stay visible there. Keep intentional breaks in poetry, lists, code and addresses. If the destination is unknown, keep the source layout and say the rendered view was not checked.
