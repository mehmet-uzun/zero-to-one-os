# Output format

Default output is Markdown: `patent_<subject-slug>_<scenario>_<YYYY-MM-DD>.md`. A Word file is optional (convert the reviewed Markdown with pandoc or the docx method); if conversion fails, keep the Markdown and the raw hits JSON so no work is lost. Section depth follows the scenario's emphasis from `scenario_router.py`.

```markdown
# Patent search: <subject>
Scenario: <novelty | FTO | landscape | diligence | invalidity>  |  Date: YYYY-MM-DD  |  Jurisdictions: <list or worldwide>
Prepared from searches run on <date range>; see section 8.

## 1. Executive summary and verdict
Verdict: <scale value>  (rule applied: <one line>)
- Key finding 1
- Key finding 2
- Key finding 3
<Disclaimer: mandatory text for novelty and FTO>

## 2. Closest documents (ranked)
| Rank | Publication (family) | Applicant | Priority / publication / grant | Status | Elements covered | Why relevant |
|---:|---|---|---|---|---|---|
For each top hit: independent claim 1 verbatim (marked "abstract only" if claims were not retrievable) and 1-2 sentences of rationale.

## 3. Landscape or portfolio
Landscape: top 10 filers by family count, 10-year publication trend, dominant classes.
Diligence: portfolio table (family, members, jurisdictions, status, expiry, recorded owner, chain gaps).
Other scenarios: dominant classes only.

## 4. Citation signals
Foundational families (high forward citations), recent citation activity. Without a citation source: "Manual citation review recommended; no counts given."

## 5. Geographic coverage
Family members by jurisdiction for the top hits (FTO, landscape, diligence). Skip for novelty and invalidity.

## 6. FTO flags (FTO only)
| Patent | Jurisdiction | Claims at issue | Status and expiry | Risk (HIGH/MEDIUM/LOW) | Claim chart | Mitigation for counsel |
Pending applications in the same space, listed separately.

## 7. Strategy and recommendations
Novelty: claim differentiation points. FTO: design-around options and jurisdiction plan. Landscape: who to watch, entrants. Diligence: red flags and ownership questions. Invalidity: per-claim map of the strongest art.
<Disclaimer or reminder>

## 8. Search log
Three counts, the query table from search_log.py, sources and plan limits, failed steps, skipped steps, attorney-status answer.
<Disclaimer (mandatory scenarios) or reminder>
```

Checks before delivery:

- Every cited document appears in the log as received from a query in this session.
- Every hit shows the right date type for the scenario and its status.
- Families are resolved (`family_resolver.py`); no family counted twice.
- The classification follow-up appears in the log.
- Disclaimer placement matches the scenario.
- If a Word file was produced: `python3 -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).testzip()" output.docx` prints nothing, and all 8 headings are present.
