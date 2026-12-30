---
name: patent-search
description: "Patent research bound to a scenario: novelty, freedom to operate (FTO), landscape, acquisition diligence or invalidity prior art; claim charts, patent family resolution, dated search log. TR: patent araştırması, önceki teknik, serbest kullanım, istem tablosu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Patent search

Run patent research that is committed to one scenario before the first query, maps claims element by element, resolves families, keeps official facts apart from inference, and ends with a verdict backed by a dated, verbatim search log. It produces a technical search signal, never a legal opinion.

## When to use

- "Prior art search for <invention>", "can we patent this?", "is this novel enough to file?"
- "Freedom to operate for <product> in US and EP", "will this patent block our launch?"
- "Who patents in <technology>?", "patent landscape", top filers, filing trends.
- Acquisition or licensing diligence: "does <target> really own these patents?"
- Invalidity or opposition: "find prior art against <patent number>".
- Building or checking a claim chart for a specific patent against a product or reference.

## When not to use

- Trademarks, copyright or trade secrets: different registers and tests; flag at intake and stop.
- Deciding whether to file, whether a patent is valid or whether you infringe: that is a legal opinion for a patent attorney; this skill prepares their material.
- Scientific literature reviews without a patent question: literature-review. Looking up one paper by DOI: open-data-lookup.
- IP clauses in a contract (assignment, licence-back): contract-review.

## Requirements

- Web access to public patent databases: a national or regional office full-text database, a worldwide family and legal-status database, the international (PCT) database, a free public patent search engine, and the relevant office assignment register for diligence. No paid service is required.
- `python3` (standard library only) for `scripts/scenario_router.py`, `scripts/family_resolver.py`, `scripts/search_log.py`. No network calls in the scripts.
- Optional: a citation-graph API key (free tiers suffice) in an environment variable, never in files or logs. Without it, the citation section says "manual citation review recommended".
- Optional: pandoc or the docx method for a Word copy; default output is Markdown.

## Steps

1. **Intake, one question at a time.** Invention (or target number or entity), scenario, jurisdictions (FTO, landscape, diligence), known art, risk tolerance and attorney status (novelty, FTO). Questions, rejection of vague answers and out-of-scope topics: [references/scenarios.md](references/scenarios.md#intake-one-question-at-a-time-stop-after-the-last-applicable-one). Do not start searching without a scenario; never reopen intake once searching starts.
2. **Fix the plan.**
   ```bash
   SKILL_DIR=<directory containing this SKILL.md>
   python3 "$SKILL_DIR/scripts/scenario_router.py" --scenario fto --jurisdictions US,EP --risk strict --known-art none
   ```
   It returns the query plan, filters, ranking rule, verdict scale and rule, the legally relevant date and the output emphasis; it rejects FTO without jurisdictions and invalidity without a valid target number.
3. **Open the log** before the first query: `python3 "$SKILL_DIR/scripts/search_log.py" start --log "$TMPDIR/patent-run.json" --scenario <s> --subject "<one line>"`. Record every query with its exact text, filters and result count (`search`), failures (`fail`) and every cited document (`cite`). Usage and rules: [references/evidence-and-disclaimer.md](references/evidence-and-disclaimer.md#search-log).
4. **Search in a separate context when the plan has more than about 5 queries.** Spawn a general-purpose subagent with the plan, the log path and the source discipline rules; it runs the queries sequentially (one per second across all sources, retry once after 3 s, stop after 3 consecutive failures), logs each one, and returns only a compact hits JSON (number, title, applicant, family id, priority number, the four dates, jurisdiction, status, classes, claim 1 text). Smaller plans run inline. Use keyword, classification, citation and assignee approaches together.
5. **Classification follow-up.** After the first round, take the dominant CPC (or IPC) class of the top 5 hits and run one class-restricted query per dominant class ([references/classification-follow-up.md](references/classification-follow-up.md)). Never skip it to save a query.
6. **Resolve families.** `python3 "$SKILL_DIR/scripts/family_resolver.py" hits.json --format json > "$TMPDIR/families.json"`. Work with families, not raw hits; verify every heuristic grouping it lists.
7. **Verify status and dates.** For every candidate, confirm legal status (in force, pending, expired, lapsed, revoked, under challenge) and the four dates in an official record; use the date that matters for the scenario ([references/scenarios.md](references/scenarios.md#date-discipline)).
8. **Analyse claims.** Pull the granted independent claims (latest published claims for pending applications, marked so) and build claim charts with the all-elements rule ([references/claim-analysis.md](references/claim-analysis.md)). For the top five risk or knock-out candidates, have a second subagent chart them independently from claim text only; disagreements become "unclear" and a counsel question.
9. **Verdict.** Apply the scenario's verdict rule from the router output. Fewer than 3 relevant hits is reported as "niche art or a genuine gap", never padded. Never state a verdict without claim-text evidence.
10. **Write the output** with [references/output-format.md](references/output-format.md): 8 sections, emphasis per scenario, official facts / inference / secondary matches / gaps kept separate, disclaimer placed per scenario (mandatory text for novelty and FTO). Close the log (`search_log.py close`) and paste `search_log.py status` into section 8.

## Verification

- `search_log.py status` exits 0 (no STOP), shows queries sent, documents received and documents cited, and every cited document in the output appears in that log.
- The log contains the classification follow-up query and every query's exact text and date.
- Known art supplied by the user appears in the results of a cold query; if not, the query set was widened and the reason logged.
- Every hit in sections 2 and 6 has status, the scenario's relevant date, and (for ranked hits) claim text or an "abstract only" mark.
- No family is counted twice (`family_resolver.py` output used); heuristic groupings were checked.
- Disclaimer appears in sections 1, 7 and 8 for novelty and FTO, and at least in section 8 otherwise.
- Script self-tests pass: `python3 -m unittest discover -s "$SKILL_DIR/tests" -v`.

## Pitfalls

- **Searching before committing to a scenario.** A novelty search reported as FTO, or the reverse, is worse than no search.
- **Analysing filed instead of granted claims**, or ranking on abstracts and titles.
- **Mixing up dates.** Priority, filing, publication and grant dates answer different questions.
- **Counting family members as separate art**, inflating the result set.
- **Keyword-only search.** Vocabulary mismatch hides the most dangerous art.
- **Including expired or abandoned patents in FTO risk**, or forgetting pending applications that can still grant.
- **Treating assignment records as proof of ownership.** They show recorded transfers; ownership conclusions go to counsel.
- **Citations from memory.** Anything not returned by this session's queries is labelled and excluded from counts.
- **Inventing citation data** when no citation source is available.
- **Design-around advice without "for counsel review".**
- **Leaking keys.** API keys only in environment variables; the log script refuses credential-like strings.

## References

- [references/scenarios.md](references/scenarios.md): why the scenario matters, intake questions, per-scenario strategy and verdict rules, date discipline, error handling.
- [references/classification-follow-up.md](references/classification-follow-up.md): CPC and IPC, the follow-up procedure, examples, anti-patterns.
- [references/claim-analysis.md](references/claim-analysis.md): granted-claims and all-elements rules, status and territory, claim chart template, second independent check, completeness checks, portfolio strength.
- [references/evidence-and-disclaimer.md](references/evidence-and-disclaimer.md): source discipline, keys, four evidence layers, search log usage, disclaimer texts.
- [references/output-format.md](references/output-format.md): 8-section output and pre-delivery checks.
- `scripts/`: `scenario_router.py`, `family_resolver.py`, `search_log.py`; `tests/` for all three.
