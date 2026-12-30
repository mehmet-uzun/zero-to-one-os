# Synthetic data: generation, filtering, distillation

Placeholders: `TEACHER` and `STUDENT`. Paid teacher calls need a cost estimate and approval first; a local open-weights teacher is the free alternative.

## Generation methods (weakest to strongest; each composes with the previous)

1. **Self-instruct**: bootstrap new prompts from a small seed set. Cheapest; diversity plateaus; quality tracks the seeds.
2. **Evol-instruct**: iteratively rewrite prompts to add constraints and depth. Better difficulty coverage; still seed-bound.
3. **Magpie**: extract prompts from the target model's own chat-template prior by sampling at the user-turn position with no seed. Removes seed bias; a workhorse.
4. **Persona-conditioned generation**: condition on sampled personas or roles to widen style and topic coverage.
5. **Rejection sampling or verifier-filtered**: generate several candidates per prompt and keep those a filter, verifier or judge accepts. A completion-side filter that composes with any prompt method.

Targeted, student-aware generation (steer toward the student's current failure modes, which needs an eval signal) layers on top and gives the 1.3 to 2x efficiency; without that signal generation is untargeted.

## Lineage and row targets

- Record the seed row behind every generated row. Seed descendants stay on the same side of the train/eval split ([split-and-audit.md](split-and-audit.md)); a generated twin in eval of a seed in train is leakage.
- Hit a row target only with new, validated generated rows. Duplicating rows or remapping IDs to reach a count is not generation; stop short and report the saved count and the remaining gap instead.
- Generated labels are not ground truth: a generator-written answer is unverified until a verifier or reviewed sample confirms it.

## Filter funnel (cheap stages first)

1. Exact dedup on normalized text (whitespace and case collapsed before hashing).
2. Semantic dedup: drop rows whose nearest kept neighbor has cosine similarity above about 0.92.
3. Length filter: drop too short (degenerate) and too long (rambling).
4. Language-ID filter against the target languages.
5. Score-based cut: keep roughly the top 30 percent by reward model, heuristic or self-consistency.
6. Judge at or above a threshold, on the smallest remaining set (a calibrated judge).

The 10 to 30 percent accept rate is the end-to-end yield of the whole funnel; budget generation volume against it.

## Teacher to student distillation

1. Generate teacher traces (with reasoning where relevant) on the task's prompt distribution.
2. Verify through the funnel; the distilled set is still synthetic, so the 25 percent real floor, dedup and quality stages apply to the final mix.
3. SFT the student with the standard format and template rules. A distillation set is not a special format, it is a provenance label.

Record the teacher identity and generation config (temperature, elicitation template) in the dataset card provenance field.

## Replay-mix construction

Used when a checkpoint forgets general capability (a drift suite fails) and the fix is mixing general-domain rows back in. Five decisions:

1. **Source**: genuinely general-domain for the capability protected. Avoid drawing from the same distribution as the drift suite (it partially measures memorization; if unavoidable, disclose it). Match the source to the forgetting signature found by error analysis (for example chain-of-thought math versus general knowledge) and state the target capability in the card.
2. **Prompt shape**: natural instruction (least targeted), the drift harness's exact phrasing (targets instruction-following forgetting but inflates that benchmark and must be disclosed), or bare input (closest to continued pretraining, weakest for instruction following). Choose by forgetting signature and disclose.
3. **Answer reformatting**: keep source format or reformat toward the target output convention; record the exact transformation or "none".
4. **Validation split**: task-only keeps eval loss comparable across runs that differ only in replay fraction; replay rows in validation give in-loop visibility but break comparability. State which and do not compare eval loss across runs that differ here.
5. **Disjointness**: replay rows must not overlap the drift suite or the golden set: draw from a disjoint source split, then exact-match normalized prompt text against drift items and goldens and drop hits; record the overlap count (expect 0).

When changing the replay fraction between runs, swap rows, do not add: drop target-task rows as replay rows go in so the total stays constant. Adding changes fraction and step count at once and makes attribution impossible. Row count is not token count: hold total training tokens or `max_steps` constant and record packed-token counts per run.

## Synthetic-only datasets and the real floor

For a greenfield task with no real pool, the 25 percent real floor is unmeetable unless something counts as real. Resolution: general-domain replay rows count as real ("not generated for this task from this student"). Build the replay mix per the five decisions and state in the card that this is how the ratio was met.
