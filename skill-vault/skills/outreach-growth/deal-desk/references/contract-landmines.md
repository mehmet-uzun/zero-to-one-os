# Contract landmines

The 10 seller-side patterns `scripts/terms_redliner.py` detects, with an example counter-position for each. This is triage, not legal advice: every HIGH or CRITICAL finding goes to the named approver, and the full contract text goes to counsel (`contract-review`). The scanner reads a structured terms JSON from the intake, not contract prose.

## 1. UNCAPPED_INDEMNITY (CRITICAL)

**Trigger:** `indemnity_cap` is null or absent.
**Why:** one indemnity claim can exceed the deal, or the company's revenue.
**Counter:**
> "Each party's aggregate liability for indemnification obligations shall not exceed twelve (12) times the monthly subscription fees paid in the twelve (12) months preceding the claim, except for breaches of confidentiality, willful misconduct, or third-party intellectual-property infringement, for which a super-cap of three (3) times annual fees shall apply."

**Approver:** General Counsel + CFO.

## 2. MISSING_DPA_EU_DATA (CRITICAL)

**Trigger:** `eu_data_involved` true and `dpa_present` false.
**Why:** GDPR Article 28 requires a data processing agreement when a processor handles EU residents' personal data. Missing it means regulatory exposure, failed security audits and an escalation to the customer's privacy officer.
**Counter:** attach the standard DPA as an exhibit (with standard contractual clauses for transfers where needed) and the sub-processor list. Do not sign the master agreement until the DPA is countersigned.
**Approver:** General Counsel + DPO.

## 3. MFN_PRICING (HIGH)

**Trigger:** `mfn_clause_present` true.
**Why:** a most-favored-nation clause obliges you to refund or match whenever another customer gets a better price, freezing bundle, segment and competitive pricing across the base.
**Counter:**
> "Strike Section [X] (Most-Favored-Nation Pricing) in its entirety. If retained, scope to: same SKU, same volume tier, same contract term, same geography, and same industry segment; and limit to twelve (12) months from the Effective Date."

**Approver:** VP Sales + CFO.

## 4. AUTORENEW_LONG_NOTICE (HIGH)

**Trigger:** `auto_renew` true and `auto_renew_notice_days` > 30.
**Why:** long notice windows (60, 90, 120 days) are missed, then disputed; they also create asymmetric exits.
**Counter:**
> "Either party may provide written notice of non-renewal not less than thirty (30) days prior to the end of the then-current term."

**Approver:** Deal Desk Analyst + General Counsel.

## 5. PERPETUAL_LICENSE_BACK (CRITICAL)

**Trigger:** `ip_assignment` == "perpetual_license_back".
**Why:** the customer may use your IP forever, often royalty-free and surviving termination; they can stop paying and keep using.
**Counter:**
> "Customer's license to the Services and Vendor IP is co-terminous with the Subscription Term, limited to internal business operations, non-transferable, non-sublicensable, and terminates upon any termination or expiration of this Agreement."

**Approver:** General Counsel + CEO.

## 6. AMBIGUOUS_IP (HIGH)

**Trigger:** `ip_assignment` == "ambiguous".
**Why:** unclear ownership surfaces in financing or acquisition diligence and can hold back price or stall the transaction.
**Counter:**
> "Vendor retains all right, title, and interest in and to the Services, the Vendor IP, and any improvements, modifications, or derivatives thereof developed in connection with this Agreement. Customer retains all right, title, and interest in Customer Data and in any outputs derived solely from Customer Data."

**Approver:** General Counsel.

## 7. EXCLUSIVITY_UNCOMPENSATED (CRITICAL)

**Trigger:** `exclusivity_clause_present` true and `exclusivity_compensated` false.
**Why:** free exclusivity removes a whole segment of the market for no return; even paid exclusivity needs an exit when minimums are missed.
**Counter:**
> "Strike exclusivity in its entirety. If retained, exclusivity is contingent on a Minimum Guaranteed Spend of [amount] per quarter, payable in advance, and Vendor may terminate exclusivity (while preserving the underlying agreement) upon two consecutive quarters of shortfall."

**Approver:** CRO + General Counsel.

## 8. LONG_PAYMENT_TERMS (HIGH)

**Trigger:** `payment_terms_days` > 45.
**Why:** NET-60 to NET-120 inflates DSO and ties up working capital; material on any deal that is a meaningful share of cash.
**Counter:**
> "Payment terms shall be NET-30 from invoice date. Customer may elect NET-15 prepay terms in exchange for a 1.5% prepayment discount. Late payments accrue interest at 1.5% per month or the maximum permitted by law, whichever is lower."

**Approver:** CFO + Deal Desk Analyst.

## 9. LOW_LIABILITY_CAP (MEDIUM)

**Trigger:** `liability_cap` present and below 1.0 (multiple of annual fees). Absent means "not captured" and is not flagged; capture it.
**Why:** a buyer pushing below 1x usually expects outsized claims; accept only with symmetric protection.
**Counter:**
> "Each party's aggregate liability shall not exceed one (1) times the fees paid by Customer in the twelve (12) months preceding the claim, except for breaches of confidentiality, IP infringement, or willful misconduct, for which a super-cap of three (3) times annual fees shall apply. This cap is mutual and applies to both parties."

**Approver:** General Counsel.

## 10. BROAD_NON_SOLICIT (MEDIUM)

**Trigger:** `non_solicit_years` >= 2.
**Why:** multi-year non-solicits limit hiring and are void or narrowly enforced in some jurisdictions.
**Counter:**
> "Each party agrees not to solicit for employment any employee of the other party who was directly engaged on the project for a period of twelve (12) months following such employee's last day of engagement on the project. This restriction does not apply to general advertising, solicitation through public job boards, or responses to unsolicited inquiries."

**Approver:** General Counsel + CHRO.

## How the pieces fit

1. The intake captures the structured terms (section 8 of the intake template).
2. `terms_redliner.py` ranks the findings and names the approver for each.
3. The packet attaches the counter-position so the deal owner can go back to the customer with a defensible ask.
4. Every CRITICAL or HIGH finding reaches its named approver before signature. The scanner triages; it does not approve.
