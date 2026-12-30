---
name: hardware-bom-sourcing
description: "Manage hardware, camera, sensor, and edge-compute Bill of Materials (BOM), multi-supplier RFQ comparison, MOQ/customs landed-cost calculation, and strict two-layer isolation between internal supplier costs/margins and client-facing commercial quotes. Donanim BOM maliyeti, tedarikci RFQ ve iki katmanli teklif izolasyonu."
metadata:
  source: "community:original"
  license: "Apache-2.0"
  upstream: "original"
---

# Hardware BOM, Supplier RFQ & Two-Layer Quote Isolation

Control hardware, camera, sensor, and edge-compute procurement with deterministic landed-cost math, lead-time risk checks, and strict separation between internal supplier cost/margin sheets and client-facing commercial quotes.

## When to use

- Building a hardware or camera/kiosk Bill of Materials (BOM) with unit costs, freight, customs/duties, and MOQ tiers.
- Comparing 2-3 supplier RFQs on total landed cost, lead time, warranty, and spare-part risk.
- Generating a client-facing commercial proposal while guaranteeing internal supplier prices, buy-sell spreads, and margin formulas never leak into the client artifact.

## When not to use

- Pure SaaS cloud infrastructure estimation (`devops-cloud-supabase`).
- Energy utility contract sourcing (`energy-procurement`).

## Steps

1. **Maintain two strictly separated artifacts:**
   - **Internal Cost Ledger (private):** Supplier name, unit purchase cost, freight, customs/VAT, buffer, target margin.
   - **Client Commercial Quote (external):** Line item specification, quantity, unit commercial price, delivery lead time, warranty terms ONLY.
2. **Validate BOM landed cost and quote isolation deterministically:**
   ```bash
   python3 scripts/bom_landed_cost_check.py --self-test
   ```
   Run the script against both the internal BOM JSON and any client-facing quote table/JSON to verify math and prove zero forbidden internal cost/margin fields exist in the client export.
3. **Flag single-source and lead-time risks:** Any component with lead time > 4 weeks or only 1 qualified supplier must carry a pin-compatible alternate or safety-stock buffer (see `references/guide.md`).

## Verification

- `python3 scripts/bom_landed_cost_check.py --self-test` exits 0, catching leaked internal margin keys on client exports and computing exact unit/batch landed cost.
- Client quote contains zero supplier purchase prices, internal margin percentages, or internal cost-file references.
