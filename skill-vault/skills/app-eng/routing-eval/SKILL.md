---
name: routing-eval
description: "Measure whether the router picks the right method: write trigger fixtures (positive, adversarial, no-method), run offline top-1/top-3 accuracy, block regressions. Tetik testi, yönlendirme doğruluğu, yanlış skill seçildi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Routing eval

Measure how often the prompt router puts the right method in front of the model, with fixtures you wrote and a script that runs offline. The result is accuracy numbers, a failure inventory, a receipt and a gate: top-3 accuracy of at least 90 percent and no regression against the previous run.

This measures model-facing behavior of the router. It does not audit the catalog for duplicate names or bloat (use routing-collision-audit) and does not judge the quality of a method's content.

## When to use

- The wrong method was suggested, or the right one was not.
- A method, trigger, keyword list, router script or routing file was added or changed, and you need proof nothing regressed.
- Before merging a batch of new methods, or before and after compressing a routing file.
- Building the trigger-test set that a release check requires.

## When not to use

- Looking for colliding names or index gaps: use routing-collision-audit.
- Judging whether a method's instructions are good: use a review or skill-evaluation skill.
- Measuring a model's task quality: this only measures method selection.

## Requirements

`python3` (standard library only) and the router script with its index (`plugins/core/scripts/router.py`, `plugins/core/router/index.json`). The optional model-in-the-loop mode uses only the session's own subagents; no third-party key or paid API is needed.

## Steps

1. **Write fixtures before changing anything.** One JSON line each (`assets/fixtures.example.jsonl` is a template; field details in [references/fixture-format.md](references/fixture-format.md)):
   - Positive: a realistic prompt and the method that should surface.
   - Adversarial negative: broad wording that must not be captured by a neighbouring method. `expected` names the right method, `ambiguous_with` names the confuser. Write these whenever a trigger is widened.
   - No-method: a prompt where nothing should be suggested (concept questions, acknowledgements). `"expected": "none"`.
   Cover every method you touched with at least two positives written in different words than its trigger. Write a separate held-out file before you look at any result; never tune against it.
2. **Run the cheap offline eval** (set `S` to this skill's `scripts/` directory):
   ```bash
   python3 $S/routing_eval.py run --fixtures evals/routing/dev.jsonl --held-out evals/routing/held-out.jsonl \
     --out evals/routing/receipt.json
   ```
   Options: `--gate lenient` (same cluster counts as a hit; default strict, exact name), `--threshold 0.9`, `--max-unneeded 0.2`, `--topk N`, `--baseline <previous receipt>`, `--json`. Exit code 0 means the gate passed, 1 gate failed or regression, 2 usage error.
3. **Read the report.** Strict and lenient top-1 and top-3 (with a 95 percent interval; small sets are noisy), wrong-suggestion rate (top-1 outside the right method), unneeded-suggestion rate (a suggestion where none was needed), and the failure inventory with the raw rank of the expected method. An empty `got` with a raw rank of 1 means the router's gate stayed silent although the method scored first: fix the trigger text or gate, not the fixture.
4. **Fix the cause, not the number.** Typical causes: trigger text lacks the words users type, a keyword is owned by two methods, a widened trigger swallows a neighbour (see the adversarial fixtures), an example list was not added. Edit the method's trigger, keywords or examples, rebuild the index, rerun. Never lower the threshold, skip a fixture, enlarge a budget or re-judge to get a pass.
5. **Regression gate.** Keep the receipt of the last good run and pass it with `--baseline`. A fixture that passed there and fails now is a regression even if the overall rate still clears 90 percent.
6. **Optional model-in-the-loop run**, only after step 2 passes: `routing_eval.py pack --fixtures ... --out pack/` writes, per fixture, exactly the context the router would show. Give `pack/pack.json` and `pack/instructions.txt` to parallel subagents (each sees only the context and the intent), collect `answers.jsonl`, then `routing_eval.py score --fixtures ... --answers answers.jsonl`. Unanswered fixtures count as failures. Repeat three times and report the spread when the result is near the threshold.
7. **Generated positives** (`routing_eval.py gen --root plugins --index plugins/core/router/index.json`) turn each component's declared examples into fixtures with split `generated`. They are smoke tests only: those example texts are already indexed, so they pass almost by construction and are excluded from the gate. The hand-written held-out set stays separate.
8. **Record the receipt** (it carries index, router and fixtures hashes and the date) next to the fixtures, and report revision, counts and what was not run.

## Verification

- `python3 tests/test_routing_eval.py` passes (from this skill's directory); it includes a parity test that compares the eval's selection with the real hook on sample prompts.
- The final run exits 0 with the gate passed, or the report states the failing gate and the open failures; no passing is claimed from an older revision.
- The receipt hashes match the index, router and fixtures used in the final run. A check reused from an earlier run is labeled "reused evidence" with its original date.
- The held-out file was written before the first run and not edited after seeing results.

## Pitfalls

- Tuning fixtures to what the router already returns. Fixtures encode what a user would type and which method should win.
- Testing only positives. A widened trigger shows up as wrong or unneeded suggestions, so keep adversarial and no-method fixtures.
- Reading lenient numbers as success when clusters are large. Strict is the default gate for that reason.
- A passing subset is not acceptance. Run all fixtures, dev and held-out, on the final integrated state.
- Running the expensive model-in-the-loop mode before the free offline one passes.
- Retrying blindly after an unexpected failure. Keep the failure, diagnose it narrowly, then rerun once.
- Mixing in a personal local overlay: the script isolates it by default (`--local-dir` opts in); a receipt made with an overlay is not comparable.

## References

- [references/fixture-format.md](references/fixture-format.md): fixture fields, kinds, writing guidance, receipt fields.
- Support: `scripts/routing_eval.py`, `assets/fixtures.example.jsonl`, `tests/test_routing_eval.py`.
