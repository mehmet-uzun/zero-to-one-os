# Death classes for abandoned projects (multi-event mode)

Classify from git history and file layout. Every verdict needs one evidence line; a class is a guess, not a verdict. Ask the owner one question for low-confidence cases.

| Class | Signal | Confidence | If reviving |
|---|---|---|---|
| Moved to a newer project | Another owned repo's first commit within 14 days of this repo's last commit | High on timeline, medium on cause | Healthiest corpses; attention moved, nothing was wrong. Check whether the newer project is also dead |
| Finished, never shipped | README, 20+ commits, real code, no deploy or publish config | High on facts; confirm it was meant to ship | Best candidates; remaining work is small (deploy config, domain, publish) |
| Payments or identity wall | Last commits touch billing, checkout, oauth or login code | High | The wall may be easier now; use the managed alternative instead of hand-rolling |
| Configuration spiral | 60%+ of file touches are config files | High | Revive the idea in a fresh scaffold, not the repo |
| Rewrite spiral | 2+ rewrite, migrate or port commits | Medium; read the messages | Freeze the stack in step 1, forbid migrations until shipped |
| Scope explosion | 100+ files, many top-level dirs, no deploy config, over a month | Medium (generated code inflates counts) | Extract the one feature that mattered and ship that |
| Slow fade | Final gap 3x or more the median commit gap | High on shape, low on why | Ask whether interest remains; "no" is a valid closure |
| Natural causes | None fired | n/a | One-day bursts and experiments that answered their question were not failures |

Rules: one dead project is not a pattern, three of the same class is. Report the pattern ("four of six died at the identity wall"), not one tombstone per repo. Pick at most one project to revive, with a first step completable the same day, or say plainly that none is worth reviving.

Evidence-only checks (read-only):
```bash
git -C <repo> log --format='%ad %s' --date=short | head -20
git -C <repo> log --reverse --format=%ad --date=short | head -1
git -C <repo> ls-files | wc -l
```
