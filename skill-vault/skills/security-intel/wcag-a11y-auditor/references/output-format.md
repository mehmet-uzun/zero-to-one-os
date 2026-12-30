# Output format

Write the audit to `OUT/a11y-audit.md` and return it. Keep similar issues together; one finding per root cause with all locations.

```markdown
# Accessibility audit: <product or scope>, <date>

## Scope and method
- Target: WCAG 2.2 Level AA (<plus AAA if requested>)
- Scope: <paths, URLs, flows>; platform: <web | iOS | Android>
- Automated: a11y_scanner.py, contrast_checker.py, <tool version (axe-core version)> ...
- Scripted: <Playwright specs run, or "none: no test infrastructure">
- Manual: <keyboard browsers, screen readers with versions, zoom levels, devices>
- Not covered: <what was out of reach and why>

## Summary
Verdict: <Block | Needs changes | Needs verification | Approve>
Findings: Critical <n> | High <n> | Medium <n> | Low <n>; weighted score <n>/100
Auto-safe fixes: <n>; fixes needing human input: <n>

## Findings
### Perceivable
<finding blocks>
### Operable
### Understandable
### Robust

## WCAG 2.2 additions
| Criterion | Level | Result | Evidence or reason |
|---|---|---|---|
| 2.4.11 Focus Not Obscured (Minimum) | AA | PASS / FAIL / NOT TESTED | ... |
| 2.4.12 Focus Not Obscured (Enhanced) | AAA | ... | ... |
| 2.4.13 Focus Appearance | AAA | ... | ... |
| 2.5.7 Dragging Movements | AA | ... | ... |
| 2.5.8 Target Size (Minimum) | AA | ... | ... |
| 3.2.6 Consistent Help | A | ... | ... |
| 3.3.7 Redundant Entry | A | ... | ... |
| 3.3.8 Accessible Authentication (Minimum) | AA | ... | ... |
| 3.3.9 Accessible Authentication (Enhanced) | AAA | ... | ... |

## Priorities
| | Quick | Moderate | Significant |
|---|---|---|---|
| High impact (Critical, High) | do now | this iteration | plan now |
| Lower impact (Medium, Low) | batch with nearby work | backlog | revisit scope |
Place each finding id in a cell. Then the ordered next steps: auto-safe batch, needs-human items with the input each needs, re-test plan.

## Remaining manual items
- <criterion or flow>: <what testing it needs (device, screen reader, real users)>

## Legal mapping (only when requested)
| Framework | References | Status for tested scope | Source checked (URL, date) |
```

## Finding block

```
ID: A11Y-001
WCAG: 1.4.3 Contrast (Minimum) (Level AA)
Severity: High
Source: Automated (contrast_checker.py, measured pairs from the rendered page)
Location: src/components/Checkout/SubmitButton.tsx:18; /checkout, "Place order" button, light theme
Affected users: people with low vision or colour-vision deficiency; anyone on a bright screen
Issue: button text #999999 on #ffffff measures 2.85:1; AA text needs 4.5:1
Remediation: use #757575 or darker for the label (4.6:1), or darken the button background; update the token, not the single component
Verification: contrast_checker.py pair "<new colour>" "#ffffff" passes; re-extract rendered pairs in light and dark themes
Fix class: auto-safe once the design token owner approves the colour
Confidence: tool-verified
Effort: quick
Reference: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum
```

The `Reference` line is optional: the W3C Understanding page of the criterion (`https://www.w3.org/WAI/WCAG22/Understanding/<slug>`), so whoever fixes it can read the intent and the sufficient techniques. Give it when you know the slug; do not guess one.

Where a finding repeats a common pattern, show one before/after snippet (current markup, corrected markup) under the block rather than prose alone.

## Scoring

- Weighted score: start at 100, subtract 10 per Critical, 5 per High, 2 per Medium, 1 per Low, floor 0. It tracks progress between audits; it is not a conformance measure.
- Compliance percentage for measured checks (contrast pairs, targets) comes from `contrast_checker.py batch`: passed over checked.
- Conformance is claimed only for the tested scope and only when every applicable Level A and AA criterion was tested and passed.

## Legal mapping (only on request)

Frameworks reference different WCAG versions and their dates change; never state a version or deadline from memory. For each framework the user names, fetch the official source, record what it references and its effective dates, and cite the URL with the access date. Typical rows: a national public-sector procurement rule, a disability-rights law applied to websites, a regional accessibility act referencing a harmonised standard. Auditing to WCAG 2.2 AA generally meets or exceeds rules that reference WCAG 2.0 or 2.1 AA; say so only after the check.
