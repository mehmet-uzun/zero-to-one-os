# Türkiye: Law No. 6698 on the Protection of Personal Data (KVKK)

Written from the law as amended by Law No. 7499 (amendments in force since 1 June 2024) and the Board's secondary rules as known when this file was written. It was not checked against the official text during writing: every row in Sources is "not verified" until someone reads it and fills the date.

## Sources

| Provision | Official source | Accessed | Status |
|---|---|---|---|
| Law No. 6698 (consolidated) | https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=6698&MevzuatTur=1&MevzuatTertip=5 | not verified | in force |
| Regulation on deletion, destruction or anonymisation of personal data | Authority website, legislation section: https://www.kvkk.gov.tr | not verified | in force |
| Communiqué on the obligation to inform | https://www.kvkk.gov.tr | not verified | in force |
| Communiqué on application procedures to the data controller | https://www.kvkk.gov.tr | not verified | in force |
| Regulation on transfers of personal data abroad and the Board's standard contracts | https://www.kvkk.gov.tr | not verified | in force |
| Board decision on breach notification; breach notification form | https://www.kvkk.gov.tr | not verified | in force |
| Board decision on adequate measures for special categories | https://www.kvkk.gov.tr | not verified | in force |
| Board decisions on VERBIS registration exemptions | https://www.kvkk.gov.tr | not verified | in force; thresholds change by decision |
| Guides (personal data security, cookies, explicit consent, legitimate interest) | https://www.kvkk.gov.tr | not verified | non-binding guidance |

## Scope

Natural persons whose personal data are processed, and natural or legal persons who process such data wholly or partly by automated means, or by non-automated means as part of a data filing system (Art. 2). Art. 28 lists full exceptions (for example purely personal or household activity, official statistics after anonymisation, art and research with safeguards) and partial exceptions to Art. 10, 11 (except the compensation right) and 16 (for example crime prevention and investigation, data made public by the subject, budgetary and tax matters).

## Roles

- Data controller (veri sorumlusu): determines purposes and means and maintains the filing system (Art. 3).
- Data processor (veri işleyen): processes on the controller's behalf under its authority (Art. 3).
- Controllers resident abroad register through a data controller representative in Türkiye.
- Personal Data Protection Board (Kurul) decides; the Personal Data Protection Authority (Kurum) is the institution.

## Lawful processing conditions

General principles (Art. 4): lawful and fair; accurate and up to date where necessary; specific, explicit and legitimate purposes; relevant, limited and proportionate; kept only as long as the law requires or the purpose needs.

Processing conditions (Art. 5): explicit consent, or without consent where (a) expressly provided by law; (b) necessary to protect the life or physical integrity of a person unable to consent; (c) directly necessary for the formation or performance of a contract with the subject; (d) necessary for the controller's legal obligation; (e) made public by the subject; (f) necessary to establish, exercise or protect a right; (g) necessary for the controller's legitimate interests without harming the subject's fundamental rights and freedoms.

Explicit consent (açık rıza): specific, informed, given with free will (Art. 3). Do not ask for consent where another condition applies, and never make consent a condition of an unrelated service.

## Special categories

Art. 6: race, ethnic origin, political opinion, philosophical belief, religion, sect or other beliefs, appearance and dress, membership of associations, foundations or trade unions, health, sexual life, criminal convictions and security measures, biometric and genetic data. Since the 2024 amendment, processing is allowed with explicit consent or on the listed grounds (law, protection of life of a person unable to consent, data made public by the subject in line with their will, establishing or protecting a right, health services by persons under confidentiality, legal obligations in employment, occupational safety, social security and social services, and membership-related processing by non-profit bodies within their purpose). The Board's adequate-measures decision applies in all cases (staff training and confidentiality, access control, encryption, logging, physical security).

## Transparency

Obligation to inform at collection (Art. 10): identity of controller and representative; purposes; recipients and why; method and legal ground of collection; the Art. 11 rights. The Communiqué sets the details: the notice must be separate from any consent request, must not be vague, and must cover each purpose.

