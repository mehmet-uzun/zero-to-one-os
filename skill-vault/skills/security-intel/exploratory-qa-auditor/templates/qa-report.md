# QA report: {target}

| Field | Value |
|---|---|
| Date (UTC) | {YYYY-MM-DD HH:MM} |
| Target | {URL} |
| Environment | local / staging / preview / production |
| Mode | Quick / Full / Regression {+ performance} {+ persona} |
| Scope | {critical paths, pages or diff; "full site"} |
| Revision | {branch@short-sha, or "unknown"} |
| Driver | {playwright-cli / built-in browser / browser MCP} |
| Image access | yes / no (visual items not verified) |
| Framework | {detected framework or "unknown"} |
| E2E test framework in repo | {name / "none detected"} |
| Time box and stop reason | {e.g. 30 min, all charters done} |
| Pages visited / screenshots | {N} / {N} |

## Charters

Written before the first probe. Only the Outcome column is filled in afterwards.

| # | Behavior and expected result | Risk | Entry point | Isolation (identity, data) | Exit condition | Outcome |
|---|---|---|---|---|---|---|
| C1 | {contract} | {what breaks if wrong} | {URL or step} | {test identity, synthetic data} | {when to stop} | pass / fail / blocked / not run |
| C2 | {negative case: invalid or empty input is rejected and nothing changes} | | | | | |

## Verdict

**{SHIP | SHIP WITH FIXES | DO NOT SHIP | INCONCLUSIVE}**: {reason lines from qa_tool.py score}

Health score: **{N}/100** {provisional: tested K of 8 categories | not scored}

| Category | Score |
|---|---|
| Console | {0-100 / not tested} |
| Links | |
| Visual | |
| Functional | |
| UX | |
| Performance | |
| Content | |
| Accessibility | |

| Critical path | Result | Evidence |
|---|---|---|
| {flow} | pass / fail / blocked / not run | {screenshots/NN-...png} |

## Top 3 things to fix

1. **ISSUE-NNN** ({severity}, {category}): {the finding's factual sentence, verbatim}
2.
3.

## Console health

| Error (deduplicated, first-party) | Count | First seen |
|---|---|---|
| {message} | {N} | {URL after action} |

Third-party noise (not scored): {list or "none"}

## Findings by severity

| Critical | High | Medium | Low | Total |
|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 |

## Issues

### ISSUE-001: {short title}

| Severity | Category | URL | Confirmation |
|---|---|---|---|
| {critical/high/medium/low} | {category} | {page} | replay-confirmed / observed once |

**Observed:** {one factual sentence; reuse it verbatim in the summary and Top 3}

**Expected:** {the contract}

**Steps to reproduce:**
1. Open {URL} as {test identity or anonymous}.
2. {action}
3. {action}; observe {what goes wrong}.

**Evidence:**
![before](screenshots/issue-001-before.png)
![after](screenshots/issue-001-after.png)
{or, when the driver cannot save files: "screenshot not retained: <reason>" plus a description of what was seen}
State: before={value} after={value} expected={value}
Console: `{error text, redacted}`

**Hypothesis (unverified):** {optional cause theory; omit when it adds nothing}

---

## Proposed regression tests (not written)

#### ISSUE-NNN: {title}
Value: protects={...}; fails_when={...}; why_new={...}; seam=none
Precondition: {...} Action: {...} Expected assertion: {on the channel where the defect was observed}

## Performance (optional)

{perf-compare table per page, budget grade, slowest resources with third-party marked, render-blocking resources, up to three first-party recommendations}

## Persona review (optional)

{persona, rant, pragmatism filter table, click count for the core task, YELLOW note, GREEN ideas}

## Regression against baseline (Regression mode)

| Metric | Baseline | Current | Delta |
|---|---|---|---|
| Health score | {N} | {N} | {+/-N or "not comparable"} |
| Open issues | {N} | {N} | {+/-N} |

Fixed since baseline: {list} | New since baseline: {list}

## Coverage

- Tested pages and features: {list}
- Not tested and why: {list}
- Blocked and what would unblock it: {sign-in needed, approval for listed actions, driver missing}
- Test infrastructure: {"No E2E test framework detected; proposals above are a coverage gap" or the framework found}

## Limits and redactions

{what was redacted or withheld, evidence not retained, observations made once, time-box effects}
