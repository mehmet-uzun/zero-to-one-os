# Scoring, caps and the input file

`scripts/conviction.py` turns the 28 statuses into a score and a verdict. The model assigns statuses with evidence; it never writes the verdict, and partner stances never move it.

## Formula

```
applicable = 28 - not_applicable - to_confirm
conviction = (strong_conviction * 1.0 + moderate_conviction * 0.5) / applicable * 100   (one decimal)
```

| Score | Band |
|---|---|
| 75 or more | `invest` (worth a terms conversation) |
| 50 to under 75 | `more_diligence` (promising, specific evidence missing) |
| under 50 | `pass` (too many concerns now) |

## Order of rules

1. **Absence is the finding.** Some data cannot be "unknown" at some stages, because not having it is the answer. The script turns `to_confirm` into `concern` and warns `ABSENCE_IS_FINDING:<id>`:
   - seed: `product_traction_evidence`
   - series A: `product_traction_evidence`, `biz_unit_economics`, `biz_gross_margins`, `fin_revenue_quality`
2. **Direct portfolio overlap.** If an active holding has the same sector and segment as the startup, `fit_portfolio_conflict` becomes `dealbreaker` (`CONFLICT_OVERRIDES_STATUS`).
3. **Startup-side dealbreaker** (any category except Fund Fit): `hard_pass`. Nothing below overrides it.
4. **No applicable dimension:** `more_diligence` with `ZERO_APPLICABLE_DIMENSIONS`. An empty evaluation never reads as a decision.
5. **Band** from the score.
6. **Fund Fit dealbreaker:** the fund is illustrative, so the verdict is held at `more_diligence` at most (`FUND_FIT_DEALBREAKER_CAPPED`).
7. **Coverage hold:** more than 6 `to_confirm` keeps the verdict at `more_diligence` in both directions. From `invest` it is a cap (`LOW_COVERAGE_CAP`: thin evidence cannot earn conviction), from `pass` a floor (`LOW_COVERAGE_FLOOR`: you cannot decline a company for what nobody asked), already there `LOW_COVERAGE_HELD`.
8. **Thin basis:** fewer than 8 applicable dimensions adds `LOW_CONVICTION_BASIS`. The score stays, but always show it with its denominator ("62.5% on 6 of 28").

`verdict_band` is the score band before caps, `verdict` the final one; show both when they differ.

## to_confirm, concern, not_applicable

- `to_confirm`: the deck is silent and the founder could answer. Neutral, so honest silence does not push a company to a false decline. Each one becomes a question in the follow-up list.
- `concern`: you have evidence, and it is weak. Silence that is itself evidence (no traction at a large ask, no unit economics at series A) is a `concern`, not a `to_confirm`; the script enforces the cases in rule 1.
- `not_applicable`: the dimension cannot apply (revenue quality before any revenue at pre-seed). Never use it to hide a gap.

## Portfolio overlap check

Holdings are anonymous: `{"id": "P1", "sector": "", "segment": "", "customer_segments": [], "status": "active"}`. Matching is case-insensitive on the text you give; exited holdings are skipped.

| Type | Rule | Severity |
|---|---|---|
| `direct` | same sector and same segment | blocking (rule 2) |
| `adjacent` | same sector, other segment | manageable |
| `customer_overlap` | different sector, at least one shared customer segment | manageable |

The check is only as good as the labels. Use the same words for the same segment on both sides.

## Input file

Closed key sets at every level; any other key is refused. Example: [../assets/example-input.json](../assets/example-input.json).

```json
{"schema": "investor-committee-sim/1", "stage": "pre-seed|seed|series-a",
 "startup": {"sector": "", "segment": "", "customer_segments": [], "ask_amount": 0, "currency": "TRY|USD"},
 "fund": {"thesis_sectors": [], "stages": [], "check_min": 0, "check_max": 0, "currency": "TRY|USD",
          "decision_model": "unanimous|majority|champion"},
 "portfolio": [{"id": "P1", "sector": "", "segment": "", "customer_segments": [], "status": "active|exited"}],
 "partners": [{"role": "visionary|operator|analyst", "stance": "invest|more_diligence|pass", "focus_areas": []}],
 "dimensions": [{"id": "", "status": "", "evidence": "", "question": "", "raised_by": "visionary|operator|analyst"}]}
```

`startup`, `fund`, `portfolio` and `partners` are optional. Money shows as `₺12.345,67` (TRY) or `$12,345.67` (USD); the JSON keeps raw numbers. The check range and the ask are context only; they do not enter the score, and no tax applies to them.

## Named-entity guard

The simulation never names or imitates a real person or a real fund. The script refuses (exit 2, code `NAMED_ENTITY`, nothing computed) when:

- a key such as `name`, `fund_name`, `partner_name`, `investor`, `person`, `bio`, `email` appears anywhere;
- a partner `role` or a `raised_by` is anything other than the three role labels;
- a portfolio `id` is not anonymous (`P1` to `P999`);
- any text holds a fund-like proper name (a capitalised word before Ventures, Capital, Partners, Fund, Girişim Sermayesi, Fonu and similar; generic phrases such as working capital or venture capital pass), an honorific followed by a name, a social handle, an email address or a person profile URL.

The refusal lists where the value was (`fund.fund_name`, `dimensions[3].evidence`), never the value. The text scan is a safety net, not a proof: a bare personal name in free text can slip through, so the instructions still forbid it.

## Output

JSON with `--json` (`schema`, `label`, `conviction_score`, `basis`, `counts`, `verdict_band`, `verdict`, `warnings`, `adjustments`, `dealbreakers`, `to_confirm`, `concerns`, `conflicts`, `fund`, `ask`, `partners`, `dimensions`), markdown otherwise. Exit 0 on success, 2 on invalid or refused input.