## Data subject rights

Art. 11: learn whether data are processed; request information; learn the purpose and whether data are used for it; know domestic and foreign recipients; request rectification; request deletion or destruction under Art. 7; request that recipients are informed of rectification or deletion; object to an outcome against the person arising exclusively from automated analysis; claim compensation for damage from unlawful processing.

Applications (Art. 13): in writing or by methods the Board sets; the controller concludes the request "as soon as possible and at the latest within thirty days", free of charge unless the action has an extra cost (then only the Board's tariff). Period: ledger key `kvkk`. Complaints to the Board (Art. 14): after applying to the controller, within the windows in Art. 14 counted from the reply or the application date. No extension mechanism exists.

## Records, registration and fees

- VERBIS: controllers register in the Data Controllers' Registry before processing (Art. 16) unless a Board exemption applies; exemption criteria combine employee count and annual balance-sheet total and do not apply where the main activity is processing special categories. Read the latest decision; thresholds have changed.
- Controllers that must register keep a personal data processing inventory (purposes, categories, recipient groups, subject groups, maximum retention, transfers abroad, security measures) and a retention and destruction policy.
- `scripts/ropa.py validate --regime kvkk` checks the inventory fields and flags a missing VERBIS status.

## Risk assessment

No statutory DPIA. Document the risk analysis behind the Art. 12 technical and administrative measures following the Authority's personal data security guide; use the DPIA method in `../dpia.md` as the working format.

## Security and breach

- Art. 12(1): technical and administrative measures to prevent unlawful processing and access and to safeguard data; Art. 12(2): the controller is jointly responsible with the processor; Art. 12(3): audits; Art. 12(4): confidentiality, continuing after duties end.
- Art. 12(5): on a breach, the controller notifies the data subject and the Board "as soon as possible"; the Board's breach decision sets the working period and the form. Use incident-reporting-obligations to quote the current rule and run the clock.
- Deletion, destruction or anonymisation when the reasons for processing end (Art. 7), ex officio or on request, at the periodic intervals set in the deletion regulation and the controller's policy.

## Transfers

Domestic transfers (Art. 8): on a processing condition. Transfers abroad (Art. 9, 2024 regime): adequacy decision; otherwise appropriate safeguards (Board-permitted agreements between public bodies, Board-approved binding corporate rules, the Board's standard contract notified to the Authority after signature within the period in the article, Board-permitted written undertakings); otherwise only incidental transfers on listed grounds. Details: `../transfers.md`.

## DPO or representative

No DPO role in the law. Controllers abroad appoint a data controller representative for VERBIS and communication with the Authority. A contact person is recorded in VERBIS.

## Authority and enforcement

The Board handles complaints and acts ex officio; it can order measures, suspend processing or transfers abroad, and impose administrative fines (Art. 18). Fine amounts are revalued every year; quote the current amounts from the Authority. Since 2024, objections to administrative fines go to administrative courts. Certain acts are crimes under the Turkish Penal Code (Art. 17).

## Differences that trip GDPR-trained teams

- No legitimate-interests carte blanche: the Art. 5(2)(f) condition exists but the Board reads it narrowly; record the balancing.
- Explicit consent and the information notice are two separate documents.
- Fixed day-count response period with no extension; complaints go to the Board only after applying to the controller.
- Registration (VERBIS) and an inventory are the backbone of compliance evidence.
- Transfers abroad: standard contracts must be the Board's text and must be notified.
- Special categories include appearance and dress and association membership, and the Board's adequate measures apply even with consent.

## To verify

- Current VERBIS exemption thresholds and registration deadlines.
- Current administrative fine amounts.
- The standard contract notification period and the transfer regulation details.
- The breach decision's notification period and form.
- Any pending amendment bill: list it here as "not in force" until published in the Official Gazette and in effect.
