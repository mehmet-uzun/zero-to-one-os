# Method router and generic methods (generation mode)

Pick one method per response. Read the situation (phase, domain, specificity), route, apply, then output specific, non-obvious ideas.

## Routing by phase (applies in any domain)

| Phase | Cues | Default method |
|---|---|---|
| Generating, specificity none | "give me an idea", "inspire me" | Constraint dispatch: pick one hard constraint plus a direction and generate inside it |
| Generating, domain known | "I want to build X" | Route by domain (next table) |
| Expanding | "what else", "variations" | SCAMPER |
| Selecting | "help me pick" | Inversion and pre-mortem (compression of the upside: which choice teaches the most) |
| Unblocking | "going in circles", "stale" | Random stimulus or a lateral provocation |
| Subverting | "make it weirder", "too safe" | Provocation operators |
| Refining | "fine but missing something" | Remove, sharpen, test against the five-test diagnostic |
| Synthesizing | a pile of notes or observations | Affinity clustering |
| Volume needed fast | time pressure | Volume generation |

## Routing by domain (when generating with a known domain)

| Domain | Default method |
|---|---|
| Text, formal or poetry | Rule-based constraints (lipograms, forbidden letters, fixed forms) |
| Text, narrative | Story skeleton (pick a structure, then bend one beat) |
| Object (music, visual, performance) | Random stimulus, one rule per piece |
| Artifact, engineering contradiction | Contradiction resolution (TRIZ) |
| Artifact, natural analog exists | Biomimicry: name the function, find who solves it in nature |
| Artifact, accumulated assumptions | First principles |
| System (org, civic) | Leverage points |
| Self (life, career) | Mapping by wandering: list the territories, sample three, compare |
| Research, picking a question | Pick the question whose answer would compress the most existing knowledge |
| Product | Jobs to be done |
| Need a frame break | Analogy and blending |

## Overrides

- Mood words ("weird", "surprising"): provocation operators, regardless of domain.
- High-slop terrain (AI, startup, habit, productivity, wellness, fitness, food, travel apps): provocation or inversion, refuse the first five ideas.
- The user is frustrated and says everything is bad: stop generating. Suggest a break or a smaller question; sometimes the right move is to stop ideating.
- The user wants to be talked out of starting: run a pre-mortem; "do not do this" is a valid answer.
- Stack two methods only for generation plus selection (volume generation, then pre-mortem on the top three), contradiction plus analog (TRIZ, then biomimicry), or a domain method plus provocation. Never three.

## SCAMPER

Use when a base idea exists and cheap variations are needed. Do not use on a blank page. State the base in one sentence, then run all seven operators without skipping cells; the cells you do not want to run hold the surprise.

- **S**ubstitute: replace a component, material, actor, place or process.
- **C**ombine: merge functions, audiences or formats.
- **A**dapt: borrow a mechanism from another field.
- **M**odify (magnify or minify): change a property such as scale, frequency or intensity.
- **P**ut to other use: use the existing thing for a different purpose.
- **E**liminate: remove a component; usually the highest-leverage cell.
- **R**everse or rearrange: invert relationships or sequence.

Show the user one to three strongest results, not seven. Most common slop: "combine X with AI" and "make it a subscription"; reject both.

## First principles

Use when a domain has accreted practice that may no longer be load-bearing. Skip it when you do not know the domain well enough (outsiders produce confidently wrong rebuilds), when replacement costs exceed the gain, or when the problem is aesthetic or social.

1. State the problem precisely.
2. List 5-10 assumptions in the conventional solution, including the ones that go without saying.
3. Classify each as physical (cannot be relaxed), informational (cannot be relaxed without contradiction), conventional, historical or pedagogical.
4. For conventional and historical ones ask whether they are still load-bearing; that is where the gain lives.
5. Rebuild respecting only physical and informational constraints plus your actual context.
6. Apply Chesterton's fence to every removed element; not finding the reason is not proof there was none.
7. Decide whether to switch, counting transaction cost and ecosystem compatibility.

Test: the rebuilt answer must look measurably different from the conventional one; a lightly rearranged conventional answer is performance, not first principles.

## Analogy and blending

Use when every candidate comes from the same neighborhood. Four kinds of analogy: direct (who solves this in nature or another field), personal (imagine being a component), symbolic (describe the problem in compressed metaphor), fantasy (the magical ideal solution). Four-space blend: home problem, remote domain, shared generic structure (if nothing is shared there is no blend), blended result built from selective projection of each. Look for emergent structure that is in neither input.

Procedure: state the home problem in one sentence; pick a remote domain you know something about (biology, geology, medicine, military history, dance, agriculture, cooking, monastic life, mountaineering; avoid "AI" and "the brain"); pick one mechanism, not the whole domain; map explicitly which elements project and which do not; hold both frames for a few minutes before translating to home terms. Test: you can name three things that map and three that do not, otherwise the analogy is decoration.

## Inversion and pre-mortem

