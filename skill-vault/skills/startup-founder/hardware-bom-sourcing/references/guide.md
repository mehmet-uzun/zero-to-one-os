# Hardware BOM, RFQ & Commercial Quote Isolation Reference

## 1. Total Landed Cost Formula

`Unit Landed Cost = Unit Ex-Works Price + (Freight + Insurance + Customs Duty + Brokerage) / Batch Qty + Spare Buffer (2-5%)`

## 2. Two-Layer Isolation Rule (Critical)

Never put internal supplier purchase prices, buy/sell spread, or internal margin columns in the same workbook or markdown file sent to a buyer. Forbidden keys in any client-facing export:
- `supplier_cost`, `buy_price`, `internal_cost`, `margin_pct`, `markup`, `profit`, `alis_fiyati`, `kar_marji`, `tedarikci_alis`.

## 3. Supplier RFQ Scoring Dimensions

1. Total landed cost at pilot qty (e.g., 10 units) and scale qty (100+ units).
2. Confirmed lead time + customs HS code clarity.
3. RMA / DOA replacement policy and firmware/SDK support lifecycle.
