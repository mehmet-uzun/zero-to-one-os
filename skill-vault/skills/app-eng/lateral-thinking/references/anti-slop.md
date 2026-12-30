# Anti-slop rules

Slop is what a model produces when it averages over its training distribution. Apply these rules to every idea set. The defining property of slop: the idea could have been generated for a different prompt by changing one noun.

## Slop signatures (reject)

- Currently trendy combinations: "AI-powered X", "blockchain Y", "marketplace for Z".
- The four safest domains without a specific friction: productivity, fitness, food, travel.
- Vague abstractions ("a platform that connects people who want X with people who offer X").
- Solutions in search of a problem ("what if we used AR to...").
- Decade-old pitch shapes: two-sided marketplace, subscription box, gig economy, social network for a niche.
- Buzzwords: empowers, seamless, leverage, innovative, cutting-edge, revolutionary, unlock, holistic, ecosystem, journey, game-changing.
- Generic fiction or essay settings ("a small town", "the changing nature of X in the digital age").
- Lists of exactly five equal-length items.
- Marketing tone ("this idea is exciting because"). Describe ideas flat and specific, as an engineer would to a peer.

## Five-test diagnostic

1. Could this have been generated for a different prompt by changing a noun? Slop.
2. Does it name real people, places, materials or mechanisms? If not, slop.
3. Is at least one element surprising enough to require explanation?
4. Can you describe how it feels to use or experience in concrete terms?
5. Would a sharp friend in this domain be embarrassed to pitch it? Slop.

Pass all five, or rewrite. Failing two or more means regenerate.

## Suppression techniques

1. **Refuse the first three ideas** (five on high-slop terrain): generate, discard, regenerate; the first three are the baseline distribution.
2. **Force specificity.** Replace abstractions with proper nouns and mechanisms. Naming a tech stack is not specificity; it fits any product. "Ranks your unread tabs by how far they drifted from anything opened in 30 days" is a mechanism.
3. **Weirdness budget.** At least one element per idea needs explanation, but not everything: weird without a real situation, mechanism or reason to exist is its own failure.
4. **Avoid trending-tech pairs.** If both halves of "X plus Y" were hype topics in the last 18 months, replace one with something obscure or domain-foreign.
5. **Use real nouns.** Cite actual works, places, numbers.
6. **State failure modes.** Ideas without an identified way to fail have usually not been thought through.
7. **Refuse the round number.** Use 3 or 7; never five of identical shape.
8. **Specify medium and material.** "An app" is not a medium; "a 200-line script with a local database and a terminal UI" is.
9. **Mark one grounded idea:** non-obvious but buildable now, with a real first step.

## Self-check before output

- [ ] No buzzwords, no "exciting because" framing
- [ ] Each idea has a proper noun or concrete mechanism, one weird element, a failure mode
- [ ] No two ideas have the same shape; no round-number list
- [ ] Medium and material stated
- [ ] One idea marked grounded
- [ ] Method named (and refused obvious ideas named on slop terrain)

Three or more unchecked: regenerate.

When the user asks for "simple", give a constrained but simple idea (a brilliant idea executed lazily in an afternoon), not slop.
