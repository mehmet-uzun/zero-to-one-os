# RxNorm (RxNav REST)

Stable drug identity: name to RXCUI, ingredient versus brand versus dose form, related products, and NDC package status. Different job from the RxTerms autocomplete in [clinical-tables.md](clinical-tables.md): use RxTerms for "the user typed part of a drug name", RxNorm once you need (or have) a specific RXCUI or NDC.

## Base URL
```
https://rxnav.nlm.nih.gov/REST
```

## Auth
None.

## Key endpoints

| Need | Request | Read |
|---|---|---|
| Name to RXCUI | `GET /rxcui.json?name=metformin` | `idGroup.rxnormId[]`; an empty list means no match under that exact name |
| Properties of an RXCUI | `GET /rxcui/{rxcui}/properties.json` | `properties.name`, `properties.tty` (`IN` ingredient, `BN` brand name, `SCD` clinical drug) |
| Related products | `GET /rxcui/{rxcui}/related.json?tty=BN` | `relatedGroup.conceptGroup[].conceptProperties[]` |
| NDC marketing status and history | `GET /ndcstatus.json?ndc=<11-digit NDC>` | `ndcStatus.status` (for example `ACTIVE`), historical RXCUI remapping |
| NDC package properties | `GET /ndcproperties.json?id=<NDC in a common format>` | per-package product details |

## Example chain

```bash
curl -s --get "https://rxnav.nlm.nih.gov/REST/rxcui.json" --data-urlencode 'name=metformin'
# idGroup.rxnormId = ["6809"]; properties.tty = "IN" (the generic ingredient, not a product)
curl -s "https://rxnav.nlm.nih.gov/REST/rxcui/6809/properties.json"
# branded products containing that ingredient
curl -s "https://rxnav.nlm.nih.gov/REST/rxcui/6809/related.json?tty=BN"
```
(Shapes from the source tool contracts; not re-run in this build.)

## Failure modes

- Take an RXCUI only from a response; never type one from memory.
- An ingredient RXCUI is not a product: dose form, strength and brand live on `SCD`, `SBD` and related term types. State which term type you resolved.
- NDCs appear in 10- and 11-digit forms; normalize before comparing, and report the status date, since packages leave the market.
- Free text containing patient information sent to any third-party terminology service is external data egress: strip identifiers first.
