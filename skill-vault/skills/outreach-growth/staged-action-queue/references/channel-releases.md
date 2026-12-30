# Variant: channel release file

The default queue asks for a human approval per packet. For a recurring, low-risk action on one channel (publishing to an owned blog, submitting free directory forms) the human may instead release that channel once, in writing, with conditions. The release is a standing authorization; everything else about the queue stays the same.

## Defaults

- **Every channel ships held.** With no release row the automation drafts, fills, stages and writes a packet; the last click is the human's.
- **Only the human writes the release file.** No automation, install step or interactive agent session adds, edits or extends a row. The automation profile denies edit access to the file. The helper holds a row whose `approved_by` is empty, whose dates do not parse, or that sits outside the `## Releases` section. It does not prove who wrote a row: that rests on the deny rule above. Pass `--owners <name,...>` so a row signed with any other name is held too, and the brief says so.
- **A release never replaces the other gates.** The harness permission mode, the send and publish hooks, suppression lists, caps, quiet hours and the budget gate still apply. The release and the permission both have to say yes.
- **Credentials have no release.** No row ever lets an automation create an account, enter a password, accept terms or pass a captcha.
- **Engagement on platforms that flag automation stays held.** On LinkedIn the helper uses an allowlist: a file can release only `publish` and `post` of the owner's own content. Every other verb (comment, reply, like, follow, connect, invite, endorse, message, dm, inmail, send, and any plural or synonym) is held whatever the file says; handle each through a packet, by hand. A channel counts as LinkedIn when its name contains `linkedin` or `lnkd` (also after dropping `-`, `_`, `.` and spaces, so `linked-in` and `linked in` count), or starts with `li-`, `li_` or `li.`. Treat other community and owned-social engagement the same way unless the platform's rules explicitly allow automation.

## File

`.agents/RELEASES.md` (or any path passed with `--file`). Only the table under the `## Releases` heading is read; examples elsewhere in the file are ignored. Lines inside an HTML comment (`<!-- ... -->`, one line or many) or a fenced code block (```` ``` ```` or `~~~`) are never read, as rows or as headings, so commenting a row out closes it. A comment or fence left open anywhere holds every row in the file. Write a literal pipe inside a cell as `\|`; a row whose cell count differs from the header is held.

```markdown
# Releases

Only the owner writes this file. Every channel not listed here is held.

## Releases

| channel | action | since | expires | caps | approved_by |
|---|---|---|---|---|---|
| blog-acme | publish | 2026-09-05 | 2026-12-31 | 1 per day, drafts that passed the content gates only | owner |
| directory-listings | submit | 2026-09-05 | | free forms only; any form asking for a card stays held | owner |

## Examples (not releases)

| channel | action | since | expires | caps | approved_by |
|---|---|---|---|---|---|
| email-own-mailbox | send | 2026-09-05 | | only to people already in my ledger, from a card I ticked | owner |
| paid-search | spend | 2026-09-05 | | existing campaigns, daily budget up to the cap in my strategy file, never a new campaign | owner |
```

| Column | Rule |
|---|---|
| `channel` | A stable name for one destination on one account (not a whole platform) |
| `action` | One verb: `publish`, `post`, `send`, `submit`, `spend`, `delete`. One row per verb. The helper holds any other word as an unknown action |
| `since` | First valid day (ISO date). Before it the channel is held |
| `expires` | Optional last valid day. Prefer an expiry; an open-ended release is reviewed at least quarterly |
| `caps` | The conditions in plain words: volume per run or day, allowlist, content gates that must have passed. The automation enforces them before acting and records them on the packet |
| `approved_by` | Who released it. Empty, a dash-only cell (`-`, an en or em dash) or a placeholder (`tbd`, `pending`, `none`, `n/a`, `?`) means held; with `--owners`, a name outside that list means held |

## How the automation uses it

1. Before a gated action, ask the helper: `python3 scripts/queue.py released <channel> <action> --owners <owner>` (exit 0 released, exit 1 held, with the reason).
2. Held: stage the packet as usual and stop at the approval step.
3. Released: still write the packet (what, target and read-only evidence, preview, rollback, caps), check the row's caps against this item, then apply, read back from the target system and move the packet to `applied/` with `approved_by: release <channel>/<action>` and the row's date. If any cap cannot be checked, treat the item as held.
4. Every released action appears in the run record and in the next brief under what went out, so nothing goes out that the owner cannot read about the next morning.
5. On an incident (a complaint, a wrong publish, a cap breach) the automation does not edit the file; it holds that channel for the rest of the run and escalates. The owner removes or narrows the row.
