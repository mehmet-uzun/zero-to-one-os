---
name: status-report
description: "Evidence-based text status report from git history, trackers, meeting notes and session logs: daily report, standup, weekly digest, 3P, what is blocked. Not a live page. Durum raporu, stand-up, haftalık özet."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Status report

Build a short, outcome-first status report from scattered traces of work, grounded in evidence. Read-only: it collects and writes text; it never changes trackers, repositories or messages.

## When to use
- Daily report, standup update ("what did I do yesterday"), weekly digest, or a 3P update (Progress, Plans, Problems).
- "What are we waiting on / what is blocked" summaries for a project.
- A periodic report whose numbers must be reproducible.

## When not to use
- A live dashboard or status web page.
- Announcements to employees (use the internal-comms method) or message coaching (communication-coach).
- Meeting minutes themselves; this method consumes minutes as a source.

## Steps
1. **Scope**: report subject, date window and timezone (state it; if mixed or naive timestamps make assignment uncertain, keep source-local dates and say so), audience, form (daily, standup, weekly, 3P, periodic), language (default: dominant language of the sources). Explicit user instruction beats timestamps, which beat file modification times.
2. **Collect read-only data first, then interview.** Never assume a tool is configured; ask before reading each integration and before touching any repo the user did not name.
   - Git: `git log --since=<start> --until=<end> --author=<user> --oneline --stat` per approved repo; PRs and reviews through a hosting CLI if the user approves.
   - Agent session history: `python3 scripts/claude_digest.py --date yesterday --format json` lists local Claude Code sessions (title, project, branch, files, command count). Show them as a multi-select list and let the user pick which belong to the work report; personal or experimental projects are excluded.
   - Trackers, meeting notes, notes folders, chat: use whatever the user names or has connected. With a connector missing, ask for bullets instead of stalling.
   - Several sources at once: spawn one read-only collector subagent per source, then merge.
3. **Build a private activity ledger** before writing: date, actor, subject, action, outcome and status, artifact or decision, blocker or follow-up, exact evidence. Leave unknown fields unknown. Merge duplicate notifications. Rules in `references/evidence-rules.md`.
4. **Short interview with the data on the table** ("I see PR 123 merged and 5 commits in repo X, what else?"): yesterday or past period, today or next period, blockers, topics to raise. Never skip the topics question; tools cannot capture it.
5. **Cross-check** (optional): work discussed in a meeting but tracked nowhere; a change marked done that is still open; a plan item with no activity.
6. **Write the report** in the form below, outcome first. Drop every line that cannot be tied to a source. Mark context older than 30 days as stale.
7. **Show it and ask** what to add, cut or correct. Do not post it anywhere.

## Report shape
Open with 1-3 concrete "do now" actions: what the reader should do and why it holds up progress. Say so plainly when nothing needs them and name the next thing to watch. Then only the sections that have content:
- **Completed**, **In progress**, **Decisions**, **Blockers and risks**, **Next steps**, **Waiting on** (table: needs, blocks, on answer).
- Lead with what changed since the previous report; do not repeat headlines the reader has already seen. Keep a cursor: "new since <date of last report>".
- Inline source next to each claim (path, commit, ticket, note, with its update date) instead of a trailing link dump. A claim without a source is dropped. A quiet period gets an honest "nothing queued", not filler.
- Standup form: yesterday, today, blockers, topics, at most 15 bullets, readable in under two minutes. No bare ticket numbers; add the title.
- 3P form: `Progress / Plans / Problems`, 1-3 sentences each, 30-60 seconds to read, data-driven. Progress and Problems cover the past window, Plans the next one. Larger teams get coarser items. Templates in `references/report-forms.md`.
- Periodic form: numbers from one structured data file, equal consecutive windows, unknown shown as null, people masked. Rules in `references/periodic-reports.md`.

## Verification
- Each completed item has a verifiable result; agent claims and plans are not completion.
- Statuses reflect the end of the reporting window, not later evidence moved backward.
- A non-empty source set never produced an empty or metadata-only extraction (otherwise rescan different windows or fields).
- Every material line has a nearby source; conflicts between sources remain visible.
- Waiting-on list items each name what they block; the item blocking the current phase is first.
- Counts and percentages recompute from the data file; windows are equal and adjacent.
- No secrets, identities beyond what the audience needs, or report-generation chatter in the output.

## Pitfalls
- Treating "I will do X" or an unverified success message from an agent as done.
- Reporting evidence carriers (file counts, tool-call volume, model versions) as work.
- Raw commit messages ("wip", "fix"): summarize into outcomes.
- Inferring progress from git history when a tracker says otherwise or none exists: say which source you read.
- Pulling data the user did not approve, or from repos outside the stated scope.
- `claude_digest.py` assigns a session to the date of its first timestamp (UTC), so overnight sessions can land on the wrong day: confirm with the user.

## Requirements
- git and python3 (standard library only) for the local steps.
- Optional: code-hosting CLI, issue tracker, chat connectors. Each is asked about first; the method works from local files and an interview alone.

## References
- `references/evidence-rules.md`: ledger fields, classification rules, source discipline.
- `references/report-forms.md`: daily, standup, 3P and waiting-on templates, blocker format, stuck-work signals.
- `references/periodic-reports.md`: weekly or monthly numbers, windows, masking, acceptance checklist.
