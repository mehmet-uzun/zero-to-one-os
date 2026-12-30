---
name: agent-stuck-recovery
description: "Self-diagnose when your own run loops: same command repeated, retry storm, bloated context, wrong cwd or branch, two failed attempts. ajan döngüye girdi, ilerleme yok, kör deneme"
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# Agent Stuck Recovery

When your own run stops making progress, stop retrying blind: capture the failure, classify it, take the smallest reversible recovery step, verify what was actually produced, and leave a report the next agent or human can act on.

## When to use

Enter this skill as soon as any one of these is true of your own run:

- The same command or tool call failed twice with the same error signature.
- Two fix attempts on the same problem failed (the proving test is still red after a "fix").
- Retry storm: repeated calls hit 429, quota or timeout errors with no backoff.
- Context is bloating: repeated plans, re-pasted logs, duplicated notes, answers drifting from the original request.
- The world disagrees with your memory: a file missing after a write, a stale diff, edits landing in the wrong cwd, worktree or branch.
- A tool-call or loop limit was hit, or tokens keep burning without forward progress.
- A file, report or patch was requested, most of the budget went to reading and inspecting, and nothing exists yet at the required path.

## When not to use

- A code bug where you are still making progress: `debug-root-cause`. A hard bug whose investigation is sound but has several competing hypotheses: `parallel-hypothesis-debug`. This skill is for your own execution loop, not for the bug itself.
- The user, not the agent, is stuck on an idea or a design: `lateral-thinking`.
- The conversation lost its direction or big picture rather than looping on a failure: `step-back`.
- Diagnosing past sessions from transcripts: `agent-session-retro`.
- Proving a normally finished change before claiming done: `verify-before-done`.
- Network or API errors as such: `network-api-triage` (this skill only stops the retry loop around them).

## Steps

### 1. Stop and capture

No retry before this is written down.

```markdown
## Failure Capture
- Task:
- Goal in one sentence (reread the original request):
- Error (type, message, stack if any):
- Last successful step:
- Last failed tool or command:
- Repeated pattern (what, how many times, same signature?):
- Context pressure (duplicated plans, pasted logs, long outputs):
- Environment assumptions to verify (cwd, repo root, branch, worktree, service and port, expected files, env vars):
```

### 2. Classify

Match the symptom to a pattern before changing anything.

| Pattern | Likely cause | Discriminating check |
|---|---|---|
| Same command or tool call repeated, loop limit hit | no exit condition, polling without a stop rule | list the last N calls; compare arguments and error signatures |
| Context overflow, degraded reasoning, forgot the objective | unbounded notes, repeated plans, oversized logs | scan recent context for duplication; restate the goal |
| `ECONNREFUSED`, timeout | service down, wrong host or port | one bounded probe of the configured URL and port |
| 429, quota exhausted | retry storm, missing backoff | count calls and their spacing; read `Retry-After` |
| File missing after write, stale diff | wrong cwd, worktree or branch; race | `pwd`, `git rev-parse --show-toplevel`, `git branch --show-current`, `git status --short`, `ls -l <path>` |
| Test still red after a "fix" | wrong hypothesis, or the edit is not in the code under test | run only the failing test; confirm the edited file is the one imported or built |
| Edit rejected, "string not found" again | file changed since it was read, wrong file | re-read the file, then edit |
| Command hangs every time | interactive prompt without a TTY, waiting on stdin, foreground server | rerun with a timeout and non-interactive flags, or run in the background |
| Step times out and you keep raising the timeout | slow but progressing, or wedged (opposite fixes) | time the single step once and watch for progress (output growing, CPU, log lines); more time only helps the first |
| Same permission or sandbox denial | policy, not a bug | stop and report the denial to the user |
| Budget spent on reading or review, no file at the required delivery path | inspecting instead of producing; waiting for a perfect first draft | list the required path and format, check the path exists (`ls -l <path>`); if not, write the minimal valid version there now (see Contained recovery) |
| File exists but the consumer rejects it | the extension was taken as proof of a valid format | open it with the format's own parser, renderer or compiler, and read the first error |

Then assign exactly one **failure class** (`failure_class`, Turkish key `hata_sinifi`):

| failure_class | Meaning |
|---|---|
| `misread-task` | goal or acceptance criteria misunderstood |
| `missing-tool` | a needed capability or tool is absent |
| `weak-information-gathering` | acted on an assumption instead of reading state, code or docs |
| `bad-strategy` | the approach cannot work, or works on the wrong layer |
| `missing-verification` | success claimed without a fresh proving command |
| `environment-dependency` | service, version, path, permission or network |
| `silent-failure` | believed it succeeded while the output is wrong |

