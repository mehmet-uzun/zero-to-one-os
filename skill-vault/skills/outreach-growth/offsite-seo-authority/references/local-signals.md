# Local signals: detection, business profile, NAP, reviews, maps

## Business type (detect from page signals first; it branches the checks)
| Type | Signals | Effect |
|---|---|---|
| Physical | street address in footer, map embed, "visit us", address in structured data | full NAP and map checks |
| Service area | no public address, "serving [areas]", "we come to you", `areaServed` without street address | skip embedded-map and street-address consistency |
| Hybrid | both address and service-area language | all checks, address only for the physical location |

## Sector detection (routes sector-specific checks)
Restaurant (menu, reservations), healthcare (insurance, appointments, practitioner titles), legal (practice areas, consultation), home services (emergency, estimates, licensed), real estate (listings, agents), automotive (inventory, test drive). If unclear, show the top two with signals and ask. Healthcare and legal have reply restrictions: never confirm or deny that a reviewer is a patient or client.

## Business profile checklist
- Primary category: most specific match. It is the strongest relevance lever; a wrong primary category is the most damaging setup error.
- Secondary categories for each real service line, none that do not apply.
- Business name equals the real-world name, no keyword stuffing.
- Address, phone, hours, holiday hours, website link exactly as on the site. Link the profile to a location or contact page when the homepage is your strongest organic page (avoid stacking both on one URL).
- Services listed with descriptions; description up to 750 characters, no URLs or superlatives.
- Photos: logo, cover, 10+ real photos, new ones monthly. Posts as engagement (not a direct ranking lever).
- Public Q&A is being phased out by the platform: verify what still exists; put common answers in the site FAQ and the description.
- Claim and maintain the other map platforms (Apple, Bing Places); Bing data feeds several assistants.

## NAP consistency
1. Define the canonical NAP (legal name, one address format, one primary phone).
2. Compare three sources the business controls or exposes: visible HTML, JSON-LD, business profile data (`scripts/nap_check.py page`).
3. Compare listings: `scripts/nap_check.py compare` with listing data collected from each directory.
4. Severity: name mismatch Critical, address High, phone Medium; unlisted tier-1 directory Critical.
Common errors: phone formats `(415) 555-0100` vs `415-555-0100`, name with and without legal suffix, `St.` vs `Street`, missing suite number, old phone on legacy directories. Fix tier 1 (map platforms) first, then major review directories, then the rest; submit to data aggregators in the market for downstream distribution.

## Reviews
- Velocity and recency matter more than total count; keep a steady cadence (avoid gaps of several weeks).
- Heuristics: 10+ reviews for credibility, 4.5+ average for most consumers, owner replies to every review within 48 hours.
- Review gating (screening satisfaction before sending to the platform) violates platform policy and consumer-protection rules. Never recommend it, fake reviews, or paid reviews.
- Reply frameworks. Positive: thank, name the specific service, one commitment sentence, invite return. Negative: acknowledge without admitting fault, apologize for the experience, move offline with a contact, sign with a name.
- Fake review signals (flag only when 2 or more match): uniform timing, accounts with a single review, reviewer location inconsistent with the business, sudden 5-star spike vs baseline, near-identical text, volume spike with no matching campaign.

## Competitor radius (keyless)
`python3 scripts/geo_competitors.py --address "<addr>" --tag <osm key=value> --radius 3000`. OpenStreetMap data has no reviews; use it for count, distance and website discovery. State the limitation.

## Grid ranking (optional paid local SERP data)
- Confirm the grid center is the storefront before spending anything; a grid centered wrongly is worse than none.
- State the cost (points x keywords) and get approval before every scan; 3x3 = 9 searches, go to 5x5 or more only for a wide service area.
- Read a missing rank at a point against that point's result count: a full result set means outranked, a near-empty set means a sparse results page, not invisibility.
- Match businesses by stable place identifier, not by name (chains and similar names collide).
- Share of local visibility = points where the business is in the top 3 divided by total points.
- Optional: save each scan for later comparison as `geo-grid-<keyword-slug>-<YYYY-MM-DD>.json` with `business`, `keyword`, `location`, `date`, `size`, `radius_km`, `solv`, and `ranks` (row-major, north-west to south-east; integer rank or `null` when absent from results).
- More than 5 locations: show the snapshot table for all, then ask which 1-3 to deep-dive before scaling cost.

## Local authority signals to look for
Chamber of commerce or trade-association membership, accreditation badges, local press, sponsorships and community events, "best of" list placements. Brand mentions across the web correlate with AI-answer visibility; treat as directional.

## Boundaries
Location-page uniqueness gates and the swap test (change the city name: if the page still reads fine it is a doorway page) belong to site-information-architecture. Local business structured data belongs to schema-markup. Service-area page copywriting belongs to the content skills. Answer-engine visibility belongs to geo-citability.
