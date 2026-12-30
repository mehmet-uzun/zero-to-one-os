# Review artifact and PR output

Steps 9 to 11 of `change-review`. One artifact per review; a re-review gets a new file (`-r2`) and links the previous one.

## 1. Artifact: `.reviews/<id>.md`

```markdown
# Review: <target> (<id>)

Date: <YYYY-MM-DD> | Reviewer setup: <tier> tier, <who reviewed: code-reviewer x2 | multi-axis-review | self-check>
Decision: <APPROVE | REQUEST CHANGES | BLOCK | INCOMPLETE | COMMENT>

## Scope
- Mode: <uncommitted | staged | branch | range | commit | pr-local | pr-remote>
- Base: <ref> (<sha>), merge base <sha>; head <sha or "working tree">
- Diff command: `<git diff ...>`
- Fingerprint: <sha256> (rechecked at decision time: same | changed, delta re-reviewed)
- Files: <n reviewable> (+<added> -<deleted>), size <small | medium | large>
- Excluded: generated <list>, binary <list>, lockfiles <list> (dependency review needed: yes | no)
- Index-only states reviewed: <files in dual_state or "none">
- Intent: <one or two sentences from the PR body, commits or user>
- Spec: <path or "no spec available">

## Risk tier
<Lightweight | Ordinary | High risk>: <one-line reason naming the boundary>

## Checks
| Check | Command | Head | Base | New failures | Pre-existing | Notes |
|---|---|---|---|---|---|---|
| Build | `<cmd>` | exit 0 | not needed | - | - | |
| Tests | `<cmd>` | exit 1 | exit 1 | `test_a` | `test_b` | baseline linked deps |
| Lint | `<cmd>` | NOT RUN | - | - | - | tool not installed |
| Codegen sync | `<cmd>` | clean | - | - | - | committed content only |

Added-line scan: <n high, n medium signals; each one either confirmed as finding #, or dismissed with a reason>

## Findings: Standards
### P1
- **[P1] <Imperative title>** `path/to/file.ext:42-44` (axes: correctness, security; verification: confirmed | not verified | refuted)
  - Evidence: `<verbatim line>`
  - Scenario: <input and state> -> <consequence>
  - Fix: <smallest concrete change>
### P2
- ...
(or: No findings.)

## Findings: Spec
- **[P1] <missing requirement | scope creep | wrong implementation>** `path:line`, spec line: "<quote>"
(or: no spec available)

## Per-axis summary
| Axis | Findings | Worst |
|---|---|---|
| Standards | 3 (P1 1, P2 2) | <title> `path:line` |
| Spec | 1 (P1 1) | <title> |

## Declined to judge
- <behaviour set aside as outside the request> - <reason>

## Not run and residual risk
- <check or axis not run> - <why> - <what it would take>
- <area not verified by any reviewer> - <why>

## Previous review
<link to the earlier artifact, or "none">
```

Rules: no secrets or tokens in the artifact (mask values as `abcd...`); quotes stay short (the lines that carry the signal); paths are repository-relative.

## 2. User summary (step 11)

```
<target>: <decision>   tier: <tier> (<reason>)
Standards: <n> (P0 a, P1 b, P2 c, P3 d), worst: <title> <path:line>
Spec: <n> (...), worst: <title> | no spec available
Checks: <passed>/<total>; new failures <n>, pre-existing <n>, NOT RUN <n>
Artifact: <path>
Next: <action>
```

## 3. PR review payload (step 10, after explicit approval)

One review carries the summary and all inline comments:

```bash
gh api "repos/{owner}/{repo}/pulls/<N>/reviews" --method POST --input "${TMPDIR:-/tmp}/review-<id>-payload.json"
```

```json
{
  "commit_id": "<full 40-character head SHA>",
  "event": "COMMENT",
  "body": "<summary: decision, counts per axis, checks line, what was not run>",
  "comments": [
    {"path": "src/api/client.ts", "line": 42, "side": "RIGHT", "body": "[blocking] <problem>. <why>. <fix>"},
    {"path": "src/api/client.ts", "start_line": 50, "line": 53, "start_side": "RIGHT", "side": "RIGHT", "body": "[suggestion] ..."}
  ]
}
```

- `event`: `APPROVE`, `REQUEST_CHANGES` or `COMMENT`; a draft PR, CI mode and any INCOMPLETE review use `COMMENT`.
- `line` is the new-file line and must fall inside a hunk of the PR diff (`review_prep.py hunks`). A finding outside every hunk goes into `body` with a code link instead.
- `commit_id` is the head SHA you reviewed; if `headRefOid` changed since, do not post.

## 4. Comment formats

Inline comment:

```
[blocking] This query concatenates `user` into SQL, so a crafted name reads other rows. Use a bound parameter: `db.execute("... WHERE u = ?", (user,))`.
```

- Labels: `[blocking]` (P0/P1, must change before merge), `[important]` (P2, should change; discuss if you disagree), `[nit]` (P3, optional), `[suggestion]` (an alternative worth considering), and a question form for genuine uncertainty ("What happens here when `items` is empty?").
- One issue per comment; problem, why it matters when not obvious, concrete fix or direction.
- No filler praise, no emoji, no restating what an existing comment already says.

Code link in the summary body (renders as a snippet):

```
https://<host>/<owner>/<repo>/blob/<full-sha>/<path>#L<start>-L<end>
```

Use the full SHA (never a branch name or a shell substitution), the same repository as the PR, and at least one line of context before and after the cited lines (citing lines 5-6 links `#L4-L7`).

Summary body when nothing qualified:

```
### Review
No issues found at P0-P2. Checked: <axes>. Checks: <passed>/<total> (<NOT RUN items>).
```
