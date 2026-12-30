# Reading git history without inventing intent

The dig report separates facts from signals. Use this guide before turning it into a narrative.

## Contents

- File history and line history answer different questions
- Authorship has two meanings
- Timeline categories are routing hints
- Co-change is correlation
- Intent signals and confidence
- Extra evidence: pickaxe, regex search and blame flags
- Behavior questions belong to bisect
- Code patterns and their signs
- Change-risk checklist

## File history and line history answer different questions

File mode uses `git log --follow` and asks how the tracked file evolved. Line mode uses git line-log (`git log -L`) and asks which commits shaped the current selected lines. A line-mode timeline can start long after the file was created. Call its oldest entry the region's introducing commit, not automatically the file's creator.

Line-log follows patches backward. Large rewrites, copied code and some renames can break the chain. When an origin looks too recent, compare it with file mode and say that the earlier ancestry is uncertain.

## Authorship has two meanings

The `authors` list holds both current blamed-line counts and commit counts in the selected timeline. Current blame answers who last shaped surviving lines. Timeline authorship answers who committed the historical changes. Neither fact alone proves who designed the behavior.

Use precise language:

- Strong: "Acme Dev introduced the selected lines in `a1b2c3d`."
- Strong: "Seven current lines are blamed to Acme Dev."
- Weak: "Acme Dev designed the system this way." This needs message or issue evidence.

In prose, name authors; do not copy email addresses from the JSON into the report.

## Timeline categories are routing hints

The script labels messages as `feat`, `fix`, `refactor`, `revert`, `hotfix`, `merge` or `other`. These labels make the narrative easier to scan. They are keyword classifications, not proof that a refactor preserved behavior or that a commit labeled fix solved the root cause.

Read subject, body and changed files together. A refactor followed by a revert is more informative than either label alone.

## Co-change is correlation

`co_changed` includes files that crossed a threshold within the selected timeline: at least 2 commits and at least a third of the timeline. Repetition is useful because a helper changed beside the target in several commits for a reason more often than by accident.

Treat it as a clue:

- Repeated test co-changes can reveal the behavior the code protects.
- Repeated schema or migration co-changes can reveal a data constraint.
- Repeated configuration co-changes can reveal a deployment constraint.
- Generated or formatting commits can create meaningless co-change patterns.

Say "often changed with" until the code confirms a dependency.

## Intent signals and confidence

Issue or PR references point to likely external context. Revert, workaround, temporary and TODO words are direct evidence that the commit author framed the change that way. They still do not say whether the condition remains true.

Confidence levels:

- **High:** explicit constraint language plus repeated supporting changes, or a revert that clearly names the behavior being restored.
- **Medium:** message category, changed files and timeline shape agree, but no message states the rationale directly.
- **Low:** sparse history, generic subjects, bulk rewrites or conflicting clues.

Keep quotes short and traceable to the commit. When the evidence only shows what changed, report what changed and leave the why open.

## Extra evidence: pickaxe, regex search and blame flags

Use these when the dig does not answer the question, all read-only:

```bash
# Commits that added or removed an exact string (identifier, flag, magic number):
git log -S'<string>' --oneline -- <path>
# Commits whose added or removed lines match a regex (also catches edits that keep the count):
git log -G'<regex>' --oneline -- <path>
# Search every branch, not only the current one:
git log -S'<string>' --oneline --all
# Read one commit with its patch:
git show <sha> -- <path>
# See through whitespace edits and code moved or copied from other files:
git blame -w -C -C -C -L <start>,<end> -- <path>
# Skip known mechanical commits when the repository keeps a list of them:
git blame --ignore-revs-file .git-blame-ignore-revs -L <start>,<end> -- <path>
```

`-S` counts occurrences, so it misses an edit that keeps the count (a changed argument on the same line); use `-G` for that. Pickaxe across the whole history can be slow on large repositories; scope it with a path or a range such as `<tag>..HEAD`.

## Behavior questions belong to bisect

"Which commit changed this behavior?" cannot be answered from messages or blame. If there is a known-good commit and a check that goes red on the behavior, hand off to `regression-bisect` (`git bisect run`, where exit code 125 skips commits that cannot be tested). Report the bisect result as the behavioral evidence; keep the archaeology report for the why.

## Code patterns and their signs

Name the pattern in the report; it tells the reader what an edit could break.

| Pattern | Signs in code and history | Before changing it |
|---|---|---|
| Workaround | comments or subjects with workaround, hack, temporary; defensive null checks; try/catch around a simple call | find the bug or limit it routes around and check whether it still exists |
| Optimization | caching, memoization, batching, denormalized data, hand-unrolled loops | measure first; the simple version may have been the slow one |
| Backward compatibility | deprecated notes, two code paths for one job, feature flags, version checks | list the old consumers; removal is a breaking change |
| Copy-paste inheritance | the same structure in several files, comments pointing at another file | change every copy or none, and say which |
| Defensive code | validation that looks redundant, assertions, guard clauses | find the bad input or state it guards against before removing it |

Change safety: SAFE when the reason is known and no consumer depends on the behavior; CAREFUL when the reason is unknown or a companion file moves with it; RISKY when a revert history, a migration or external consumers are involved.

## Change-risk checklist

Before recommending an edit, check:

1. Did a prior commit try the same change and get reverted?
2. Do tests, schemas, migrations or configs repeatedly move with the region?
3. Does a workaround or temporary marker name an external constraint?
4. Does current blame hide an older introducing author after a mechanical edit? Check with `git blame -w -C -C -C`.
5. Does file mode show ancestry that line mode could not retain?

The safest report names the evidence, the inference and what would confirm it.
