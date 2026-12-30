# Procurement anti-patterns

Read before running the scripts. Most spend audits fail in the follow-through: a consolidation that ignores migration cost or supply risk gives back much of the paper saving.

## 1. Single-sourcing a tier-1 category without a break-glass plan

**Pattern.** Three monitoring tools become one. Three months later the survivor has a long outage and the other two are already offboarded; the team is blind for hours.

**Why.** Savings are visible and easy to add up; operational risk is not measured.

**Fix.** Before consolidating any tier-1 category, write a 72-hour break-glass plan for the survivor: the fallback supplier, who executes the switch, the expected service level, the data export path and the contractual exit. `supplier_consolidation.py` refuses tier-1 consolidation unless the survivor has `break_glass_documented: true`. Supply-chain compromises of a widely used supplier are the reason this is a hard rule.

## 2. Categorizing by supplier name instead of what was bought

**Pattern.** A supplier sells an HR module and a finance planning module; filing all of it under HR moves finance spend into the wrong class and distorts the Pareto.

**Fix.** Classify the good or service, not the provider. `spend_categorizer.py` reads `category_hint` and `description` first and uses the supplier name only as a fallback; the report shows which items matched on supplier name only.

## 3. Ignoring renewal-date clustering

**Pattern.** Twelve contracts renew in the same month. With three weeks to renegotiate twelve deals, most auto-renew unchanged.

**Fix.** Keep a renewal calendar (the consolidation plan prints one). At each renewal, choose the term length on purpose (18, 6, 12 months) to spread the calendar for good.

## 4. Approve-by-default below a small amount

**Pattern.** Purchases under a low limit need no review. Years later there are dozens of small subscriptions nobody owns, growing every year.

**Fix.** Tighten the limit for net-new subscriptions (not catalog renewals) and name one owner for the long tail. The categorizer prints classes with 3+ suppliers under the small-spend threshold.

## 5. Annual-only renewal review

**Pattern.** One audit a year; between audits new subscriptions appear, some grow fast, several auto-renew unreviewed.

**Fix.** Quarterly review for tier-1 and tier-2 categories; annual deep audit for tier-3.

## 6. Rationalizing without switching cost

**Pattern.** Three tools cost 315k a year; the survivor costs 180k; paper saving 135k. Migration (training, integration rework, alert re-tuning, parallel run) costs 200k. Year one loses money.

**Fix.** Estimate switching cost for every supplier you would offboard and the absorption cost at the survivor. Net year-1 saving = spend removed - absorption - migration. The plan marks clusters under the `--min-net` bar as DEFER and flags missing switching costs.

## 7. Price-only consolidation

**Pattern.** The cheapest tool wins, but it does not integrate with the data warehouse or the incident tool; months of plumbing follow.

**Fix.** Weigh integration depth. `pick_winner` keeps the most integrated supplier in tier-2/3 clusters; tier-1 clusters keep the highest-spend tier-1 supplier.

## 8. Shadow spend treated as another department's problem

**Pattern.** A department runs many unreviewed subscriptions on cards and expense claims; procurement never sees them; nobody owns them.

**Fix.** The spend audit covers card and reimbursement exports too, not only accounts payable.

## 9. Renewing without an alternative

**Pattern.** Renewal talks start with no priced alternative, so there is no leverage.

**Fix.** Before any large renewal, get at least one competing quote, even an indicative one.

## 10. Skipping offboarding

**Pattern.** After a consolidation the old tools still hold data and live API keys; one silently auto-renews.

**Fix.** For every offboarded supplier: cancel auto-renew in writing, export then delete data, revoke API keys and integrations, rotate shared credentials, remove accounts and SSO apps, confirm the final invoice.

## How the scripts defend against these

| Anti-pattern | Defense |
|---|---|
| Single-source tier-1 | consolidation refuses without the survivor's `break_glass_documented: true` |
| Categorize by supplier | categorizer matches hint and description first, reports supplier-only matches |
| Renewal clustering | consolidation flags months with 3+ renewals, prints the calendar |
| Small-spend sprawl | categorizer prints long-tail classes |
| Annual-only review | intake question on review cadence |
| No switching cost | net year-1 saving and payback; missing switching costs flagged |
| Price-only | integration count decides tier-2/3 survivors |
| Shadow spend | intake requires card and reimbursement exports |
| No alternative | intake question on competing quotes |
| Skipped offboarding | offboarding checklist printed with every plan |
