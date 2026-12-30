# Bulk mode: backfill an archive

Use when more than about 20 items are waiting, or the import spans several sessions or workers: years of bookmarks, an export from another notes app, a downloads folder, a chat archive. Cost and quality both go wrong quietly at this scale, and order matters: later sources should update pages that earlier ones created.

## Rules

- Oldest first. Run it the other way and every old source arrives as a contradiction against a page that already holds the final answer.
- No full run before a trial passes the owner's bar.
- Progress lives in a manifest built from the files on disk, never in memory, a counter, or a sub-agent's "done".
- One checkpoint per batch: index, log, manifest, commit.

## Steps

1. **Triage before ingesting.** Read titles and first paragraphs. Sort into ingest, keep in raw only, and delete suggested (the owner decides deletions). Most archives are half dead links and things saved and never opened.
   Write down the import's schema in `ingest-runs/<name>/README.md` before the trial: which page template each item becomes, where it is filed, which entity and concept pages it updates, and the dedup key (origin plus the item's id in that origin). The dedup key only makes re-runs idempotent; the same idea arriving from a different origin is still caught by the resolution step of the normal ingest.
2. **Size check.** Over about 200 items, propose a filter (date range, folder, tag, minimum length) before quoting the cost of the whole archive.
3. **Copy into raw/** under date-prefixed names, redacting before the first write where needed (`redact.py`). Group by kind or origin folder; the first folder level under `raw/` becomes the manifest group.
4. **Build the manifest:**

   ```bash
   python3 SKILL_DIR/scripts/ingest_source.py manifest --vault . --out ingest-runs/<name> --scope raw/<folder>
   ```

   `manifest.json` is the truth (`pending` -> `ingested` -> `linked`, each derived from the source pages on disk); `MANIFEST.md` is a rendered view. Re-run it at the start of every session that touches the import. It never decides "done" by counting the output folder.
5. **Trial: 5-10 diverse items.** Pick a clean one, a messy one, one with many entities, a minimal one and an edge case (odd format, missing fields). Ingest them with the normal steps. Read every page the trial produced; a flaw let through here repeats in hundreds of pages. Write the owner's feedback to `ingest-runs/<name>/feedback.md`, fix, and re-run the same items until the owner says it is good.
6. **Climb the ladder:** batches of 10, with a go-ahead after the first batch, then at 100, at 500 and before the rest. Spot-check ten pages at each rung.
7. **Per batch:** read all of its sources first, collect the entities and concepts across the batch, run one resolution pass against the index, then write pages in one pass. Then checkpoint:

   ```bash
   python3 SKILL_DIR/scripts/update_index.py --vault .
   python3 SKILL_DIR/scripts/append_log.py --vault . --op ingest --title "Backfill <name> batch <n>/<total>" --detail "<range>: <n> sources, <n> new pages, <n> updated, <n> links"
   python3 SKILL_DIR/scripts/ingest_source.py manifest --vault . --out ingest-runs/<name> --scope raw/<folder> --note "batch <n>: <range>"
   git add wiki ingest-runs/<name> && git commit -m "backfill <name>: batch <n> (<range>)"   # if the vault is a git repo
   ```

8. **Report each batch:**

   ```
   Batch <n>/<total>: <range>
   Ingested: <n> sources -> <n> new pages, <n> updated, <n> links
   Skipped: <n> (reason)
   Running total: <n> of <n>
   Next batch: <what it contains>
   ```

9. **Log failures** one line each in `ingest-runs/<name>/failures.md` (item id, what went wrong, a short snippet). A failure class seen twice is a fix to the method or the template, then a re-run of the affected items, not a hand edit of each page.
10. **Finish with a full upkeep run** (knowledge-vault-curator, full mode). Large imports always leave orphans and near-duplicates.

## Parallel workers

Only with disjoint shards, because the manifest is a plain file with no locking:

```bash
python3 SKILL_DIR/scripts/ingest_source.py manifest --vault . --out ingest-runs/<name> --scope raw/<folder> --shards 3
```

- Each worker receives its own shard's item ids and nothing else; no worker scans the manifest for "any pending item".
- Workers write source pages only and return proposed edits for shared concept and entity pages; the main session applies those serially, so two workers never edit one page.
- Workers do not edit `manifest.json`, `index.md` or `log.md`. The main session re-runs `manifest` to verify each worker's output on disk before counting it.
- At most about three heavy sub-agents at a time.
