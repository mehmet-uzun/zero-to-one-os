# Cascade patterns

A cascade is one problem causing the next across domains. The first hit is expected; the second and third are what surprise.

## Format

```
INITIAL EVENT
  -> domain, severity, timeline
SECONDARY EFFECT
  -> mechanism: how A causes B
TERTIARY EFFECT
  -> mechanism
END STATE: cash runway, revenue, team, product
Interrupt at: <step where a cheap action cuts the chain>
```

## Seed chains

**Revenue to cash to people**
Large customer leaves (revenue) -> runway shortens, bridge needed (cash) -> hiring freeze, morale falls, attrition risk (people) -> roadmap slips and key engineers leave for certainty (engineering) -> product quality drops (product) -> new deals get harder, more churn (revenue). Danger: a death spiral. Interrupt at the cash-to-people step: retention commitments and a credit line before the news breaks.

**Funding delay to operations to product**
Raise delayed 6 months -> bridge on worse terms (cash) -> non-essential spend frozen, process degrades (operations) -> roadmap cut to a fraction of scope (product) -> infrastructure and quality debt accumulate (engineering) -> feature gaps lose deals (revenue). End state: weaker position at the next raise.

**People to product to revenue**
Lead engineer and two seniors leave -> velocity halves, key features slip a quarter -> launch delayed, customers wait -> renewals soften and pipeline stalls -> cash tightens. Interrupt: knowledge transfer, retention for named people, scope cut with an explicit customer message.

**Security or compliance incident**
Breach or audit failure -> customer notifications and legal cost -> procurement freezes and deals stall -> renewals at risk -> burn rises while revenue falls.

**Supplier or dependency failure**
Single supplier raises price or stops -> margin squeeze or stock-out -> delivery delays -> customer penalties and churn.

## Severity levels

| Level | Definition | Typical recovery |
|---|---|---|
| Base | the single worst variable alone | manageable with the plan |
| Stress | two variables together | needs a significant response |
| Severe | all variables and the full cascade | existential; needs the board or equivalent |

## Rules

1. At most 3 variables; separate base case from sensitivity.
2. Quantify: "420k of annual revenue at risk over 60 days", not "revenue drops". Ranges are fine when uncertain.
3. Model recovery, not only impact: what you do and by when.
4. Give each early-warning signal a measurable threshold and an owner.
5. Combined probability of independent events is the product; correlated events are more likely together than that, so treat it as a lower bound.
6. Domain-owner roles are generic: finance, sales, product, engineering, people, operations, security, marketing.
