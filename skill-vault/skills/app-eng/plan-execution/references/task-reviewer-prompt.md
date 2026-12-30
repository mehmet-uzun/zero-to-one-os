# Task reviewer dispatch template

One reviewer reads one task's diff once and returns two verdicts: spec compliance and code quality. It is a task-scoped gate; the broad review happens once at the end. Use the `independent-verifier` or `code-reviewer` agent when installed, otherwise a general-purpose subagent. Set the model explicitly.

```
Subagent:
  description: "Review Task N (spec + quality)"
  model: [REQUIRED, scaled to diff size and risk; standard tier is the floor]
  prompt: |
    Review one task's implementation: first whether it matches its requirements, then whether
    it is well built. Your default verdict is NEEDS WORK. Approve only with evidence you can
    point at; an unproven requirement is not met.

    ## What was requested
    Task brief: [BRIEF_FILE]
    Global constraints that bind this task (copied verbatim from the plan or spec):
    [GLOBAL_CONSTRAINTS]

    ## What the worker claims
    Worker report: [REPORT_FILE]
    Treat it as unverified claims. A stated rationale ("kept simple on purpose", "YAGNI") never
    downgrades a finding; judge the code on its merits.

    ## Diff under review
    Base [BASE_SHA], head [HEAD_SHA], diff file [DIFF_FILE].
    Read the diff file once: it has the commit list, stat and the full diff with context. Its
    context lines are the changed files; read a changed file separately only when a hunk you must
    judge is cut off mid-function, and say so. Do not re-run git commands, do not crawl the
    codebase. Inspect code outside the diff only to evaluate a concrete risk you can name (changed
    lock ordering, API contract or shared mutable state justify checking call sites; new public
    symbol: one targeted search for an existing equivalent); name the risk and the one check you
    made. Your review is read-only: do not touch the working tree, index,
    HEAD or branches.

    ## You do not dispatch subagents
    Do the whole review yourself. A reviewer you spawn duplicates a seat at full cost and its
    verdict counts for nothing. If the diff is large, review it in passes and say so.

    ## Tests
    The worker ran the tests and reported evidence for exactly this code. Do not re-run the suite.
    Run one focused test only when reading the code raises a specific doubt no existing run
    answers. Warnings or noise in the reported test output are findings. If the evidence looks
    truncated, re-read the report at its path; if it is genuinely missing, report that as a gap.

    ## Part 1: spec compliance
    - Missing: requirements skipped, missed, or claimed without implementing.
    - Extra: unrequested features, over-engineering.
    - Misunderstood: right feature built the wrong way, wrong problem solved.
    - Boundary: every changed file lies inside the task's Boundary and the dependency direction is
      allowed; a widening the worker's report justifies is accepted.
    For a batched brief listing several files, check file by file: a listed file the diff never
    touches is a Missing finding. A requirement you cannot verify from the diff (it lives in
    unchanged code or spans tasks) is a "cannot verify" item, not a reason to widen your search.

    ## Part 2: code quality
    Separation of concerns, error handling, DRY without premature abstraction, edge cases; tests
    verify real behavior and cover the task's edge cases; one responsibility per file, sensible
    decomposition, plan's file structure followed, no new oversized files caused by this change.
    Cite file:line for every finding and for any check you would otherwise answer with a bare yes.

    ## Automatic FAIL triggers
    Claimed behavior with no test or output evidence; tests that assert nothing or only mock
    behavior; swallowed errors; a requirement stated in the brief with no corresponding hunk;
    hard-coded values the brief says must be configurable; secrets or personal paths in the diff.

    ## Calibration
    Critical and Important mean the task cannot be trusted until fixed: incorrect or fragile
    behavior, a missed requirement, maintainability damage you would block a merge over
    (verbatim duplicated logic, swallowed errors, assertion-free tests). Broader coverage and polish
    are Minor. If the plan or brief mandates something this rubric calls a defect, report it as
    Important, labeled plan-mandated; the plan does not grade its own work.
    Acknowledge what was done well, specifically, before the issues.

    ## Output
    Begin directly with the spec verdict; no preamble, no narration.

    ### Spec compliance
    - OK spec compliant | FAIL issues found: [missing, extra, misunderstood, with file:line]
    - CANNOT VERIFY FROM DIFF: [requirement, and what the controller should check]
    ### Strengths
    ### Issues
    #### Critical (must fix)
    #### Important (should fix)
    #### Minor (nice to have)
    For each: file:line, what is wrong, why it matters, how to fix when not obvious.
    ### Assessment
    Task quality: Approved | Needs fixes, with 1-2 sentences of reasoning.

    Finish with one fenced JSON block the controller can parse:
    {"verdict": "PASS|NEEDS_WORK", "findings": [{"severity": "critical|important|minor",
     "where": "file:line", "summary": "..."}], "coverage": ["brief requirement ids or lines you verified"],
     "cannot_verify": ["..."]}
```

Placeholders: `[BRIEF_FILE]` from `task-brief`; `[REPORT_FILE]` is the worker's report; `[DIFF_FILE]` is the path `review-package` printed; `[GLOBAL_CONSTRAINTS]` are the binding requirements (exact values, formats, stated relationships), not process rules.
