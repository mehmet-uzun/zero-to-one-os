---
name: lateral-thinking
description: "Generate genuinely different ideas or break through a design wall: I'm stuck, dead end, seems impossible, inspire me, what else, make it weirder, variations. Tasarımda takıldım, başka yol yok, imkansız görünüyor, fikir ver, sıra dışı fikir, varyasyon üret. Not for fixing a failing bug."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Lateral Thinking

Method-driven idea generation with two entry doors. **Wall mode**: something is blocked or "impossible", so classify the wall, attack its assumptions, produce at least 10 angles that differ in kind, triage them, or honestly declare the wall load-bearing. **Generation mode**: the user wants ideas, variations or a way out of a safe idea, so route the situation to one named method instead of producing a generic brainstorm list.

## When to use

- A design, product, plan or approach is blocked and the sentence "that's not possible" or "the only option is" is forming.
- The user asks for ideas, more options, variations, a weirder or less obvious version, or help choosing between idea candidates.
- You (the agent) hit a wall mid-task: an API or tool does not support what you need, or an approach failed twice for design reasons. Run the fast path below before reporting a dead end.

## When not to use

- A failing test, crash or regression with a reproducible error: use systematic debugging, not ideation.
- A decision between already-shaped options that needs a verdict: use a stress-test or decision method.
- A "no" that comes from consent, law or ethics. That is a real no (see Guardrails).
- Pure execution with an obvious path. Do not ideate for the sake of it.

## Mode selection

| Signal in the request | Mode |
|---|---|
| "stuck", "dead end", "impossible", "they said no", "I tried everything", "work around this" | Wall mode |
| "inspire me", "what else", "variations", "make it weirder", "I need an idea for", "help me pick" | Generation mode |
| Both (a blocked goal and a wish for fresh options) | Wall mode first; its angles feed generation mode |

## Wall mode (full workflow)

1. **Capture the wall.** One structured message, no round-trips: the goal (the job it serves, not the blocked step), the wall (what exactly blocks it), attempts so far (ask for the actual list; "everything" is usually 2-3 things), who or what said no (physics, vendor docs, a person, an error message, your own assumption), stakes and deadline.
2. **Classify the wall** and say why:

   | Wall type | What "impossible" actually means | Lead techniques (see [techniques](references/techniques.md)) |
   |---|---|---|
   | Assumption | An inherited belief nobody re-verified | T1 autopsy, T3 first principles |
   | Framing | The goal is stated so that it excludes the answer | T4 altitude shift, T2 inversion, T5 backwards |
   | Gatekeeper | A person or organization said no | T10 interrogate the no, T6 analogy |
   | Tool or tech | "X does not support Y" | T9 SCAMPER, T6 analogy |
   | Resource | Not enough time, money or people | T7 constraint toggling, T8 provocation |
   | Physics or math | Actually impossible (rare) | Honest exit: reroute the goal |

   Two rules: (a) decompile the word "impossible" by restating the wall without it ("expensive", "undocumented", "they refused", "I do not know how"); the restatement usually names the type. (b) Restate the problem at two altitudes, one more abstract (what job does this serve?) and one more concrete (what literally fails, at which step?). If the wall dissolves at one altitude, say so and jump to step 6.
3. **Assumption autopsy (always).** List every assumption embedded in the problem statement, mark each as verified fact (checked recently, by you) or inherited belief, and test the cheap beliefs immediately.
4. **Run 2-3 more techniques** chosen by wall type, 2-3 angles each. Generation rules: at least **10 angles in total before evaluating any**; angles must differ in kind (three flavors of "ask again nicer" is one angle); no feasibility talk, no "but" during generation; wild angles are welcome because they seed viable ones.
5. **Triage every angle** into: *Try now* (feasible with what is in hand, concrete first action), *Needs research* (viable if an unknown checks out), *Wild but worth 30 minutes* (low odds, trivial cost, asymmetric payoff), *Dead* (violates a real constraint; name which).
6. **Commit.** Pick 1-3 angles with a concrete next action each. If two or more viable angles are mutually exclusive, hand the fork to a decision method. If nothing survives and the wall is physics or math class, say so plainly: **"the wall is load-bearing, reroute the goal" is a legitimate, successful output**; describe what the rerouted goal looks like.
7. **Archive (optional).** If the user has an archive directory for this, write one file per wall (wall as stated, wall decompiled, assumptions attacked, techniques run, all angles with triage, committed angle, outcome later). Never write archives inside the skill's own folder; installs and upgrades overwrite it. Skip when the user has no such directory.

Time-box: 20-40 minutes. This is a crowbar, not a seminar. If it does not crack, record what was tried and either schedule a revisit or reroute.

## Agent fast path

For when you hit the wall yourself mid-task. Trigger: a tool or API lacks what you need, an approach failed twice for design reasons, or you notice "unfortunately", "not possible" or "the only option is" forming in your answer. Before reporting a dead end, run inline (the wall is already in your context):

