# Output templates

Two choices shape the output: the **source type** decides the skeleton of the reading, the **reading purpose** decides how the result is packaged. Pick one of each; do not stack every template.

## By source type

| Source | Skeleton |
|---|---|
| Academic paper | Introduction (problem, why it matters), Methods (data, approach), Results (key numbers and patterns), Analysis (meaning, comparison to prior work), Discussion (implications, limitations, future work) |
| Article, essay, opinion piece | Claim (what the author argues), Evidence (data, examples, sources offered), Implication (what follows for the reader) |
| Report, white paper | Executive summary (2-3 sentences), Scope, Key data, Methodology (how data was gathered, sample), Recommendations, Relevance to the user's context |
| Documentation, manual | Purpose, prerequisites, key procedures, constraints and caveats, where each topic lives (section index) |
| Book | Chapter map (see book mode in the skill), then thesis map |

Quality signals to note per type: peer review and disclosed conflicts (papers); named author, linked sources, publication date, sponsored-content disclosure (articles); methodology disclosure and sample composition, or a "report" that is really marketing (reports).

## By reading purpose

Ask once: "What will you use this reading for?" Default: understanding (deep mode output).

**Problem-solving**

```markdown
## Applicable methods
<2-3 methods from the source, each with location>
## Application to your problem
Problem: <user's issue>. Relevant insights: <from the ledger>.
Steps: 1. ... 2. ... 3. ...
Success measure: <how to tell it worked>
## Failure modes (inversion)
- <how this would fail> → prevent by <...>
```

**Learning**

```markdown
## Core concepts
1. <concept>: <definition as the author uses it> + <example>
## Mechanism in one paragraph
## Connections to what you already know
## Check questions
1. <understanding>  2. <application>  3. <evaluation>
```
Follow with teach-back mode when the user wants retention.

**Writing reference**

```markdown
## Arguments and evidence (with locations)
| Claim | Evidence | Location | Confidence label |
## Quotable passages
"<exact quote>" (<location>). Context: <what surrounds it>.
## Strengths to cite / limitations for balance
## What the source does not address
```

**Decision support**

```markdown
## Options the source presents
## Evaluation
- Evidence for each option (ledger rows)
- Risks (inversion: what must go wrong for this to fail?)
- Assumptions that would flip the choice
## Scenarios: best case / worst case / most likely
## What the source cannot tell you
```

## Thinking frameworks by depth

Use them as lenses, not checklists. Apply only what the depth and purpose need.

| Depth | Add |
|---|---|
| quick | SCQA structure, 5W2H completeness scan |
| deep | Reasoning tests (skill step 7), inversion |
| critique or decision | Inversion plus the reasoning-checks library |

**SCQA**: Situation (agreed background facts), Complication (the change or problem; look for "but", "however", "the problem is"), Question (what the text is really answering), Answer (its main conclusion). Useful to state the structure of an article in four lines and to see whether the answer actually addresses the complication.

**5W2H completeness scan**: What, Why, Who (audience, stakeholders, author and possible bias), When, Where (scope, setting), How (method, steps), How much (cost, size, metrics). Report as well covered / partly covered / missing, and name the 1-2 gaps that matter most for the user's purpose.

**Inversion**:
- Goal inversion: what behaviour would guarantee the recommended outcome fails?
- Assumption inversion: if core assumption A were false, how does the conclusion change?
- Causality inversion: for the promised result, which conditions must hold, and does the text mention them all? Unmentioned necessary conditions are the important finding.
