# Optional passes

Run only the passes the task names. Each returns a short section of the report; none deletes anything.

## Graph reading

`VH graph` gives the numbers; say what they mean for answering questions.

| Signal | Healthy | What it means |
|---|---|---|
| Orphan rate | under 5% | Orphans are unreachable by following links; answers miss them |
| Average degree | rises slowly as the vault matures | Low degree means retrieval reaches little in a few hops |
| Components | 1 main component holding most pages | Islands are topics the rest of the vault cannot reach |
| Hubs | a few, each one coherent idea | A hub with unrelated inbound links has swallowed several ideas: split candidate |
| Bridges | few, well-written | Pages that alone connect clusters; if one is wrong or archived, clusters fall apart |
| Clusters | named by their tags | What the vault is actually about, often different from what the owner says it is about |

Never report page count or word count as health. Both rise whether the vault improves or not.

## Metrics trend

`VH metrics --append` records one dated line (orphan rate, average degree, components, stale-concept rate) and prints the change since the last line. Interpret only what moved. Page count and orphan rate rising together means ingest stopped linking new pages; say it explicitly. Recommend at most one thing to fix ("Watch:"). A stable number needs no commentary.

## Privacy

Find and report; delete nothing.

1. `python3 INGEST_DIR/scripts/redact.py --scan <V>/wiki <V>/raw <V>/.obsidian --json`: secret-shaped strings and personal data by format. It never prints the secret.
2. Read for what formats miss: other people's private information (health, money, things said in confidence), material under confidentiality obligations.
3. Check where the vault is synced: `git -C <V> remote -v`. Whether a remote is public cannot be known offline; report the remote URL host and ask the main session.
4. Report by severity, naming file and type only:

   ```
   Critical: <credentials: file, type; must be removed from history and rotated>
   High: <other people's private information>
   Review: <material the owner should decide about>
   Remote: <none | host> - <verdict or question>
   Also remove with it: <wiki pages derived from the flagged raw file>
   ```

Redaction after ingest is unreliable: the material has already spread into concept pages and links. List those derived pages.

## Consolidation (loop until dry)

Turns many related source and concept pages into synthesis pages.

1. Scope: the pages updated in the period, or one cluster.
2. Pass: read a batch, list candidate principles or patterns, each with the pages that support it.
3. Completeness check: any in-scope page not yet read? Any theme in three or more pages no synthesis captures? If yes, run another pass.
4. Stop when two passes in a row find nothing new, or at five passes.
5. A principle with no supporting page is dropped, not published. Each synthesis carries a status: emerging (one or two supports), working (several), stable (several, over time, no open contradiction).
6. Write synthesis pages only in apply mode or when the task explicitly allows writing; otherwise return them as proposals. Processed pages get `consolidated_in: [<synthesis key>]`.

## Periodic review

A review reports on the vault, not on the agent's activity.

1. Diff the period: new and updated pages from `log.md` and `updated` dates.
2. Where attention went: clusters that gained the most links.
3. Unresolved: contradictions and open questions recorded in the period, each linked.
4. Thin spots: pages linked often but thin in content; gaps that keep being linked.
5. At most three next steps, each tied to a page.

```
## Week of <date>
Added: <n> pages, <n> sources ingested
### Where your attention went
### Unresolved
### Thin spots
### Next
1. <action tied to [[page]]>
```

If the period produced nothing worth reporting, say so in one line. Keep it under a page.

## Changed my mind

From superseded claims and dated contradictions, per topic:

```
## <topic>
Was: <claim> (<source>, <date>)
Now: <claim> (<source>, <date>)
What moved it: <evidence>
Firmness: <what would move it again>
## Still unresolved
<contradictions with no current position>
```

A corrected factual error is not a change of mind; a conclusion revised on better evidence is. Never present the newer source as right because it is newer. Nothing changed: one line.

## Forgotten pages (Hot/Cold)

`VH tiers --window 30 --focus-days 7`: Hot pages have inbound links or were edited within the window (opening does not count); Cold pages have neither. The command lists Cold pages most related to what was edited recently, grouped by folder. Report the top few per folder with why each might matter now. These are suggestions to link or revisit, never deletion candidates.
