---
name: launch-unit-economics
description: "Use before launching a product or service: per-unit contribution after KDV/VAT, break-even per day, 12-month ramp, cash needed, payback, sensitivity, TRY or USD. TR: lansman birim ekonomisi, başabaş noktası, açılış sermayesi, kaç ayda geri döner."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Launch unit economics

Work out, before money is spent, what one unit earns after tax and variable cost, how many units a day break even, what year 1 looks like month by month, how much cash the launch needs and when the startup spend comes back. Every number traces to a labelled input; missing input is refused, never guessed.

## When to use

- A new shop, food business, product line, online store or service is being planned and the user asks "is this profitable", "how much do I need to open", "break-even", "when do I earn it back".
- A founder workflow needs `numbers.json` and `numbers.md` (stage numbers of founder-validation).
- Prices are in TRY with KDV, or in USD with US sales tax or EU/UK VAT, possibly with imported (USD) cost lines.

## When not to use

- Subscription or SaaS health (MRR, churn, LTV/CAC) from actuals: saas-unit-economics.
- Which sales or distribution channel makes money (direct vs partner, cost-to-serve): sales-channel-economics.
- An investment or spend decision (NPV, IRR, lease vs buy, comparing options): capital-allocation.
- A revenue forecast from history or pipeline: revenue-forecast.
- Customs duty and landed cost of an import: gumruk-maliyet or the customs method; enter its result here as a cost line.

## Steps

1. **Pick the unit and model.** One sale = one unit (cup, order, job). Check [references/revenue-model-types.md](references/revenue-model-types.md); hand subscriptions to saas-unit-economics.
2. **Set currency and tax.** `currency` TRY, USD or auto with `market` and `segment`. Defaults and the confirm rule are in [references/tax-currency.md](references/tax-currency.md): TRY gives KDV 20% (B2C included, B2B excluded; 10% and 1% selectable), US gives sales tax 0, EU/UK VAT needs the user's rate. Any cost line in another currency needs `fx` with `as_of`.
3. **Gather inputs with labels.** Write the input JSON (shape: [assets/example.tr.json](assets/example.tr.json), [assets/example.us.json](assets/example.us.json)): `price` or `skus` (weighted mix), `variable`, `fixed_monthly`, `startup`, `days_per_month` (one number or 12), `capacity_per_day`, `plan_per_day` or `ramp_per_day` (12). Label every line `measured`, `quote`, `comparable` or `estimate` ([references/provenance-ladder.md](references/provenance-ladder.md)). Ask the user for what only they know (rent quote, wages); do not fill gaps. Use the price from `pricing.json` if it exists.
4. **Run it.**
   ```bash
   python3 scripts/unit_economics.py inputs.json --out-dir founder/<slug>
   python3 scripts/unit_economics.py inputs.json --json
   python3 scripts/unit_economics.py inputs.json --json --price 108 --volume 0.8
   ```
   Output: `numbers.json` (schema `launch-unit-economics/1`) and `numbers.md`. Exit code 2 means refused input; read the message and ask. `--out-dir` will not overwrite an existing `numbers.json`; move the old files to `_versions/` or pass `--force`.
5. **Read the result.** Contribution and margin from the net price; `tax_collected` is a separate line, never revenue. `cumulative` starts at minus the startup spend; `payback_months` is the first month it reaches zero, `null` if not within 12; `cash_needed` is the deepest point. Sensitivity: base, price -10%, volume -20%, variable cost +15%, and fx +15% when currencies are mixed. Capacity caps the monthly units.
6. **Write the note at the top of numbers.md**, plain words, every figure from the tool: the margin and contribution per unit; the line to watch (the sensitivity case that hurts most); cash needed; three ways to improve the result, each with the what-if run that proves its size; whether money conditions in `conditions.json` are met.
7. **Hand on.** The plan compiler reads `numbers.json`; thin margin goes to pricing-and-offers; imported lines to the customs method.

## Verification

- `python3 scripts/test_money.py` and `python3 scripts/test_unit_economics.py` pass.
- `numbers.json` has exactly the schema keys; `red_flags` read and each one answered in the note.
- Every number in the note appears in the tool output or names its input.
- Tax rate and fx rate carry `as_of`; the note tells the user to confirm the tax rate with an accountant.

## Pitfalls

- Using the KDV-included price as revenue. The tool splits it; do not add tax back in the note.
- Month 1 at plan volume. The ramp is where plans fail; sanity-check it against capacity and any panel or test result, and label it `estimate`.
- Entering a USD cost as TRY "roughly". Give the currency and an fx rate with a date.
- Payroll without employer contributions (SGK in Turkey).
- Treating simulated buyer results or estimates as customer evidence.
- Treating this as financial, tax or legal advice. It is not; say so once.

## Requirements

Python 3 standard library only. No network, no paid service.

## References

- [references/tax-currency.md](references/tax-currency.md): currency, KDV, VAT table, US sales tax, fx, imports.
- [references/provenance-ladder.md](references/provenance-ladder.md): source labels and rules.
- [references/revenue-model-types.md](references/revenue-model-types.md): which models fit and how to map them.
