# Finding Design-Level Simplifications

A simplification removes a maintained obligation: an API, representation, lifecycle state, configuration path, dependency, test or document. Prefer a few well-supported candidates over a count of deletions. A survey is not permission to implement; keep the user's scope.

## Scope

Take the user's named direction. Otherwise use recent history hot spots (files and areas that keep coming up in `git log`); if changes are scattered, widen the net. Read project architecture notes and decision records first; do not propose reversing a recorded constraint unless the user overrides it.

## Questions that find candidates

- Deletion test: does deleting this concentrate complexity, or only relocate it?
- Footgun test: if someone makes the obvious call without knowing the hidden helper, does behavior break?
- Is there a complete effect path from producer to consumer? A field copied everywhere may have no setter, no reader, or only implementations that reject it. Search constructors and discriminant emitters, not only callers.
- Which distinction changes the consumer's action? Several internal states may need one outward status. Keep distinctions that control authorization, durability or ownership.
- Could a smaller explicit behavior remove the subsystem (a fixed interval, a caller-supplied value, a reported failure instead of automatic rollback)? Name the capability given up and the machinery removed.
- Can the consumer read the authoritative value on demand instead of keeping copies, ledgers, invalidation events or caches?
- Is composition being mistaken for policy? Optional presence can express availability without a registry.
- What owns the full maintenance cost (pass-through configuration, duplicate trees, helpers with their own upgrade lifecycle)? Compare the whole removed system with the replacement, including residual glue.

## Prove reachability

Start with `rg`, then read the matches: exact symbols, property reads and writes, discriminants, event and wire strings, config keys, package names, both `.method(` and `method(` forms. Include source trees, apps, scripts, manifests, exports, generated assets and installed-package consumers. Tests and declarations show a contract, not a shipped producer or consumer. Public third-party extension paths can be intentional despite zero in-repo callers.

## Candidate record

For each candidate write: files, owner, effective producer and consumer path, what is removed, what remains, the capability given up, the strongest reason to keep it, and estimated total code before and after. Strength: strong, worth exploring, speculative. Classify as removal of unreachable behavior, a narrower explicit behavior with a stated loss, or a protected obligation (reject). Moving complexity, or "more flexible but more code", does not count.

Default output is markdown cards; an offline HTML report is optional and only on request.

## Applying

- Move the invariant into the seam (see Testability in SKILL.md); rebuild toward the intended end state rather than the smallest diff.
- Delete modes, props, aliases and fallbacks that have no current caller; do not make dead compatibility paths better.
- Gather flag, permission and route gating, and URL state, in one place. Prefer names that describe intent over history.
- Do not invent a generic framework for one feature. Keep the refactor scoped to what makes the final shape coherent.

## Shared-code extraction

- Require at least two verified first-party callers (function and line). Similar names or formatting do not prove equivalent behavior. Generated and third-party copies do not count.
- Reuse an existing helper or dependency before extracting. Compare inputs, outputs, error handling, side effects and runtime boundaries.
- Keep the helper small: name its destination and contract, the callers to migrate, and the adoption order. Avoid option-heavy helpers.
- Account for the whole change: lines removed and added in implementation, and again including tests and integration; moved code counts on both sides. Do not propose an extraction that adds more than it removes.
- Check open work that overlaps before recommending.
- On untrusted repositories, review read-only: do not execute project code, hooks or scripts.

## Replacing infrastructure with a dependency

Accept only for a net reduction: identify the exact code and tests deleted, the transitive and maintenance cost added, and the residual behavior the glue must keep (truncation, cancellation and teardown, configured bounds, platform packaging).

## Proof

A focused test or type/schema assertion showing the obvious call now preserves behavior, a grep showing no caller still uses the old path, and before and after line counts.
