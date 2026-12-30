# Claim analysis and claim charts

## Technical standards

- **Granted claims, not filed claims.** Claims are often narrowed during prosecution; analyse the text as granted (or the latest published claims for pending applications, marked as such). Abstract and title can mislead; never rank on them alone.
- **Independent claims first.** They define the broadest scope; dependent claims add limitations and show the fallback positions.
- **All-elements rule.** A claim is practised only if every element is present (literally, or as an equivalent where the jurisdiction recognises equivalents). If one element is missing, that claim is not infringed and is not anticipated by that reference.
- **Effective dates.** A reference counts as prior art only if it predates the target's effective filing date, accounting for priority claims and provisional applications. Check the reference's own effective date too.
- **Status before risk.** Verify each patent is in force (not expired, lapsed for non-payment, abandoned, revoked or under re-examination or opposition) before it enters an FTO risk table. Expired patents cannot be infringed; pending applications are tracked separately.
- **Territory.** A patent is enforceable only where granted and in force; assess FTO per jurisdiction where the product is made, used, sold or imported.
- **Specific references.** Every finding cites publication number, claim number and the passage (column and line, or paragraph) that discloses each element. General assertions are not actionable.

## Search strategy

Use several independent approaches and merge them: keywords with domain synonyms; classification codes; citation chasing (backward and forward) from known relevant documents; assignee and inventor searches for known players. One approach alone produces an incomplete set.

## Claim chart template

```markdown
### Claim chart: <publication number>, claim <n> (independent) vs <product or reference>
Status: <in force / pending / expired> in <jurisdiction>, expiry <date>. Claims version: <granted / published on date>.

| Element | Claim text (verbatim) | Product feature or reference passage | Present? | Evidence (doc, column:line or para) |
|---|---|---|---|---|
| 1a | a sensor configured to ... | ... | yes / no / unclear | ... |
| 1b | ... | ... | ... | ... |

Result: all elements present? <yes / no: element 1x missing>
Dependent claims of note: <claim, added limitation, present?>
Design-around idea (FTO only, for counsel to assess): <which element to avoid and how>
```

## Second independent check

For the five highest-risk patents (FTO) or the five strongest knock-out candidates (invalidity, novelty), run a second claim chart in a separate subagent that receives only the claim text, the product description or reference, and this template, not the first chart. Compare the two; every disagreement becomes an "unclear" element and a question for counsel.

## Completeness checks

- Known relevant documents (from the user or the anchor) must appear in the results of cold queries; if not, the query set is incomplete; widen it and log why.
- FTO: pending applications in the same classes are listed, because they can mature into enforceable patents.
- Landscape: spot-check filer counts, rankings and class distribution against the raw hit list.
- Design-around hints are checked with the engineering owner for technical feasibility and always marked "for counsel review".

## Portfolio strength (diligence and own portfolio)

Assess per family: breadth of independent claims, geographic coverage, remaining term, forward citations (influence), and how likely the claims survive a validity challenge given the art found. Record ownership facts separately from these judgments.
