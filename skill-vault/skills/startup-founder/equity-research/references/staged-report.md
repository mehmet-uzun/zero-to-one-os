# Staged long reports and earnings updates

Use this when: the user wants an institutional-length initiation-style report (tens of pages, charts, a model) or a post-results update on a company already covered. Both reuse the Standard workflow; this file adds the staging, the prerequisite checks and the freshness rules that keep long work from silently inventing its own inputs.

## 1. Staged pipeline for a long report

| Stage | Output (only this) | Prerequisite to verify before starting |
|---|---|---|
| 1. Company research | Research document (markdown): business, history, management, products, industry, competitors, market size, risk register | Company identity resolved (Stage 0) |
| 2. Financial model | Workbook built with the financial-modeling library method (historicals, projections, scenarios, DCF inputs) | Historical financials obtained from filings, or provided by the user |
| 3. Valuation | Valuation document plus valuation tabs in the stage-2 workbook: DCF with sensitivity, comparables with quartile statistics, valuation range | Stage-2 workbook exists and contains projections and DCF inputs |
| 4. Charts | Chart files with an index, generated from the stage 1-3 outputs | Stages 1-3 complete |
| 5. Assembly | The final report document | Stages 1-4 complete and verified |

Rules:

- **Verify prerequisites with a checklist before each stage.** List each required input and whether it exists; if any is missing, stop and say which stage must run first. Never fill a gap with placeholder content, a guessed figure, an approximate chart or a "this section would include" sentence.
- **One stage at a time when the user is reviewing.** Deliver the stage output, let the user check it, then continue. Run stages back to back only when the user explicitly asks for the whole pipeline, and still run each stage's checklist.
- **Deliver only the specified outputs.** No extra "completion summaries", "next steps" notes or quick-reference files.
- **Numbers must match across stages.** The final report's figures equal the model's; re-run `scripts/lint_report.py` on the assembled report and reconcile any mismatch to the workbook.

## 2. Earnings-update mode

A short report on the latest quarter for a company already analysed: what is new, beat or miss, what changed in estimates and in the thesis.

**Freshness gate (before anything else)**

1. Write today's date in the working notes.
2. Search for the company's latest results release; do not rely on remembered results.
3. Confirm the release date is within the last three months; if it is older, search again for a newer one.
4. Confirm the earnings-call transcript date matches the release; a mismatched transcript belongs to another quarter.
5. Record the line: "Results for Q_ FY__ released DD-MMM-YYYY; transcript of DD-MMM-YYYY; events checked to DD-MMM-YYYY."

**Content**

- Lead with beat or miss on each key metric against the stated expectation (consensus or guidance), quantified ("revenue 3% above guidance midpoint"), with the expectation's source and date.
- Explain why results differed: segment, geography, price versus volume, margin bridge.
- Guidance: new versus prior, both cited.
- Estimate changes: old versus new, and why.
- Thesis impact: which assumptions in the thesis moved (if a living thesis file exists, update it with the investment-thesis library method).
- One to three summary tables only; no full statements.

**Citations**

Every figure and table carries its source: the results release, the interim report or filing with its date, the transcript with its date, the presentation. Where the output format supports it, make each source a clickable link to the primary document (for US filers, the EDGAR document URL from `references/filings-access.md`), and end with a sources list.
