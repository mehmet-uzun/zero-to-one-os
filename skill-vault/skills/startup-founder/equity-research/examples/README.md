# Worked examples, gold-standard reference analyses

These are **illustrative exemplars**: complete analyses the skill is meant to
produce, written so a new run can see the target quality rather than infer it
from the template alone. Read them alongside `references/12-report-template.md`
(structure), the template shows the *shape*, these show the *bar*.

**Every company here is fictional and every figure is invented.** That is
deliberate: it lets the numbers be internally consistent and freely shown
without any risk of presenting fabricated data about a real company as if it
were sourced. In a real analysis the same citations (`[FY26 AR, p.112]`) must
point at real documents, and the non-negotiables, never invent a number,
document-first sourcing, the recency gate, apply in full. **Do not lift any
figure from these files into a real analysis.**

Both examples are set in an Indian reporting context (INR crore, Ind AS, local
disclosure forms such as the CARO annexure and the quarterly shareholding
pattern); read them with `references/markets/india.md`. The method itself is
market-neutral: for another market, swap in that market's documents and units.

| File | Mode | What it demonstrates |
|---|---|---|
| `standard-analysis-example.md` | Standard | The full workflow on a (fictional) FMCG franchise: sector playbook and suppressed metrics, DuPont, working-capital and cash-conversion analysis, a document-sourced data-quality note with source tiers, a sector-relative scorecard with the gate disclosure, `valuation.py` output (EV bridge, trailing multiples, reverse-DCF implied growth, scenario table), a genuine bear case, and observable invalidation triggers. Passes `scripts/lint_report.py`. |
| `fixtures/synthetic-annual-report-excerpt.md` | Input | Fictional annual-report extracts with planted abnormalities (qualified opinion, going-concern note, auditor annexure exceptions, related-party advance, pledge trend): practice input for Forensic mode. |
| `forensic-analysis-example.md` | Forensic | A forensic read of the `examples/fixtures/synthetic-annual-report-excerpt.md` extracts (fictional Acme Agro): the F0-F5 runbook, the accruals and proof-of-cash tests, the CARO and related-party evidence, and a "can these accounts bear weight?" verdict that stops short of valuation on purpose. |

Both were checked with the bundled gates: the standard example passes
`python3 scripts/lint_report.py`, and its valuation section is the verbatim output
of `python3 scripts/valuation.py` on the same inputs.
