---
name: retention-mechanics
description: "Design the retention mechanic of an app or tool and its trigger event by product.retention: habit psychology, daily-reset problem, social pressure, character rules, or workflow and event levers; F4 defines, F5 measures. TR: retention mekaniği, alışkanlık döngüsü, tetik event, geri dönüş"
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Retention mechanics

Choose the mechanic set from `product.retention`, design at least one mechanic with the event that proves it fires, and keep its copy inside the brand voice and the product constitution.

## When to use

- Step F4H.9 through the `retention_mechanics` slot (director step) in F4.
- Mode B F4 re-entry when the diagnosis put retention below the peer group's 25th percentile, after the measurement check in step 2.
- Maturity: draft; not yet validated by an acceptance run.

## When not to use

- Push timing, frequency caps and win-back campaigns: F8 lifecycle and push methods; this method only defines the mechanic and its trigger event.
- The in-product content calendar: F4H.9b.
- Pricing or paywall design: F2 and the `iap-billing` method; this method only says where a paywall may attach to the mechanic.

## Steps

1. Read `state.json` (`product.type`, `product.retention`, `product.hybrid`), `F4/prd.md`, `F4/aktivasyon.md`, `F2/anayasa.md`, the voice card and `F3/marka-platformu.md` (mascot decision).
2. **Mode B first check.** Is the existing mechanic's event measured? If not, write that as the finding and send the work to the F5 event schema; add no new mechanic in F4.
3. **Pick the set by `product.retention`:**
   - `habit`: the four psychology levers (identity over task, fear of loss with a growing object and a weekly streak freeze, a personality that never sounds like a bot, an open loop to complete), a problem that resets every day (free today, paid planning for the future), one social pressure mechanic with its emotional hook, and the character rules below. If the product is content heavy, F4H.9b adds the content plan.
   - `workflow`: workspace expansion (share, comment, assign inside the core action), integration depth (each integration is a return trigger), the upgrade point at the limit screen for yearly plans, expansion signals as events (`seat_added`, `credit_consumed`). For T: embedding in the host the user already works in, the same core action callable from several hosts, saved context so the user is not asked again.
   - `event`: reminders and lifecycle messages carry most of the weight; define the event that triggers them and hand timing to F8.
4. **Character rules (only when F3 decided a mascot).** The character's need is tied to the behaviour you want; it resets daily and has a shareable state; its voice is the same in push, onboarding and paywall; the paywall rescues, speeds up or decorates the character and never locks the function. No decorative mascot.
5. **Write each mechanic** in `F4/retention-mekanikleri.md`: name, lever, the user moment, the trigger event name and its properties (the name goes verbatim into `F5/event-semasi.md`), three sample copy lines in the voice card, the paywall attachment if any, the metric that would show it works and the window in which F9 reads it. Dal C habit products also fill: identity sentence, fear-of-loss object and freeze rule, character voice with three sample pushes, social pressure mechanic.
6. **Copy check.** Fear-of-loss and social pressure copy passes the constitution and the voice check: no blaming or shaming lines, no health or guarantee claims. Send the samples to the `brand_voice_check` slot; the threshold is 8 of 10.
7. Mark every effect size that comes from unverified sources (streak freeze lift, social pressure lift) as `doğrulanmadı`; they are never targets or gate thresholds.

## Verification

- At least one mechanic with a named trigger event exists for the product's dal.
- Every trigger event name also appears in the PRD or the F5 event schema draft, spelled the same.
- Sample copy passed the voice check at 8 or higher, and no line blames or shames the user.
- The K4 checks on product fields (identity, fear of loss, voice, social pressure for habit products) have no empty field in the file.

## Pitfalls

- Treating AI features as the retention mechanic; in AI products retention comes from the mechanic, and churn is faster.
- A mechanic without an event: it cannot be measured in F5 or judged in F9.
- Guilt-trip push copy ("you failed your streak"): it breaks the voice card and the constitution.
- Locking core function behind the character paywall.
- Copying consumer habit levers into a workflow product, or the reverse.

## References

- `{plugin_root}/docs/playbook/10-f4-urun-ux.md`: 10.9 retention mechanic design (common table, dal C levers and character rules, dal B and T levers, Mode B note), 10.11 in-product content.
- `{plugin_root}/docs/playbook/11-f5-mimari.md`: 11.8 event schema.
- `{plugin_root}/docs/playbook/14-f8-buyume.md`: 14.4 push and win-back timing (owned by F8).
- Gate criterion: `K4.ortak.sablon` in `.appbuilder/gates/K4.yaml`.
