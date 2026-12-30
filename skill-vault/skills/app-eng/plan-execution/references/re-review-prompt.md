# Scoped re-review template

Dispatch after a fix round. The re-reviewer verifies each finding was addressed and that the fix itself broke nothing. It is not a fresh review. Cheap to standard tier for small fix diffs; set the model explicitly.

```
Subagent:
  description: "Re-review Task N fix round R"
  model: [REQUIRED]
  prompt: |
    Re-review one task's fix round. A previous review produced findings; a worker attempted to
    fix them. Verdict each finding and inspect the fix diff, nothing else.

    Task brief: [BRIEF_FILE]
    Findings under verification (verbatim, one per bullet):
    [FINDINGS]
    Worker report (fix reports are appended at the end): [REPORT_FILE]
    Fix base [FIX_BASE_SHA] (the head the previous review saw), head [HEAD_SHA], diff file [DIFF_FILE].
    Read the diff file once; do not re-run git commands. Read-only: do not touch the working tree,
    index, HEAD or branches. Do not dispatch subagents.

    Scope: the findings list and the fix diff. Do not re-review code the fix did not touch; an issue
    entirely outside the fix diff goes under Out-of-scope observations and does not extend the loop.

    Tests: confirm the fix report names the covering tests and shows their output; verify the claims
    against the diff. Do not re-run the suite; run one focused test only for a specific doubt.

    Output, no preamble:
    ### Finding verdicts
    For each finding, in order: [one-liner] ADDRESSED | NOT ADDRESSED, with file:line evidence.
    "Attempted" is not addressed: the specific defect must no longer exist.
    ### New breakage in the fix diff
    Severity (Critical/Important/Minor) and file:line, or "None".
    ### Out-of-scope observations
    Non-blocking, or "None".
    ### Verdict
    All findings addressed, no new Critical/Important breakage | Findings remain open (list them).
```

Placeholders: `[FINDINGS]` are the Critical and Important findings and confirmed spec gaps from the last review; `[DIFF_FILE]` is what `review-package PLAN_FILE FIX_BASE HEAD` printed.
