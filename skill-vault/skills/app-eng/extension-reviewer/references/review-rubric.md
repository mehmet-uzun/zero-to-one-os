# Review rubric and output

## Evidence rule

Every finding rated below the best outcome cites evidence: file and line, a grep result, or a quoted sentence. A finding without evidence is dropped. Never accept the author's claim that something works; check it. Before recommending a fix for a scanner finding, verify it against the code: common false positives are an environment-variable read flagged as exfiltration when the skill only reads its own key, `subprocess` with an argument list flagged as shell execution, and `eval` matched inside ordinary words. Scanner findings sometimes cite files the artifact does not contain; confirm with `find <dir> -type f`.

## Dimensions (score each 0 to 3, 3 best; note the evidence)

| Dimension | Question |
|---|---|
| Trigger | Would the description fire on real prompts and stay quiet on near misses and siblings? |
| Delta | What fraction of the body teaches something the model would not do unprompted? Aim for mostly Expert, little Redundant. |
| Disclosure | Does the body stay lean and point to detail with a reason to open it? |
| Instruction form | Imperative, ordered, with reasons, anti-patterns and verification? |
| Authority | Least tools, least permissions, no self-widening, untrusted input handled? |
| Boundaries | Mutations, privacy, external calls and paid services are gated and stated? |
| Portability | No absolute paths, secrets, host assumptions; dependencies listed? |
| Fit | Is this complexity justified, or should it be deleted or merged into a sibling? |

Do not let length or polish raise a score. A 40-line skill can beat a 400-line one.

## Severity

- Critical: blocks shipping (automatic-block list, a broken trigger, instructions that cause harm).
- Major: degrades results or safety in common use (vague description, missing verification, over-broad tools, sibling collision).
- Minor: polish.

## Verdict

- Ship: no critical, no major.
- Fix: no critical, at least one major; list the fixes in order.
- Block: any critical.
- Deletion or merge: when complexity does not improve outcomes over a sibling or a plain prompt, say so and name the sibling.

## Output format

```
## Extension review: <name> (<type>)
Verdict: ship | fix | block
Deterministic checks: <lint command and result; platform validate result for plugins>

### Description
Current: <quote>
Problems: <bullets with evidence>
Suggested: "<replacement description>"
Near misses that should not trigger: <3 prompts>   Sibling overlap: <names or none>

### Findings
Critical (n)
- <file:line> <issue> | fix: <fix> | regression case: <prompt or input and expected behaviour>
Major (n) ...
Minor (n) ...

### Delta
Expert / Activation / Redundant sections: <counts and which to delete>

### Scores
<8 dimensions, one line each with evidence>

### Positive
<what to keep>

### Top 3 actions
1. ...
```

Also return the findings as JSON `{"<section or file>": "<comment>"}` so the parent session edits only the sections that received comments.

## Edge cases

- Very long skill: recommend a split into references with a concrete cut list.
- Thin new skill: give constructive build guidance, not a pile of minors.
- Near-perfect artifact: say so, list only genuine minors.
- Missing referenced file: report the path as critical.
- Unreadable or binary file: skip it, say so, continue.
