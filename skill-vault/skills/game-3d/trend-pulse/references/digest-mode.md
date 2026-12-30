# Digest mode

A repeated briefing (daily news, weekly topic watch, release digest) that must not repeat itself or pad with stale items. All bookkeeping goes through `scripts/digest_state.py` and one state file per digest.

## Setup (once per digest)

1. Agree the scope: topics or interest areas, sources (feeds, release pages, changelog pages, search queries), freshness window (default 7 days), target items per area, delivery location (a file path; any send or post step needs the user's explicit approval at setup and is not part of this skill).
2. `python3 scripts/digest_state.py init --state <digest-dir>/state.json --name <digest-name>`.
3. For scheduled runs, use the host scheduler or the automation methods; this skill only defines what one run does. If the user keeps asking the same question by hand, suggest the scheduled digest explicitly.

## One run

1. Take today's date from the system clock (`date +%Y-%m-%d`); never guess it.
2. Per area, loop: search or read a source, collect candidates, then verify. Stop the area when any of these fires:
   - the target item count is reached;
   - about 5 searches have been spent on the area;
   - 2 consecutive searches surface nothing new after deduplication (write the "no significant news" block);
   - the run's overall fetch budget is used up.
3. Write candidates to a JSON file (format in the script docstring) with every source and its tier:
   - tier 1: official or primary record (vendor announcement, release page, regulator, court record);
   - tier 2: established publication or industry outlet;
   - tier 3: community post, personal blog, unverified account (needs a tier 1 or 2 cross-reference).
4. `python3 scripts/digest_state.py check --state state.json --candidates cand.json --today <date>`. The verifier rejects, it never softens:
   - publication date older than the freshness window, in the future, or not verifiable;
   - fewer than 2 independent sources (distinct hosts), unless `--allow-primary-single` is set for release or changelog digests and a tier-1 source exists;
   - only tier-3 sources;
   - already covered in the last 3 delivered runs (URL first, title similarity as fallback), unless the candidate is a material update.
5. A material update is new data, a resolution, an escalation or a reversal. Set `"material_update": true`; the kept item is prefixed `Update: ... (first covered <date>)`. Items older than the last 3 runs may return if still developing.
6. Changelog pages: save the page as plain text and run `python3 scripts/digest_state.py sections --state state.json --page-url <url> --text page.txt`. Report only new or changed date sections, with their most relevant bullets (features, behaviour changes, deprecations; skip minor fixes unless important). The split rule (date-only lines, optional `#` heading) must stay the same across runs, or every section looks changed.
7. Write the digest file, then deliver it.
8. Only after a successful delivery: `python3 scripts/digest_state.py commit --state state.json --delivered kept.json --today <date>`. A failed delivery leaves the state untouched, so the same items are retried next run. Append a run log line: sources checked, items kept, items rejected with reasons, failures.

## Blocks for special cases

No recent news in an area:

```markdown
### <Area>
**No significant news in the last <N> days.** <Searches run: n.>
Last known development: <date and item, only if it came from this run's sources; otherwise omit>.
```

Single source, cannot be verified:

```markdown
### <Item>  (unverified, confidence: low)
Original source: <url> (tier <n>)
What is stated: <claim>
What is not confirmed: <specific claims>
Recommendation: monitor for independent confirmation before acting.
```

Conflicting reports:

```markdown
### <Item>  (conflicting reports, confidence: medium)
Perspective 1: <summary> - <source, tier>
Perspective 2: <summary> - <source, tier>
Agreement: <...>   Disagreement: <...>
```

Never fill an empty area with older or invented news.

## Digest file frontmatter

```yaml
---
type: digest
date: YYYY-MM-DD
window_days: 7
items: 12
dedup_urls: ["https://primary-source-of-each-item"]
---
```

Each item: headline, one-paragraph summary, why it matters, sources with tier and publication date, confidence.
