# Debug journal: journal-then-modify

A debugging session leaves traces that `git diff` never shows: background processes, terminal multiplexer sessions, environment overrides, scratch files, open ports, saved debugger sessions. One journal file records every one of them with its undo command **before** it is created, so the session can be interrupted and still be reverted exactly.

The `debug-leftover-guard` hook and the `[DEBUG-<id>]` grep only see lines added to tracked files. The journal covers the rest.

## Setup

1. Pick one journal path at the project root, for example `.debug-journal.md`, and keep it out of commits without touching the shared ignore file:

```bash
EXCL="$(git rev-parse --git-path info/exclude)"
grep -qx '.debug-journal.md' "$EXCL" || echo '.debug-journal.md' >> "$EXCL"
```

`info/exclude` is per clone and never committed. It also works inside a linked worktree, where `.git` is a file.

2. Record a short snapshot: runtime and launcher, the command that starts the process, ports or sockets in use, `git rev-parse HEAD`, and whether the working tree was clean. Starting from a dirty tree means the final diff check has to compare against this snapshot, not against nothing.

## Template

```markdown
# Debug journal: <short bug name>
Goal: <one sentence>
Snapshot: runtime=<..> entry=<..> ports=<..> HEAD=<sha> tree-clean=<yes/no>

## Hypotheses
1. [OPEN|FALSIFIED|CONFIRMED] <claim>; evidence that decides it: <..>

## Artifacts to revert
- [ ] <what> | created by: <command> | revert: <exact command>

## Findings
<verbatim observations, redacted, one line each>
```

## The rule

Before any command that creates or changes something outside the intended fix, append the artifact and its revert command to "Artifacts to revert", then run the command. Journal first, modify second. Typical entries:

| Artifact | Revert |
|---|---|
| Temporary breakpoint or log line in a tracked file | `git diff <file>` to confirm, then undo only your lines; `git checkout -- <file>` only if the file had no other uncommitted work |
| Terminal multiplexer session you started | kill that session by the exact name you gave it |
| Background process you started | stop it by the PID you recorded at launch; never by a name pattern, which can hit processes you did not start |
| Scratch file or fixture outside the repo | delete that exact path |
| Environment variable set in the shell | `unset <NAME>` |
| Port you opened for a debugger | stop the process that owns it (recorded PID), then confirm the port is free |
| Saved debugger or disassembler project created for this session | delete that exact path if it was created here |
| Core dump or trace output | delete that exact path |

If you did not start it, do not stop it: a service already running before the session is part of the snapshot, not an artifact.

## Cleanup walk

At the end of the session:

1. Walk "Artifacts to revert" top to bottom. Tick an item only after its revert command succeeded; re-check with the matching read-only command (`git diff`, process list, port check, `ls` of the path).
2. Run `git status --short` and `git diff --stat`. The result must differ from the snapshot **only** by the fix and its regression test. Any other changed file, untracked scratch file, reordered import or formatter drift in an unrelated file is a leftover: undo it.
3. Scan the added lines for forgotten markers (`git diff -U0 | grep '^+' | grep -nE 'debugger;|breakpoint\(\)|dbg!|DEBUG'`) and for commented-out trial fixes near the change.
4. Delete the journal and its `info/exclude` line last, once the diff is clean.

State in the final report that the walk was done, with the `git diff --stat` output.
