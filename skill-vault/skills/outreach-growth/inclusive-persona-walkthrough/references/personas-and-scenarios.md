# Spectrum checklist, formats and report

## Ability spectrum

| Kind | Examples |
|---|---|
| Permanent | Vision: blind, low vision, colour blind. Hearing: deaf, hard of hearing. Motor: limited fine motor or reach, tremor, paralysis. Cognitive: learning, memory or attention differences. Speech: non-verbal or speech differences |
| Temporary | Broken arm, ear infection, concussion, medication effects, post-surgery |
| Situational | Bright sunlight, noisy place, one hand occupied, driving, multitasking, emotional distress, unfamiliar language, slow connection |

Principle: design for the margins and the centre benefits; design for the centre and the margins are excluded.

## Persona template

```markdown
## <role-based label>
Context: who they are, relationship to the product
Abilities and conditions: permanent, temporary or situational factors
Technology: devices, assistive technology, settings, connection, confidence
Goals:
Frustrations: what usually goes wrong for them in similar products
Environment: where and when, lighting, noise, distractions, time pressure
```

Stories per persona: standard path, assisted path (with the assistive technology), stress path ("under X, I need Y without Z").

## Scenario format

```
SCENARIO: <natural trigger>
TASK: <what they try to accomplish>
PERSONA: <label>, <key ability and setup>
SUCCESS: <what done looks like for this persona>
```

## Step format

```
STEP N: <what the persona does>
USING: touch | keyboard | screen reader | switch | voice | zoom ...
SEES: <what is presented at their zoom, contrast, screen size; or what is announced>
THINKS: <likely thought or feeling>
RESULT: succeeds | succeeds with difficulty | fails | unclear
EVIDENCE: observed | inferred
FINDING: <if not "succeeds": what and why>
WHO IS AFFECTED: <this persona and others with similar needs>
```

## Barrier matrix

```
| Task             | Persona A | Persona B | Persona C |
| Find the item    | difficulty: zoom | ok | fail: target size |
| Continue         | ok | difficulty: jargon | ok |
| Mark complete    | fail: no feedback | ok | difficulty: gesture |
```

Patterns: universal barriers (2+ personas), persona-specific barriers, friction hotspots (several personas struggle even if they finish), emotional patterns (confusion, frustration).

## Report template

```markdown
# Persona walkthrough: <name>
Build tested / personas / tasks. Method: simulation (hypotheses, not user evidence).
## Summary: who can use this, who cannot, the biggest gap
## Scenario results (steps with results and evidence labels)
## Barrier matrix
## Cross-persona patterns
## Findings by severity
- <persona> cannot / struggles with <task> at <step> because <reason> -> <fix>
## Before and after (when re-testing after fixes)
## Not verified: what only real users or assistive technology users can confirm
## Recommendation: ship / fix and re-test / rethink flow for <persona>
```

## Simulation versus real testing

| | Persona walkthrough | Real usability test |
|---|---|---|
| Who | Reviewer simulates each persona | Real people |
| When | After the fix round, before real tests | Before and after release |
| Catches | Predictable barriers, flow breaks, friction | Unexpected behaviour, mental-model mismatch, emotional reactions |
| Misses | True surprises | Little, but slow and costly |

Real-participant outline: 3 to 5 task scenarios with a realistic trigger and a success condition that does not tell the user how; 5 to 8 participants including a screen reader user, a person over 60, a non-native speaker of the interface language and a low-confidence user; think-aloud for new flows. Never help during a task; silence is data.
