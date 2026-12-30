# Scientific register and prose review

This file is the single source for scientific register rules. The
`ai-writing-pattern-editor` skill loads it when the text it edits is a manuscript,
abstract, grant narrative, cover letter, or reviewer response. Register edits never
change scientific meaning, numbers, hedges that encode real uncertainty, or evidence
markers.

## Register rules

1. **Domain terms are legitimate.** "Weighted interval score", "intention-to-treat",
   "posterior predictive check" are precise language, not jargon. Keep them and define
   them once.
2. **Business jargon and AI vocabulary are not.** Remove "leverage", "landscape",
   "ecosystem", "paradigm shift", "delve", "tapestry", "nuanced", "robust" (unless it is
   a defined statistical property), "groundbreaking", "pivotal", "seamless".
3. **Use "we" for your own work.** "We fitted", "we excluded". Passive voice is fine where
   the venue convention requires it or the actor does not matter; do not use it to hide
   who made a decision.
4. **Cite specific works instead of crowds.** Not "researchers have shown" or "it has long
   been recognized that", but the claim with its evidence marker. If you cannot name the
   source, you do not have one: insert `[CITATION NEEDED]`.
5. **No distant narrator, no blog voice.** State the claim, then the evidence. Skip
   "In this section, we will explore" and "Let's break this down".
6. **Specific, never invented.** Replace vague declaratives ("the implications are
   significant") with the specific implication. Specifics come only from the evidence and
   consistency registries. If the specific number, population, or mechanism is not
   recorded, write `[[TODO: ...]]`; never supply a plausible value.
7. **Hedge exactly as much as the evidence warrants.** Delete stacked or reflexive hedges
   ("may potentially suggest"). Keep hedges that encode real uncertainty, exploratory
   status, or design limits. Do not remove a hedge to make a result sound stronger.
8. **Name the contribution precisely.** Neither inflate ("we revolutionize") nor
   undersell. Use the verb that matches what was done: "we modified", "we propose",
   "we prove".
9. **One term per concept** through the whole document, including figures and tables.

## Sentence-level clarity (reader-expectation principles)

| Principle | Rule | Example |
|---|---|---|
| Subject-verb proximity | Keep subject and verb close | "The model, which was trained on ..., achieves" becomes "The model achieves ... after training on ..." |
| Stress position | Put the new, important information at the end | "When we added attention, accuracy rose to [N012]." |
| Topic position | Put context first | "Given these constraints, we propose ..." |
| Old before new | Link back, then introduce | Start a sentence with what the previous one established |
| One unit, one function | One point per paragraph | Split multi-point paragraphs |
| Action in the verb | Verbs, not nominalizations | "We performed an analysis of" becomes "We analyzed" |
| Context before new | Explain before showing an equation or figure | Say what to look for before the reader looks |

Micro-level habits:

- Replace a bare "this" with "this result", "this estimate".
- Put the verb early in the sentence.
- Unfold awkward possessives: "X's Y" becomes "the Y of X" when it reads better.
- Delete filler: "actually", "a bit", "very", "really", "basically", "quite",
  "essentially".
- Prefer the precise metric to a vague noun: "accuracy" or "latency", not "performance".
- State assumptions formally before theorems; pair formal statements with intuition.

## AI-pattern tells in scientific prose

Remove on sight:

- Throat-clearing and filler transitions: "It's worth noting that", "Importantly,".
- "Despite these challenges, this work contributes ..." formulas.
- Superficial participle tails: "..., highlighting the importance of ...",
  "..., underscoring the need for ...".
- "Serves as" dodges: say what the thing does.
- Invented concept labels: "what we call the calibration paradox".
- Grandiose stakes: "In today's rapidly evolving ...", "far-reaching implications".
- Listicles in prose: "The first limitation ... The second limitation ...". Weave related
  limitations together and say why each matters.
- Anaphora: five sentences starting "We will ..." in a grant narrative. Collapse them into
  sentences that name the aims, data, and deliverables.
- Formatting tells: bold-first bullets, unicode arrows, em dashes, "In conclusion".

## Before and after (no new facts added)

Before:

> It's worth noting that these findings have important implications for how we navigate
> the challenges of model ensembling. Despite these challenges, this work contributes
> meaningfully to the growing body of literature, highlighting the need for continued
> evaluation.

After:

> If individual model rankings are unstable across regions and seasons, weighting models
> by past performance may not improve on equal weights [claim:C014] [evidence:E031].

The rewrite states the implication the authors' own results support. It adds no number
and no source that was not already in the registries.

Before:

> It was observed that performance degraded at longer horizons. Uncertainty naturally
> increased as the window expanded.

After:

> We observed that performance degraded at longer horizons; each added week of lead
> time increased the mean error by [[TODO: N021 value and unit]] [claim:C015]
> [evidence:E032].

The actor is named. The missing number stays a visible gap instead of a guess.

## Review score

When asked to review prose quality, rate each dimension from 1 to 10 and report the
total:

| Dimension | Question |
|---|---|
| Directness | Does it state findings, or announce them? |
| Rhythm | Is sentence length varied, or metronomic? |
| Trust | Does it respect the reader and back claims with evidence markers? |
| Authenticity | Does it read like these authors on this study, or like any paper? |
| Density | Is anything cuttable without losing meaning? |

Below 35/50: revise and re-score. The score is a prose aid only; it never certifies
scientific quality or submission readiness.

## Quick checks before delivering prose

- Filler adverbs or "-ly" intensifiers: cut.
- Passive voice that hides a decision: name the actor.
- "Not X, it's Y" contrasts: state Y.
- Self-posed rhetorical question answered immediately: make it a statement.
- Three sentences of the same length in a row: vary one.
- Vague declarative: name the specific implication, or mark the gap.
- Unattributed crowd claim: cite or mark `[CITATION NEEDED]`.
- Same metaphor used more than twice: cut repeats.
- Em dash: replace with a comma, colon, period, or parentheses.
