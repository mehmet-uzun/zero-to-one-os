# Audit question pack: ISO 13485 and FDA QMSR

For the `compliance-auditor` recipe. Uses current terminology: cite ISO 13485 clauses
and the retained 21 CFR 820 sections, never legacy QSR section numbers. Reporting
deadlines are not restated here; take them from the `incident-reporting-obligations`
skill.

## Six questions

1. **Complaints and reportability.** Show last quarter's complaint files and the
   reportability decision for each (ISO 13485 8.2.2 and 8.2.3; 21 CFR 820.35 complaint
   records; Part 803 for US reports; MDR Articles 87-92 for EU). *Sample:* complete
   intake (device, lot or serial, event, dates), investigation, decision owner,
   timeliness, trend input to management review.
2. **Process validation.** Which processes need validation, and when was each last
   revalidated? What triggered revalidation (equipment, parameter, material change,
   failure, periodic review)? *Sample:* protocol, IQ/OQ/PQ results, change records
   that should have triggered revalidation.
3. **Production and traceability records.** For products distributed in the record
   retention period, show production records with quantities, acceptance and release
   by authorized persons, labeling and identification (ISO 13485 7.5, 7.5.8, 7.5.9;
   UDI under 21 CFR 830 where applicable). *Sample:* stratified by product family.
4. **CAPA effectiveness.** Show CAPAs from the last six months with root cause depth,
   distinction between correction and corrective action, objective effectiveness
   evidence and authorized closure; list CAPAs open beyond the approved age
   threshold. *Sample:* run `check_capa.py` and `capa_tracker.py` from the
   `capa-nonconformance` skill on the CAPA register.
5. **Labeling and packaging.** Show the review of labeling for the latest product
   change (Part 801, 21 CFR 820.45 controls, EU information supplied). *Sample:*
   label and IFU revision, approval, inspection at the point of use.
6. **Regulator observations.** Show the closure status of any inspection observations
   or notified body findings in the last three years: response, corrective and
   preventive actions, effectiveness evidence, recurrence check. *Sample:* each
   observation's CAPA ID.

Add internal audit (8.2.4: programme coverage, auditor independence), design control
(7.3: inputs to outputs traceability, reviews, verification and validation, changes),
document control (4.2.4: master list, obsolete document control), training (6.2:
competence and effectiveness) and calibration (7.6: status, out-of-tolerance impact)
when they are in scope.

## Output skeleton

```
QMS / QMSR audit rehearsal: <scope>
Complaints: sampled <n>; reportability decisions documented (yes/no); trend input (yes/no)
Process validation: current <list>; overdue or untriggered revalidation <list>
Production records: sampled <n>; completeness issues <list>
CAPA: sampled <n>; root cause depth; effectiveness evidence; overdue <n>
Labeling: <result>
Observations: open <n>; closure evidence (yes/no)
Findings (Requirement / Evidence / Gap / Classification)
Sampled / Not sampled
Verdict: ready / gaps / not ready     Authorized decisions needed: <list>
```
