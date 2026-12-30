---
name: research-problem-selection
description: "Choose which research or R&D problem to pursue, sharpen a project pitch, or decide fix, pivot or abandon on a stuck project. Hangi araştırma problemini seçeyim, projem tıkandı, fikir yapmaya değer mi, hangi yönde ilerleyeyim, riskini say."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Research Problem Selection

A structured conversation for the decision that comes before any experiment, dataset pull or analysis: which problem is worth the next months of work. Problem choice dominates outcome more than execution quality; a well-executed answer to a low-value question is still a low-value result. Works for academic, experimental, data-science and software R&D projects alike.

## When to use

- Someone pitches a project idea and wants it sharpened and de-risked before committing time.
- A running project is stuck, blocked or gave an unexpected result, and the choice is fix, pivot or abandon.
- Several research directions compete and one must be chosen, with the reasoning shown.
- A thesis, grant or study proposal needs the underlying idea sharpened first.
- The user wants success and stop criteria, or a decision of what to fix and what to leave flexible.

## When not to use

- Deciding whether a commercial product or feature is worth building (market, willingness to pay, GO/RESHAPE/KILL verdict): use idea-stress-test.
- Designing the study itself once the question is chosen (hypotheses, controls, sample, analysis plan): use experiment-study-design.
- Literature synthesis with no strategy decision attached: use literature-review.
- Pulling records from public indexes or APIs: use open-data-lookup.
- Answering a technical feasibility question with throwaway code: use feasibility-spike.
- A blameless review of a project that already failed: use failure-postmortem.

## Steps

1. **Pick the entry point; do not assume it.** Ask for a one- or two-sentence version, then reflect it back in one short paragraph before asking for detail.
   - Pitch: a new idea, not started. Goal: sharpen it and find its cheapest de-risking step.
   - Troubleshoot: an active project hit a wall. Goal: fix, pivot or abandon.
   - Strategic question: compare options or choose the next direction. Goal: a ranked recommendation with the reasoning.
2. **Collect the specifics for that entry point.** Pitch: what exactly, how it would be done today, why it matters if it works, the builder's own view of the biggest risks. Troubleshoot: the overall goal, exactly what went wrong, fix ideas already in mind. Strategic: current or future project, and the options being weighed.
3. **Ground before judging.** Run a precedent check before saying anything about novelty, standard practice or fundability (see [references/precedent-check.md](references/precedent-check.md)). A zero-hit search is retried with at least one synonym before concluding "unstudied".
4. **Run the module that fits, not the whole framework.**
   - Future-facing (pitch, strategic): [references/idea-evaluation.md](references/idea-evaluation.md): sharpen, count the miracles, define success and stop, fix one parameter and float the rest.
   - Current project (troubleshoot, strategic): [references/stuck-project.md](references/stuck-project.md): map the decision point, fix, pivot or abandon, reframe, invert.
   - Full workup only when the user asks for it: order and audience framing in [references/summary-and-audiences.md](references/summary-and-audiences.md).
5. **Close with a short artifact (1-2 pages), not a proposal.** Pitch: sharpened idea, risk list with the cheapest test per risk, success and stop criteria, the one fixed parameter. Troubleshoot: diagnosis, recommended path with reasoning, at least one workaround, a concrete next action. Strategic: a direct recommendation, the one or two facts that drove it, and what would change it.

## Core principles

- **Risk is a resource.** Zero risk usually means incremental work. The goal is risk that is understood, bounded and worth taking. Count the independent hoped-for outcomes ("miracles"): 0-1 is bounded, 2 needs a checkpoint after the first, 3 or more means narrow the scope to the single riskiest assumption and test it alone first.
- **Define success and stop before starting.** State the result that makes the work worth having done, and the result that means stop. Without both, the project drifts.
- **Fix one thing, float the rest.** Overconstrained plans break on the first surprise; unconstrained plans never converge. Commit to the single most load-bearing parameter and mark the others as deliberately open.
- **Crises are data, not verdicts.** Separate "what broke" from "was the idea wrong". Always produce at least one workaround next to any fix.
- **Evidence, not confidence.** Claims about novelty, fundability or "what everyone does" need a search behind them.
- **Spend time on the problem.** Push back gently when the user wants to jump to methods before the problem is defined.

## Verification

- The entry point was named and the user's idea or problem was reflected back and confirmed.
- Every novelty or standard-practice claim has a recorded search (terms used, source, result); zero-hit results were retried with a synonym.
- The risk list shows the miracle count, the cheapest falsifying test per risk, and what happens to the rest of the project if it fails.
- Success and stop criteria are both written, plus exactly one fixed parameter.
- Numbers (sample sizes, costs, timelines) come from the user or a cited source; none were invented.
- The recommendation says what would change it. Nothing claims the project will work.

## Pitfalls

- Treating a method looking for a question as a project ("I want to apply technique X").
- Stating the idea at the wrong altitude: too abstract to test, or too narrow to matter.
- Borrowed excitement: an idea that is exciting because a paper or talk was, with no line to what this project adds.
- Reading a stall as a referendum on the whole idea instead of naming the one thing that broke.
- Steering toward a forced pivot when the evidence says abandon. Abandon is a legitimate outcome.
- Fixing every parameter, or none.
- Turning the 1-2 page artifact into a full proposal nobody asked for.
- Presenting assumptions as evidence, or smoothing over open risks.

## Requirements

None. Searching is optional: use any web or literature search the session offers (the literature-review and open-data-lookup methods cover systematic and public-index lookups). Without a search tool, label every novelty or fundability statement ASSUMPTION and tell the user which search would settle it.

## References

- [references/idea-evaluation.md](references/idea-evaluation.md): sharpening a new idea, miracle count, success metric, fixed versus floating parameters.
- [references/stuck-project.md](references/stuck-project.md): fix, pivot or abandon, reframing, problem inversion, strategic-question variant.
- [references/precedent-check.md](references/precedent-check.md): precedent and funding-landscape grounding without tool-specific names.
- [references/summary-and-audiences.md](references/summary-and-audiences.md): full-framework order, the one-page summary, emphasis per audience.

## Attribution

The problem-choice-over-execution-quality framing draws on public research-strategy writing, including Fischbach and Walsh, "Problem choice and decision trees in science and engineering," Cell 187 (2024). This skill is an original synthesis, not a reproduction of any single source.
