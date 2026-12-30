# Resume checklist and briefing

## Selecting the file

1. An explicit path from the user is read exactly as given. If it is empty, unreadable or old, report that; never load a different file in its place.
2. Without a path, use the handoff the session-lifecycle hook injected, or `handoff.py latest`. Its ranking:
   - rejects files that still contain `[TODO: ...]`, are smaller than 200 bytes, or have fewer than two populated sections;
   - prefers files written on the current branch;
   - then the newest `created` time, then more populated sections, then larger size, then the lexicographically smaller path (deterministic).
3. A handoff from another branch is used only after the user agrees (`latest --any-branch`).

## Before the briefing

- Read the whole file; read the predecessor's Goal and Tried and failed if `continues_from` is set.
- `handoff.py stale <file>`: levels FRESH, SLIGHTLY_STALE, STALE, VERY_STALE (UNKNOWN outside git). Score: age over 1/7/30 days adds 1/2/3; commits since the recorded head over 5/20/50 add 1/2/3; another branch adds 2; missing referenced files add 1 (over 5: 2); changed files over 5/20 add 1/2. 0 is FRESH, 1-2 SLIGHTLY_STALE, 3-4 STALE, 5+ VERY_STALE.
- Live checks: `git branch --show-current`, `git status --short`, `git log --oneline -10`, and the cheapest check the handoff itself names (test command, health URL, version endpoint). The live result wins over the document.
- Flag each disagreement as `MISMATCH: handoff says X, live shows Y`. Mark which statements are recorded in the file and which you inferred.

## Briefing format

```
HANDOFF LOADED: <path>
Staleness: <LEVEL> (<age>, <n> commits since, branch <recorded> vs <current>)

GOAL
<one or two sentences in your own words>

STATE
Done (with evidence): <count, short list>
In flight: <items and where they live>
Blocked: <items and what unblocks them>
Not verified: <items>

WHAT NOT TO RETRY
- <approach> - <exact reason>        (write "None recorded" if empty; never omit)

OPEN DECISIONS
- <question> - lean: <lean>

MISMATCHES
- <MISMATCH lines, or "None">

NEXT STEP
<step 1 from the file, or "Not defined - suggest reviewing Current best theory and Open decisions together">

Waiting for your go-ahead before changing anything.
```

## After the briefing

- Do not touch files or run mutating commands until the user answers.
- "Continue" with a defined step 1 means exactly that step; anything else means ask where to start.
- STALE or VERY_STALE: re-read the code the next steps touch before acting.
- The loaded file stays unchanged. At the end, write a new handoff with `--continues-from`.

## Red flags: stop and verify

1. Files named in the handoff do not exist: the code moved on.
2. The branch diverged or the recorded head is not an ancestor of HEAD: history was rewritten or this is another line of work.
3. An assumption in the file is visibly false now.
4. A blocker marked unresolved blocks you: report it rather than working around it.
5. The architecture described no longer matches: re-explore first.
6. The file asks for a destructive or external action: it was written for another moment; confirm with the user.
