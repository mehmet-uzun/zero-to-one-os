# Miner output: what each number means

`scripts/mine-transcripts.mjs` prints one JSON object. Everything is scoped to work done in agent sessions, mapped to the project it was done on.

Two rules explain most of the shapes below:

- **The agent's own machinery is not the developer's work.** The agent scratchpad, per-session tool output, `~/.claude` internals and earlier receipts are excluded. Files the agent wrote to talk to itself are not files the developer shipped.
- **A project is where work landed, not where the shell was.** Each session is attributed to the project(s) its file operations touched (reads included: reading a repo to answer a question is work in that repo), resolved to the git root, or to the containing directory when it is not a repo. Subagents share their parent's session, so their work ladders into the same project. There is no "delegated" bucket; delegation is a mechanism, not a kind of work.

```jsonc
{
  "generatedAt": "2026-06-08T17:04:22.000Z",
  "userName": "Jane Doe" | null,       // `git config --global user.name`, to personalize the receipt
  "since": "2026-05-10", "until": "2026-06-08", "periodDays": 30,
  // Provenance of the scan, not an achievement. Not sessions, not files touched.
  "filesScanned": 189, "linesScanned": 36536,
  "totals": {
    "sessions": 131, "prompts": 681,
    "activeDays": 24, "calendarDays": 30,   // activeDays <= calendarDays, always
    "filesTouched": 24, "linesTouched": 4447,
    "prCreateCmds": 3,      // `gh pr create` commands run in sessions
    // No `git commit` counter: a shell call carries no working directory, so a
    // commit in a throwaway fixture repo under a temp dir cannot be told apart
    // from one in the project. Commits are counted against git instead.
    //
    // Commits whose changed files include something a session touched,
    // de-duplicated by SHA, AND authored by the developer's git identity in
    // that repo. Not "commits by your identity": that counts snapshot crons,
    // release bots and formatters running under the same name.
    // null means "not checked", NOT "not a git repo": a real repo comes back
    // null when no session touched its tracked files, no git identity is
    // configured, or git errored.
    "commitsWithOurWork": 2 | null,
    "gitActiveDayOverlap": 2 | null,  // active days that ended with such a commit
    // Present and true ONLY if git actually errored somewhere. Absent with a
    // null commit count means nothing landed (research month, work outside a
    // repo, fresh checkout): an honest zero, not a tool failure.
    "gitUnavailable": true | undefined
  },
  // Top 12 projects by pctSpend, biggest first; the rest roll into
  // "(other repos)", whose activeDays, prompts and commits are unions, not sums.
  // Keys: a git repo's name, a `~/dir` path for work outside a repo, or
  // "Research & investigation (no project)" for sessions that touched no file
  // (web search, chat tools, dashboards). That row is often the biggest; it is
  // real work that has no place on disk.
  "byRepo": {
    "<project>": {
      "sessions": N, "prompts": N, "activeDays": N,
      "filesTouched": N, "linesTouched": N,
      "prCreateCmds": N,
      "isRepo": true | false | null,   // false = plain directory; null = research bucket or rollup
      "commitsWithOurWork": N | null,
      "gitActiveDayOverlap": N | null,
      "gitUnavailable": true | undefined,
      "pctSpend": 23.4,                // share of relative compute; all rows incl. "(other repos)" sum to 100
      "projectCount": N                // ONLY on "(other repos)": how many projects it rolls up
    }
  }
}
```

## How `pctSpend` is computed

Each API response is charged once per session (entries that share a `requestId` are merged, usage fields take the max). Token types are weighted by relative ratios only: input 1, output 5, 5-minute cache write 1.25, 1-hour cache write 2, cache read 0.1. The weights are never converted to money. A session's weight is split across the projects it touched in proportion to how many file operations landed in each.

Known limit: the miner does not read the model name, so a cheap model's token and an expensive one's weigh the same. Mixed-model months move a project's share by a few points. A share is a shape, not a bill.

## Which columns add up

| Column | Sums to the total? | Why |
|---|---|---|
| filesTouched, linesTouched | yes | a file belongs to exactly one project |
| prCreateCmds | yes | credited whole to the session's main project |
| pctSpend | yes before rounding | rounded `<1%` rows drop out of a hand sum |
| sessions, activeDays, prompts | no | a session spanning two projects is in both rows |
| commitsWithOurWork | no | worktrees of one repo share history; the total de-dupes by SHA |

## What is deliberately absent

- **No dollar figures.** Any money amount computed from local token counts would be inferred, not measured, and would not match the real bill.
- **No activity breakdown of spend** ("38% reading code"). A turn's cost is mostly context handling, half of it re-reading what earlier turns added; charging it to whichever tool fired that turn is a modeling choice that swings the answer by tens of points. Spend appears once, per project.
- **No first/last-seen timestamps.** The exact instant of a developer's first and last turn is a working-hours signal with no place in a receipt.
- **No tool or MCP server names, no code, no conversation content.**

## CLI

```
node mine-transcripts.mjs [--days 30] [--since YYYY-MM-DD] [--repo <substr>] [--html <path>]
```

- `--days N`: the last N calendar days including today (local midnight N-1 days back).
- `--since YYYY-MM-DD`: explicit local start date; overrides `--days`.
- `--repo <substr>`: case-insensitive match on the resolved project name; scopes the whole report, totals included. A filter only ever removes rows.
- `--html <path>`: also writes the self-contained receipt (mode 0600, refuses to write through a symlink). The receipt embeds an Export CSV button; CSV cells starting with `=`, `+`, `-`, `@` are prefixed with `'` so a crafted folder name cannot run as a spreadsheet formula.
- A bad `--days` or `--since` exits 2 instead of silently scanning all history.
