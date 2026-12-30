# Watching a concrete item for a condition

Use when the watch has a decision rule (price below X, back in stock, content changed in a section) rather than "tell me about anything new". Setup runs once in the foreground; the recurring tick runs unattended.

## 1. Pin the item (contract)

Record in a project-local state file such as `.agents/loops/watch/<slug>.contract.json`:
source URL or provider, item or listing id, variant (size, plan, seller), quantity, location, dates, currency, whether the price is all-in (taxes, mandatory fees, shipping), stock rule, cooldown, and where alerts go. Done when two variants cannot be confused.

## 2. Pin the alert condition

Write the rule so synthetic examples give deterministic decisions: "alert when all-in total <= 100 EUR and in stock". Test it on three made-up observations (below, equal, above) before any live fetch.

## 3. Baseline before scheduling

Do one successful live fetch in the foreground, normalize it, and store it with retrieval time in the contract file. Do not create a schedule until this works.

## 4. Tick (each scheduled run)

1. Re-fetch. Normalize: base price, mandatory fees, shipping and taxes, total, stock as separate fields; convert currency only with a timestamped rate and keep the source currency.
2. A failed fetch is an unknown state: skip or report it, never overwrite the last good observation with an error page.
3. Compare with the contract. Alert on threshold entry, qualifying availability or a material drop. Store the last alert fingerprint (item, total, availability); the same offer replayed sends no second alert and respects the cooldown.
4. Condition met: alert with item and variant, observed all-in total and source currency, availability and terms, threshold, retrieval timestamp, source link, and any uncertainty. Never claim stock is reserved.
5. Nothing qualifies: stay silent (no "still watching" messages unless a periodic all-clear was requested).

For content-change watches, prefer a conditional request (`ETag`, `Last-Modified`) and compare only the meaningful section. `snapshot_diff.py` already sends conditional headers.

## Checklist

- [ ] Contract pins the item; one foreground fetch succeeded before scheduling.
- [ ] Alert decision replays deterministically from the state file; duplicates suppressed.
- [ ] Failed fetches never replaced last-known-good state.
- [ ] Alerts carry total, currency, timestamp and source link.
