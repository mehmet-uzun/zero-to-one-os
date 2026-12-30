#!/usr/bin/env python3
"""Deterministic hardware BOM landed-cost calculator and client-quote internal-margin leak auditor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

FORBIDDEN_CLIENT_KEYS = {
    "supplier_cost", "buy_price", "internal_cost", "margin_pct", "markup", "profit",
    "alis_fiyati", "kar_marji", "tedarikci_alis", "internal_margin",
}


def evaluate_bom(bom: dict) -> dict:
    items = bom.get("items") or []
    batch_qty = max(1, int(bom.get("batch_qty", 1)))
    freight_total = float(bom.get("freight_total_usd", 0.0))
    duty_pct = float(bom.get("customs_duty_pct", 0.0))
    spare_pct = float(bom.get("spare_buffer_pct", 3.0))

    unit_exw = 0.0
    risks = []
    for it in items:
        qty = float(it.get("qty_per_unit", 1))
        price = float(it.get("unit_cost_usd", 0.0))
        unit_exw += qty * price
        if int(it.get("lead_time_weeks", 0)) > 4:
            risks.append(f"long_lead_time:{it.get('part', '?')}:{it.get('lead_time_weeks')}w")
        if int(it.get("qualified_suppliers", 1)) < 2:
            risks.append(f"single_source:{it.get('part', '?')}")

    unit_freight = freight_total / batch_qty
    unit_duty = unit_exw * (duty_pct / 100.0)
    unit_spare = (unit_exw + unit_freight + unit_duty) * (spare_pct / 100.0)
    unit_landed = round(unit_exw + unit_freight + unit_duty + unit_spare, 2)
    batch_landed = round(unit_landed * batch_qty, 2)

    quote_leaks = []
    client_quote = bom.get("client_quote_preview")
    if isinstance(client_quote, dict):
        blob = json.dumps(client_quote).lower()
        for fk in sorted(FORBIDDEN_CLIENT_KEYS):
            if f'"{fk}"' in blob:
                quote_leaks.append(fk)

    return {
        "passed": len(quote_leaks) == 0,
        "batch_qty": batch_qty,
        "unit_exw_usd": round(unit_exw, 2),
        "unit_landed_usd": unit_landed,
        "batch_landed_usd": batch_landed,
        "supply_risks": risks,
        "client_quote_leaks": quote_leaks,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Hardware BOM landed-cost & quote-isolation checker")
    ap.add_argument("--input", help="Path to BOM JSON")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        clean = {
            "batch_qty": 20,
            "freight_total_usd": 400,
            "customs_duty_pct": 8.0,
            "spare_buffer_pct": 3.0,
            "items": [
                {"part": "edge-camera-module", "qty_per_unit": 1, "unit_cost_usd": 85.0, "lead_time_weeks": 3, "qualified_suppliers": 2},
                {"part": "compute-board", "qty_per_unit": 1, "unit_cost_usd": 140.0, "lead_time_weeks": 6, "qualified_suppliers": 1},
            ],
            "client_quote_preview": {"line_items": [{"item": "Vision Sensor Kit", "qty": 20, "unit_price_usd": 390.0}]},
        }
        leaky = {**clean, "client_quote_preview": {"line_items": [{"item": "Vision Sensor Kit", "supplier_cost": 225.0, "margin_pct": 42}]}}
        rc, rl = evaluate_bom(clean), evaluate_bom(leaky)
        assert rc["passed"] and not rl["passed"] and "supplier_cost" in rl["client_quote_leaks"], (rc, rl)
        print(json.dumps({"status": "SELF_TEST_PASS", "sample_clean": rc, "sample_leaky_keys": rl["client_quote_leaks"]}, indent=2))
        return

    if not args.input:
        raise SystemExit("pass --input <bom.json> or --self-test")
    res = evaluate_bom(json.loads(Path(args.input).read_text(encoding="utf-8")))
    print(json.dumps(res, indent=2))
    if not res["passed"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
