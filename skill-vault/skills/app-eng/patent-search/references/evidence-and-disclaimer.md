# Evidence discipline, search log and disclaimer

## Source discipline

- Cite only documents returned by this session's queries. Anything from memory is labelled `[Not from search: reference information]` and excluded from counts and verdicts.
- Prefer official patent office records (registers, file wrappers, legal status, assignment records) when the answer matters; free search engines and aggregators are convenience indexes and are labelled secondary.
- Before running any API query, check the current documentation for endpoint names, field paths, parameters and rate limits; they change. Do not reuse an old query blindly.
- One query per second across all sources combined; confirm each response before the next. On failure wait 3 s, retry once, log it. Three consecutive failures: stop and tell the user.
- Detect plan limits (free tiers, per-IP throttling) and state them in the log.

## Keys and secrets

API keys live only in environment variables or a secret manager. Never put them in files, commands that echo them, logs or reports. `scripts/search_log.py` refuses values that look like credentials.

## Four layers in every report

Keep these apart; never merge them into one sentence:

1. **Official record facts:** what the register or document says (number, dates, status, recorded assignee, claim text), with source and retrieval date.
2. **Inferred analysis:** claim mapping, relevance, risk level, your reasoning.
3. **Secondary-source matches:** hits seen only in a convenience index, not yet confirmed in an official record.
4. **Unresolved gaps:** records not found, statuses not confirmed, languages not covered, non-patent literature not searched.

Assignment records show recorded transfers (conveyance, execution date, recordation date, parties). They are not a conclusion about current legal ownership; if ownership is material, flag it for counsel.

## Search log

Every run keeps a dated log with the exact query text. Use the script:

```bash
python3 "$SKILL_DIR/scripts/search_log.py" start  --log "$TMPDIR/patent-run.json" --scenario fto --subject "<one line>"
python3 "$SKILL_DIR/scripts/search_log.py" search --log "$TMPDIR/patent-run.json" --source family-db --query '<exact query>' --filters '<filters>' --results 37
python3 "$SKILL_DIR/scripts/search_log.py" fail   --log ... --source ... --query '...' --error "HTTP 429"
python3 "$SKILL_DIR/scripts/search_log.py" cite   --log ... --number US10000000B2 --source family-db --kind official
python3 "$SKILL_DIR/scripts/search_log.py" status --log ...        # markdown table + three counts; exit 1 = STOP
```

Log table columns: number, date (UTC), source, exact query, filters, results, status. Three counts: queries sent, documents received, documents cited. Add notes for skipped steps (for example "citation graph skipped: no key; manual citation review recommended"), plan limits and the attorney-status answer.

## Disclaimer

**Mandatory (novelty, FTO)**: in the executive summary, the strategy section and the search log section, without paraphrasing the substance:

> **Legal disclaimer:** This document is a technical search signal, not legal advice. The verdict (<verdict>) is a technical assessment based only on the documents found in this session's searches. Patent novelty and freedom-to-operate determinations have legal consequences and require qualified counsel.
>
> Before any filing, launch or licensing decision: consult a registered patent attorney in the relevant jurisdiction(s); give them this report as starting material for their independent verification and opinion. Their communications may be privileged; this report is not, and it may be discoverable in litigation.
>
> Limits of this search: documents not indexed in the queried sources (especially recent applications), unexpected classifications, non-patent literature and products, and languages not covered may contain relevant art. Rules on grace periods, novelty and equivalents differ by jurisdiction.

**Reminder (landscape, diligence, invalidity)**: in the search log section, and recommended in the strategy section:

> **Reminder:** This document is a technical search signal. Consult a patent attorney before acting on it.

The disclaimer stays even when the requester is an attorney; the report can outlive the original reader. Authority comes from rigour (claim text, family resolution, classification follow-up, logs), not from omitting limits.