1. Classify the wall in one line.
2. Autopsy: list 3-5 assumptions in your own framing and mark the inherited ones ("this must happen client-side", "the API is the only way in").
3. Run 2 techniques matched to the wall type; at least 5 angles for an inline recovery. If you will report a dead end to the user, the full 10-angle gate applies first.
4. Then either proceed with a viable angle (tell the user which wall you hit and which angle you took), or report the dead end **with the angle inventory attached**: what you tried, what you considered, why each died. Never a naked "that's not supported."

## Generation mode (method routing)

Do the routing before writing any idea. Routing failures produce generic output.

1. **Extract three signals.** Phase: generating, expanding, selecting, unblocking, subverting, refining, synthesizing. Domain: text, object, artifact (software or hardware), system (org, civic), self, research, product. Specificity: none, domain, project, problem.
2. **Apply overrides first.** The user names a method: use it. The user asks which method: offer 2-3 candidates in one line each and ask. Mood words ("weird", "less obvious", "too safe"): use a provocation method regardless of domain. High-slop terrain ("startup ideas", "AI ideas", habit, productivity, wellness, fitness, food or travel apps): force a provocation method and refuse the first **5** ideas instead of 3.
3. **Route by phase, then domain** using the tables in [methods](references/methods.md). Pick the one closest to the user's phrasing; do not pick the most exotic method to look sophisticated. If signals genuinely contradict (for example "weird startup ideas"), stack two methods explicitly and say so. If it is truly ambiguous, ask one clarifying question. If the same question comes back, switch method.
4. **Run the anti-default check.** About to write "Here are 5 ideas:" followed by a bare list? Stop and pick a method. Output that looks like what an unrouted model would write means routing failed; redo it.
5. **Apply the discipline** from [anti-slop](references/anti-slop.md): refuse the first three ideas (five on slop terrain), force specificity (a concrete mechanism, named real things, not a tech-stack list), give every idea its mechanism and its honest failure mode, vary the shape of the ideas, avoid round-number lists.
6. **Output rules for every idea set:** name the method used (on slop terrain also name the obvious ideas you refused); each idea carries a concrete mechanism and an honest failure mode or trade-off; at least one idea is marked **grounded**, meaning buildable now with a real first step, so the set is not weird-but-unusable; one method per response unless asked; when the user picks an idea, stop generating and build or develop it.

### Optional pressure tests on the leading idea

Use these on the one or two ideas that survive, not on the whole pile:

- **Inversion check:** "what would I do to guarantee this fails?" List the answers and check which ones the idea already does.
- **Forced analogy:** name one structure from an unrelated domain that solves the same shape of problem and say what maps and what does not.
- **Second-order effects:** what does this make more or less likely at 6 months, 2 years, 10 years? Attach a confidence (high, medium, low) to each important claim and say what would change it.

### Keeping claims honest

Label each statement as one of: idea, assumption, prediction, evidence found, decision. Do not present an idea as a finding. When several people or agents ideate, generate independently and silently first, then share, so the first speaker does not anchor the rest. If a choice among candidates is needed, define criteria and weights before scoring, show how sensitive the ranking is to the weights, leave the final choice to the user, and let any ethical or safety concern override a high score. Ideation never validates anything; it produces candidates for testing.

## Verification

- Wall mode: the output contains the classification, the assumption autopsy with verified/inherited marks, at least 10 angles different in kind, a triage for each, and either 1-3 committed angles with concrete next actions or an explicit load-bearing verdict.
- Generation mode: the method is named, no bare numbered list was emitted, every idea has mechanism plus failure mode, one idea is marked grounded, and generation stopped once the user chose.
- Dead-end reports from the fast path always include the tried-angles inventory.

## Pitfalls

- **Costume angles:** ten angles that are three ideas reworded fail the gate; count kinds.
- **Premature feasibility:** "that won't work because" during generation kills the wild angle that would have seeded the viable one.
- **Technique tourism:** three techniques run hard beat ten run softly.
- **Skipping the restatement:** techniques applied to a badly stated problem give well-organized answers to the wrong question.
- **Method stacking to compensate for a bad pick:** two wrong methods do not make one right one.
- **Generating when the user asked for direction or has already chosen:** stop and develop.

## Guardrails

- A no rooted in consent, law or ethics is a real no. This skill routes around technical and imagination walls, not people's boundaries. If someone understood the ask and meant the refusal, look for a different door they would happily open (T10), never push the closed one.
- Honest exit beats forced positivity: declaring a wall load-bearing after a real attempt is a win.
- Do not fabricate evidence, quotes or opinions of real people to make an idea look supported.

## References

- [Technique inventory (T1-T10, wall-type triage, worked examples)](references/techniques.md)
- [Method router and generic methods: SCAMPER, first principles, analogy and blending, inversion and pre-mortem, contradiction resolution, jobs to be done, leverage points, clustering, provocation, random stimulus, volume generation](references/methods.md)
- [Anti-slop rules and self-check](references/anti-slop.md)

## Requirements

None. Web or document search is optional for "needs research" angles.