Answer briefly: Is this a logic, state, environment or policy failure? Did you start optimizing the wrong subtask? Is it deterministic or transient? What is the smallest reversible action that would test the diagnosis?

### 3. Contained recovery

Take interventions in this order and stop at the first that changes the picture:

1. Restate the real objective in one sentence.
2. Look at the world, not your memory: re-read the file, the git state, the process list, the config.
3. Shrink the scope to one failing command, one file or one test.
4. Run one discriminating check, writing down its predicted result before running it.
5. Only then retry, with a changed plan if the check supports it.

When the stuck state is a missing deliverable, produce before you refine: extract the required path, format and acceptance criteria from the request, write a minimal complete first version at exactly that path (not a convenient one), then iterate from that concrete output. Inspect it with the format's own parser, renderer, compiler or test tool and repair the specific failures while keeping the parts that are correct. A filename extension is not evidence that the file is valid.

Safe recovery actions: stop the retries and restate the hypothesis; replace re-pasted logs with a short evidence note; send long output to a file and read slices (`cmd > "$TMPDIR/run.log" 2>&1; tail -n 60 "$TMPDIR/run.log"`); prefer tools that return structured output (`--json`, `git status --porcelain`, dedicated read and search tools) over raw shell dumps, and the repository's own scripts over improvised wrappers; add backoff or stop calling a rate-limited service; escalate when the failure is high-risk or blocked outside your reach (credentials, permissions, paid services).

Not allowed as "recovery": destructive git (`reset --hard`, `clean -fd`, force push), deleting files to start fresh, stashing or reverting work you did not create, disabling hooks, sandbox or permission checks, and claiming harness actions you did not perform ("reset agent state", "updated the config").

```markdown
## Recovery Action
- Diagnosis chosen:
- Smallest action taken:
- Why it is safe and reversible:
- Predicted result:
- Evidence that would prove it worked:
```

### 4. Verify what was produced

Rerun the proving command fresh and read its exit code and output. Re-read the produced artifact (file, diff, output) against the original requirement: verify what was produced, not what was intended. Do not write "fixed" before the proving command has been rerun.

### 5. Escalate on the third failure

If three hypotheses or attempts have failed, stop and give the user three options:

1. Continue with a new, explicitly stated hypothesis (say what it is and what would falsify it); with several live hypotheses, test them side by side with `parallel-hypothesis-debug`.
2. Escalate to a human who knows the system.
3. Instrument the area and wait for the next occurrence.

Red flags that you are theorizing rather than diagnosing: you revised the theory twice without a new measurement in between; "quick fix for now"; each fix reveals a new problem elsewhere (wrong layer); the same action retried with slightly different wording.

### 6. Report

For a short in-flight status use four lines:

```text
SURFACE   repo path, branch, mode (inspect | fix | verify | push)
EVIDENCE  failing command, diff or test
ACTION    what changed
STATUS    inspected | changed locally | verified locally | committed | pushed | blocked
```

At the end, the full report:

```markdown
## Agent Self-Debug Report
- Task:
- Failure (pattern, how many times):
- failure_class (hata_sinifi):
- Root cause: <hypothesis with evidence, or "unmeasured">
- Recovery action:
- Evidence: <proving command and its result>
- Status: inspected | changed locally | verified locally | committed | pushed | blocked
- Result: success | partial | blocked
- Token or time burn:
- Follow-up:
- Preventive change to encode later: <only for a measured root cause; one that fixes a class of failures, not this task; hand to lesson-capture>
```

Status words are exact: "verified locally" needs a rerun proving command, "committed" needs a commit hash, "pushed" needs the upstream branch to have moved.

## Verification

- A Failure Capture exists before any retry after the trigger.
- Exactly one recovery action was taken per round, with its predicted and actual result recorded.
- The proving command was rerun after recovery, and the status word matches what really happened.
- The final report carries one `failure_class (hata_sinifi)` value.
- A requested deliverable exists at the exact required path and opens or parses with its format's own tool, with no placeholders or missing required sections left.
- Nothing destructive was run and no unrelated local work was touched.

## Pitfalls

- Retrying the same action with slightly different wording and calling it a new attempt.
- Trusting your memory of file contents, cwd or branch after many steps.
- Widening a narrow fix into repo-wide churn.
- Spending the whole budget inspecting without creating the requested output, or placing the artifact at another path than the one required.
- Treating a sandbox or permission denial as a bug to work around instead of a boundary to report.
- Promising automatic healing the harness cannot do.
- Turning an unmeasured root cause into a rule, lesson or skill; a confident wrong diagnosis in a playbook is worse than the original failure.
- Ending with "I fixed it" without the pattern, the hypothesis, the action and the evidence.
