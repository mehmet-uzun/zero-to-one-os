# The seven sweeps

Edit through seven sequential passes, each on one dimension. After each sweep, loop back through the earlier ones so a new edit does not break an old fix. Good editing enhances; it does not rewrite. Keep the core message and the author's voice; every edit has a reason.

## Sweep 1: Clarity

Can the reader understand what you are saying?

- Check: confusing structures, unclear pronoun references, jargon or insider language, ambiguous statements, missing context.
- Usual causes: sentences doing too much, abstract instead of concrete, assumed knowledge, the point buried in qualifications.
- Process: score first on English copy (`python3 scripts/readability_scorer.py --file draft.md`) and start from what it flags; read once without correcting and mark problem areas; then propose specific edits; confirm each edit keeps the intent.
- After: the rule of one (one main idea per section) and the you rule (copy speaks to the reader) still hold.

## Sweep 2: Voice and tone

Is the copy consistent in how it sounds?

- Check: shifts between formal and casual, inconsistent personality, jarring mood changes, words that do not match the brand (context file voice summary, voice profile if present).
- Usual causes: starting casual and turning corporate, mixing "we" and "the company", unintended humor in places, random technical language.
- Process: read aloud, mark unexpected shifts, smooth them.
- After: return to clarity.

## Sweep 3: So what

Does every claim answer "why should I care?"

- Check: features without benefits, claims without consequences, statements that do not touch the reader's life, missing "which means..." bridges.
- Example: "Our platform uses AI-powered analytics" (so what?) becomes "Our analytics surface patterns you would miss by hand, so you decide faster."
- Process: ask "so what?" of each claim literally; add the benefit bridge; tie it to a real desire.
- After: voice and tone, then clarity.

## Sweep 4: Prove it

Is every claim supported?

- Check: unsubstantiated claims, missing social proof, "best" or "leading" without evidence.
- Proof types: attributed testimonials with specifics, case references, statistics with sources, third-party validation, guarantees, customer logos (with permission), review scores.
- Usual gaps: "Trusted by thousands" (which thousands?), "industry-leading" (according to whom?), "customers love us" (show them saying it), results without specifics.
- Process: list every claim needing proof; check whether proof exists nearby or in the context file; if not, mark `[PROOF NEEDED: kind]` or soften the claim. **Never supply proof that the user or the context file did not provide.**
- After: so what, voice and tone, clarity.

## Sweep 5: Specificity

Is it concrete enough to be compelling?

- Check: vague verbs ("improve", "enhance", "optimize"), statements that fit anyone, round numbers that feel made up, missing details.

| Vague | Specific shape (fill only with real values) |
|---|---|
| Save time | Save [N] hours every week |
| Many customers | [exact count] teams |
| Fast results | Results in [N] days |
| Improve your workflow | Cut your reporting time in half |
| Great support | Response within [N] hours |

- Process: highlight vague words; ask "can this be more specific?"; add real numbers, timeframes or examples; where the value is unknown write `[NUMBER NEEDED: what]`; cut what cannot be made specific (it is usually filler).
- After: prove it, so what, voice and tone, clarity.

## Sweep 6: Heightened emotion

Does the reader feel something?

- Check: flat informational language, pain mentioned but not felt, aspirations stated but not evoked.
- Dimensions: pain of the current state, frustration with alternatives, fear of missing out, desire for transformation, pride in a smart choice, relief.
- Techniques: paint the before state, sensory language, micro-stories, shared experiences, reflective questions.
- Guard: emotion serves the message; no manipulation, no fake scarcity.
- After: specificity, prove it, so what, voice and tone, clarity.

## Sweep 7: Zero risk

Is every barrier to action removed?

- Check: friction near CTAs, unanswered objections, missing trust signals, unclear next steps, hidden costs.
- Risk reducers: money-back guarantee, free trial, "no credit card required", "cancel anytime", proof near the CTA, what happens next, privacy assurance. Only state the ones that are actually true for the offer.
- Usual problems: commitment asked before trust is earned, objections raised but not answered, fine print that creates doubt, vague "Contact us" instead of a clear step.
- After: a final pass through all six earlier sweeps.

## Common problems and fixes

| Problem | Symptom | Fix |
|---|---|---|
| Wall of features | What it does, never why it matters | "which means..." after each feature |
| Corporate speak | "Leverage synergies to optimize outcomes" | "How would a person say this?" |
| Weak opening | Company history or vague statements first | Lead with the reader's problem or outcome |
| Buried CTA | The ask comes late or unclear | Make it obvious, early, repeated |
| No proof | "Customers love us" | Specific testimonials, numbers, case references (real ones) |
| Generic claims | "We help businesses grow" | Who, how, by how much |
| Mixed audiences | Speaks to everyone, lands with no one | Pick one audience |
| Feature overload | Every capability listed | 3-5 benefits that matter most |

## Quick-pass checks

**Words.** Cut weak intensifiers (very, really, extremely, incredibly), filler (just, actually, basically), "in order to" (use "to"), unnecessary "that", vague nouns (things, stuff). Replace: utilize to use, implement to set up, leverage to use, facilitate to help, innovative to new, robust to strong, seamless to smooth, cutting-edge to new. Watch adverbs, passive voice, nominalizations ("make a decision" to "decide").

**Sentences.** One idea each; vary length; front-load the important part; at most three conjunctions; usually 25 words or fewer.

**Paragraphs.** One topic; 2-4 sentences on the web; strong first sentence; logical flow; white space.

## Working with the author

1. Run a sweep and present findings with the reason for each.
2. Propose specific edits, not only problems.
3. Let the author decide and send the updated copy.
4. Re-check earlier sweeps after each round.
5. Repeat until a full sweep finds no new issue.

Output by request: full review (seven-sweep report with issue, edit and rationale), quick pass (tracked-change style edits), checklist run (pass/fail per section with priority fixes), single sweep (before/after examples), final polish (clean copy plus change summary).

## QA checklist

**Before you start**
- [ ] Goal, audience and desired action are known
- [ ] Read once without editing

**Sweeps**
- [ ] Clarity: every sentence immediately understandable, no unexplained jargon, clear pronouns
- [ ] Voice: consistent formality and personality, reads well aloud
- [ ] So what: every feature tied to a benefit, no impressive-but-empty lines
- [ ] Prove it: claims substantiated, proof specific and attributed, numbers sourced, no unearned superlatives
- [ ] Specificity: concrete words, real numbers and timeframes, filler removed
- [ ] Emotion: pain and aspiration felt, emotion honest
- [ ] Zero risk: objections answered near the CTA, trust signals present, next step clear, risk reversal stated if true

**Final**
- [ ] AI-tell check done (`ai-tells.md`): no contrast reveal, negation list, trailing pile-on, self-answered question or stock phrase left
- [ ] No typos, consistent formatting, links work
- [ ] Core message preserved
- [ ] All `[PROOF NEEDED]` and `[NUMBER NEEDED]` markers resolved or listed for the author
