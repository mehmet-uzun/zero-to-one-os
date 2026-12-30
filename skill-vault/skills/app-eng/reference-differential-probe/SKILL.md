---
name: reference-differential-probe
description: "After a rewrite, port, compat shim or SDK upgrade, run the idioms users write first under the old and new implementation and diff; report silent divergence first. Eski ve yeni uygulamayı karşılaştır, sessiz sapma, uyumluluk probu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Reference differential probe

Find where a new implementation quietly behaves differently from its reference by running the same common code under both and diffing. A wrong answer is worse than a clean error: the caller has no signal to write something else.

## When to use

- A rewrite, language port, compatibility layer, interpreter or runtime subset, driver or SDK major upgrade claims "same behavior as X".
- A change alters a builtin, method, serializer, error type or message that users call directly.
- You need a tracked list of known differences (a divergence log) rather than a pass/fail.

## When not to use

- Pinning the behavior of untested legacy code before a refactor: `characterization-test-engineer` (it records one implementation; this skill compares two).
- Choosing which cases a spec needs: `test-case-design`. Finding untested code: `test-gap-analysis`.
- Behavior-preserving refactor steps: `safe-refactor`. Slow-path comparison with a metric: `measured-optimization`.
- Randomly generated inputs against one target: `fuzzing-harness-design`.

## Requirements

`python3` for `scripts/diff_probe.py`; the reference and the new implementation must both run locally. Free, no network.

## Steps

1. **Scope the change.** Read the diff or the feature list. Name the reference (the old implementation, the spec's canonical runtime, the previous SDK version) and the new one, and the exact commands that run a file under each.
2. **List first-reach idioms.** For each touched feature write what a person or model would try first: the obvious method, the common argument form, the combination with one other common builtin, the usual error case. Include idioms the change does not handle on purpose: gaps live there. Weight by how likely the idiom is, not how interesting.
3. **Write probes.** One small file per idiom, one printed result, deterministic (no clock, random, network, locale, dict-order assumptions, absolute paths). Name them by the idiom (`probe_str_format_width.py`). Print `repr`-style output so type differences show (`1` versus `1.0`, `'a'` versus `a`).
4. **Run both and diff** (arguments, never a shell string):
   `python3 scripts/diff_probe.py --ref "python3 {file}" --new "<new runner> {file}" --probes probes/ --glob "*.py" --log divergences.md`
   Classes: `SILENT-DIVERGENCE` (same exit, different output, or the reference rejects and the new one accepts), `error-differs` (both fail differently: type, message or attributes), `clean-error` (new fails where the reference works), `same`.
5. **Triage in that order.** Silent first; then error type or message differences that callers catch; then clean errors, ranked by how common the idiom is.
6. **Keep one divergence log.** One file, one entry per divergence, written from the user's side: what they try, what the reference does, what the new one does, workaround or "will fix". A divergence is either fixed, or documented in the log in the same change; an undocumented new divergence is a finding. Record only differences, never matches; no migration history.
7. **Fill expectations from the reference, not from the new code.** For fixture-style tests with `expected` files, generate the value by running the reference (`--record` writes `<probe>.expected`), then review it. Never copy the new output into the expectation.
8. **Promote the stable probes** into the project's test suite as equivalence tests, with the known divergences marked as expected failures that name their log entry, so a fix flips them loudly.

## Verification

- Count of probes, how many differ, how many silent: reported as numbers.
- Every non-`same` probe has a log entry or a fix; the script exit code is 1 until each is resolved or logged.
- A deliberately wrong new output was seen to produce `SILENT-DIVERGENCE` (run the script against a stub that prints a different value once).
- Probes are deterministic: two consecutive runs give identical classes.

## Pitfalls

- Probes run code under the reference implementation. Run only your own probes, locally or in a sandbox; never exec untrusted or generated code from outside the project, and never give a probe network or credentials.
- Only exotic corners tested: bias the list to the most common idioms; one probe per rare feature is enough.
- Comparing stdout only misses exit code and error type: the script compares both; keep printing the result, not just "ok".
- Normalize harmless noise (memory addresses, timestamps, trailing whitespace) in the probe itself, not by loosening the comparison.
- The reference can be wrong or version-dependent: pin its version in the log header.
- Fixing the new code to match an accidental reference quirk: confirm the quirk is documented behavior before copying it.

## References

- `scripts/diff_probe.py`: run, classify, write the divergence log (`--log`), JSON (`--json`), record expectations (`--record`).