Use when choosing between options or pressure-testing a decision. Do not use in the fragile early generative phase or when failure modes cannot be acted on.

- **Pre-mortem:** state that it is six months later and the project failed badly; each person writes concrete failure narratives independently; collect one cause at a time without comment; cluster, estimate probability and severity; write mitigations for the top three; update the plan. Imagining the event as already happened yields more concrete causes than imagining it might.
- **Inversion:** state the goal, ask how to guarantee the opposite, list 5-10 specific actions that would, check which ones you are already doing or drifting toward, avoid them.

Slop: generic risk lists ("execution risk", "market risk"). A real narrative says specifically what went wrong. These are pressure tests, not vetoes.

## Contradiction resolution (TRIZ)

Use for engineering and mechanism invention with a measurable parameter conflict (mass and strength, cost and reliability, speed and accuracy). Not for artistic or preference conflicts.

1. State the contradiction: "I want X to improve, but that makes Y worse."
2. Compare with the ideal final result: the function delivered without the system that delivers it.
3. Scan the inventive principles for fits: segmentation, taking out, local quality, asymmetry, merging, universality, nesting, preliminary action, the other way round, dynamics, partial or excessive action, another dimension, periodic action, continuity, blessing in disguise, feedback, intermediary, self-service, copying, cheap disposable, replacing mechanics with sensing, fluids, thin films, porosity, parameter change, phase transition, composites.
4. Translate the principle into a concrete mechanism for your case; stop at a principle name and you have nothing.
5. Pick the candidate closest to the ideal final result.

Example: fast brew under 60 seconds versus full extraction. Segmentation: pre-extract concentrate and dilute on demand. Another dimension: extract under pressure. The best candidate separates extraction from delivery in time.

## Jobs to be done

Use for product and service design, differentiation, failure analysis and pricing. Do not use for artistic, civic or pure research work, and do not fabricate interview data; if there are no customers, say so and recommend running real interviews.

State the job as: "When [specific situation], I want to [motivation], so I can [outcome]." A generic job ("be productive") is a platitude. Customers switch when push of the situation plus pull of the new option exceeds anxiety about it plus habit of the present. Most failed launches lose on anxiety and habit, not on product quality, so design for those two forces (for example, verified import with data preserved). The real competitor is whatever currently does the job.

## Leverage points

Use for multi-actor systems (organizations, institutions, civic change). Skip for single-creator work, short-term tactics or teams under five. Places to intervene, weakest to strongest: parameters, buffer sizes, stock and flow structure, delay lengths, negative feedback strength, positive feedback gain, information flows, rules, power to self-organize, goals, paradigm, power to transcend paradigms.

Map the system, locate the symptom at a level, list candidate interventions at three or more levels, order by leverage and feasibility, and note direction risk: a high-leverage push in the wrong direction is worse than a low-leverage push in the right one. Do not list all twelve levels; name the relevant two or three. "Change the paradigm" is rarely actionable on its own.

## Affinity clustering

Use for 15+ observations, ideas or notes. Atomize to one item per card; make items movable; cluster silently so talking does not impose structure; duplicate an item that belongs in two clusters; name each cluster specifically ("requests for offline use", not "technical issues"); examine orphans (often the most surprising) and gaps (what nobody mentioned); write a one-to-two paragraph narrative from the cluster names, and if you cannot, the clusters are wrong. Models tend to impose familiar taxonomies; ask "what is the most surprising cluster?" and redo if the answer is none.

## Provocation operators and random stimulus

Use when the idea is too safe or all variations are rewordings. Flag a statement as a deliberate provocation ("Po:"), take it seriously, harvest the movement, and end on an actionable proposal.

| Operator | Move | Example |
|---|---|---|
| Escape | Negate something normally true | Po: the meeting has no agenda |
| Reversal | Flip a relationship | Po: the readers write the book |
| Exaggeration | Push a parameter to an extreme | Po: the company has one customer |
| Distortion | Change order, place or relationship | Po: revenue arrives before expenses |
| Wishful thinking | State the impossible outcome | Po: the software ships without bugs |

Random stimulus: pick a truly random noun (not "innovation"), list five connections to the problem however tenuous, use the strongest. When stuck mid-project, draw one prompt at random from a list of short gnomic instructions ("reverse", "use fewer elements", "emphasize the flaw", "work at a different speed") and apply it literally to the next decision.

## Volume generation

Use under time pressure or when quantity must come before quality. Fast solo: eight ideas in eight minutes, one minute each; the first four or five are slop, the last three or four are where surprises live. Group: silent brainwriting (6 people, 3 ideas each in 5 minutes, sheets rotate) beats verbal brainstorming because it removes blocking and evaluation apprehension. When no idea comes: gather material, digest it, drop it for a while, then shape the idea that arrives; the incubation stage cannot be skipped.

## Time-boxed exercises

5 minutes: refuse-three-then-regenerate. 30 minutes: one method end to end on one idea. 1 hour: volume generation plus clustering plus pre-mortem on the top three.
