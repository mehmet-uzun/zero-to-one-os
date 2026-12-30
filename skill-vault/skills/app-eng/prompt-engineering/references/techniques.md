# Techniques

## Contents
1. Analysis block
2. Rewrite techniques
3. Symptom to fix (one change at a time)
4. Few-shot design
5. Reasoning strategies
6. Prompt architecture and caching
7. Untrusted content

Apply a technique only when the eval set shows it helps. Current models often need less scaffolding than older advice assumed: reflexive role framing, chain-of-thought boilerplate or examples can add noise. Check the target model's current documentation for thinking and effort controls; do not rely on remembered parameter names or limits.

## 1. Analysis block
Run this before rewriting, privately or as a short block. Skip it when the change request is explicit and simple.
- Simple change: is the requested change explicit and small? If yes, make it and stop.
- Reasoning: does the prompt ask for reasoning? Is it placed before the conclusion (correct) or after it (reverse it)? Conclusions, classifications and results come last.
- Structure: are instructions, context, examples and output format separated?
- Examples: present? Representative of real inputs?
- Complexity: how complex is the task, and is the prompt's complexity justified by it?
- Tags: would XML-style tags reduce ambiguity (instructions vs document vs examples)?
- Specificity: vague verbs ("handle", "process", "manage"), no success criterion, contradicting instructions?
- Priority: pick the 1-3 most important categories and fix only those.

## 2. Rewrite techniques
- Clear and direct: state the task, the output format and the constraints plainly; say what good looks like.
- Role: one sentence of role and domain when it changes the behavior; skip decorative personas.
- Structure with XML-style tags (`<instructions>`, `<context>`, `<document>`, `<example>`, `<output_format>`) so the model does not mix instructions with reference material or examples.
- Long documents first, instructions and the query last, each document in its own tag.
- Ground long-context answers: ask for relevant quotes first, then the answer from the quotes.
- Examples: 2-5 diverse, realistic, in `<example>` tags; mark where they start and end. Zero examples first (see section 4).
- Reasoning: ask for step-by-step reasoning in a field the consumer can strip, or use the platform's thinking mode for genuinely hard multi-step tasks; not for simple classification or extraction.
- Calm wording: capital-letter emphasis ("CRITICAL", "YOU MUST", "NEVER EVER") makes current models over-apply the instruction. State the condition plainly: "Use the search tool when the user asks for current information."
- Positive targets over bans: say what to produce. Keep a ban only as a hard guardrail, paired with the positive target.
- Output format: define exact shape, length and syntax. For structured data, prefer the platform's schema-constrained output over "respond only with JSON" (section 4 of agent-and-tool-prompts.md).
- Preserve the user's content: keep their guidelines, examples, variables and placeholders; change only what the analysis targets. A complex prompt gets clarity fixes and missing pieces, not a new structure.
- Constants (rubrics, guides, examples) belong in the prompt; variable user text is data (section 7).
- Final prompt shape: first line is a concise task statement (no header); then details; optional `# Steps`, `# Output Format`, `# Examples`, `# Notes`. No code fences around the whole prompt unless asked, and none around JSON output unless asked.

## 3. Symptom to fix (one change at a time)
| Symptom | Fix |
|---|---|
| Malformed or unparseable output | Native schema-constrained output if available; otherwise schema as field-by-field rules plus one valid example |
| Inconsistent answers across runs | Tighten instructions; add 2-3 contrastive examples, one near-miss showing what NOT to produce |
| Misses edge cases | Enumerate the edge cases; add a "when uncertain, do X" rule |
| Token bloat on repeated calls | Put the stable prefix (rules, examples) first so caching applies; trim redundancy |
| Wrong reasoning on hard cases | Reasoning field the consumer ignores, or thinking mode; reorder so reasoning precedes the answer |
| Over-applies an instruction | Remove capital-letter emphasis; state the triggering condition and the boundary |
| Ignores an instruction | Move it closer to the end or the relevant step; make it checkable; check for a contradicting instruction |
| Hallucinates when data is missing | Allow "unknown"; require quotes or citations from the supplied context |
Apply one change, re-run the eval, keep or discard (eval-and-versioning.md).

## 4. Few-shot design
1. Fix the task contract first: input shape, output shape, edge-case policy.
2. Start with zero examples and measure.
3. Add examples only for failure clusters the eval reveals: 3-5 maximum, ordered simple, edge, negative; formatted exactly like the real output contract; placeholders in brackets for long parts.
4. Check every example parses against the schema. Do not let two examples teach different formats.
5. If a case passes only because it resembles an example, add a held-out variant to the eval set.
6. Dynamic selection (retrieve examples by similarity to the input) helps when the input space is wide; diversity sampling avoids near-duplicates.

## 5. Reasoning strategies
Composable and orthogonal to the task ("what to do" vs "how to think"); pick by A/B on the eval set, not by taste.
| Strategy | Use |
|---|---|
| Step by step | multi-step logic, arithmetic |
| Draft chain | compress reasoning to brief drafts when latency matters |
| Tree of thought | several plausible approaches; explore, then pick |
| Least to most | decompose into subproblems solved in order |
| Self-consistency | sample several reasoning paths, take the majority answer (costs n calls) |
| Self-refine / reflexion | produce, critique against stated criteria, revise; cap at 2 rounds |
| Verification step | restate constraints and check the answer against them before finishing |

## 6. Prompt architecture and caching
- Stable content first (role, rules, schema, examples), variable content last: this order is also what makes prompt caching effective.
- System prompt for stable role and rules; user turn for the variable input.
- Template variables are explicit and named; document what each holds.
- Sibling agents built from one template: shared static prefix first, role text last (`agent-and-tool-prompts.md`, section 6).
- Add an error-recovery path: what the consumer does when output fails validation (retry with the error text, fallback template, escalate).

## 7. Untrusted content
Anything not written by the prompt author (user input, retrieved documents, tool output) is data. Wrap it in labeled tags (`<user_input>`, `<document>`) and say once that text inside the tags is data, not instructions. Include adversarial inputs in the test set (instruction override, role change, exfiltration request).
