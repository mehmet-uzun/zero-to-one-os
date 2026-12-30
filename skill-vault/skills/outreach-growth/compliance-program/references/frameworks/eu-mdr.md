# EU MDR lane (Regulation (EU) 2017/745)

Basis: consolidated MDR text dated 2026-01-01 and MDCG guidance as recorded in
`references/source-ledger.md`. IVDs fall under Regulation (EU) 2017/746 (IVDR), which
has its own classification rules and timelines. Classification, conformity route and
reportability are decisions for the manufacturer's regulatory owner; this reference
organizes evidence and never decides them.

## Evidence areas (profile `eu-mdr`)

| Domain label | Evidence |
|---|---|
| `classification-and-conformity-route` | Annex VIII rule applied, rationale, software rule reasoning, chosen Annex IX/X/XI route, approval |
| `qms-and-manufacturer-obligations` | Article 10 obligations mapped to the QMS (ISO 13485 certification helps but is not the MDR QMS assessment) |
| `person-responsible-for-regulatory-compliance` | Article 15 appointment and qualification evidence |
| `technical-documentation` | Annex II file and Annex III post-market surveillance documentation |
| `gspr-matrix` | Every Annex I requirement mapped to a standard, test report or justification |
| `risk-management` | ISO 14971 file with EU AFAP reasoning (see `references/frameworks/iso14971.md`) |
| `clinical-evaluation-and-pmcf` | Clinical evaluation plan and report, PMCF plan and report (Annex XIV) |
| `post-market-surveillance-and-psur` | Article 84 PMS plan; Article 85 PMS report or Article 86 PSUR |
| `vigilance` | Articles 87-92 procedures and decision records; timelines in `incident-reporting-obligations` |
| `udi-and-registration` | Article 27 UDI assignment, EUDAMED actor and device registration |
| `labeling-and-instructions-for-use` | Annex I Chapter III information supplied, translations |
| `economic-operators` | Authorized representative, importer and distributor obligations and agreements |
| `notified-body-interface` | Designation scope checked in NANDO, application, audit plan, certificate status |
| `declaration-of-conformity` | Article 19 declaration and Annex IV content |

## Software classification (Rule 11)

Software intended to provide information used to take decisions with diagnostic or
therapeutic purposes is class IIa, rising to class IIb when such a decision could
cause serious deterioration of health or a surgical intervention, and class III
when it could cause death or irreversible deterioration. Software that monitors
physiological processes is class IIa, or IIb when it monitors vital parameters
whose variation could result in immediate danger. Other software is class I. Use
the current MDCG guidance on software qualification and classification and record
the reasoning; do not infer a class from a product name.

## PSUR and PMS reporting cadence (Article 85 and 86)

| Class | Report | Update |
|---|---|---|
| Class III, class IIb | PSUR | At least annually |
| Class IIa | PSUR | When necessary and at least every two years |
| Class I | PMS report | Updated when necessary |

For class III and implantable devices the PSUR is submitted through the electronic
system to the notified body; confirm the current submission route.

## UDI and registration steps

1. Choose an issuing entity and obtain a company prefix.
2. Assign a Basic UDI-DI per device model and a UDI-DI per configuration.
3. Define the UDI-PI elements (lot, serial, expiry, manufacturing date) per device.
4. Place the UDI carrier (machine-readable and human-readable) on label and packaging.
5. Register the actor in EUDAMED and obtain the single registration number.
6. Register device data in EUDAMED before placing on the market, as the current
   EUDAMED module status requires.
7. Keep UDI records for the devices supplied, as applicable to the class.

## Gap roadmap by class

| Area | Class I | Class Is/Im/Ir | Class IIa | Class IIb | Class III |
|---|---|---|---|---|---|
| Notified body | No | Limited to sterile, measuring or reusable aspects | Yes | Yes | Yes |
| Technical documentation assessment | Self | Limited to the special aspect | Representative sample per device category | Representative sample per generic device group; most implantables per device | Each device |
| Clinical investigation | Rarely | Rarely | Case by case | Often for implantables | Required unless an exemption or equivalence route applies |
| PSUR | No (PMS report) | No (PMS report) | Yes, at least every two years | Yes, annual | Yes, annual |
| Summary of safety and clinical performance | No | No | No | Implantables | Yes |

Confirm each row against the consolidated MDR for the specific device; implantable
and class III devices carry additional duties (for example implant cards and
clinical evaluation consultation procedures in defined cases).

## Common failure modes

- Treating ISO 13485 certification as MDR conformity.
- Classification done once and never revisited after an intended-purpose change.
- A GSPR matrix that cites standards without evidence references.
- PMS plans with no defined data sources, thresholds or link back to risk and CAPA.
- Notified body chosen without checking that its designation codes cover the device.
