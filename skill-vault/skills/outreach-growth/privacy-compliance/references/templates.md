# Templates

Fill every bracket; delete what does not apply. Dates and periods come from `source-ledger.json` (requests) or from the incident-reporting-obligations method (breach clocks), never from these templates.

## Contents

- [Legitimate interests assessment](#legitimate-interests-assessment)
- [DSAR response cover letter](#dsar-response-cover-letter)
- [Extension notice](#extension-notice)
- [Refusal or partial refusal](#refusal-or-partial-refusal)
- [Breach communication to data subjects](#breach-communication-to-data-subjects)
- [Breach notification to the authority: content fields](#breach-notification-to-the-authority-content-fields)
- [Rights comparison table](#rights-comparison-table)

## Legitimate interests assessment

```markdown
# Legitimate interests assessment: <activity>   Date: <YYYY-MM-DD>   Owner: <role>
## 1. Purpose test
Interest pursued: <specific, real, present; who benefits>
Lawful and clearly articulated: <yes/no, why>
## 2. Necessity test
Why this processing is needed for the interest: <...>
Less intrusive alternatives considered and why rejected: <...>
Data minimised to: <fields>
## 3. Balancing test
Data subjects and their reasonable expectations given the relationship: <...>
Nature of data (special category, children, financial, location): <...>
Impact (likelihood and severity of harm, incl. loss of control, profiling): <...>
Safeguards: <pseudonymisation, retention limit, opt-out offered at first contact, access limits>
## Conclusion
<legitimate interests established / not established>; right to object communicated in the notice: <yes/no>
Review date: <...>
```

## DSAR response cover letter

```text
Subject: Your request of <date received>, reference <case reference>

We confirm that we [do / do not] process personal data about you.
[If we do:] Enclosed is a copy of your personal data in <format>, and the following information:
1. Purposes of processing and lawful basis: <per purpose>
2. Categories of personal data: <...>
3. Recipients or categories of recipients, incl. recipients in other countries and the safeguards used: <...>
4. Retention period or the criteria used to set it: <...>
5. Your rights to rectification, erasure, restriction and objection, and how to use them: <...>
6. Your right to lodge a complaint with <supervisory authority name and contact>.
7. Source of data not collected from you: <...>
8. Automated decision-making, incl. profiling, with meaningful information about the logic and its consequences: <none / description>
[Exemptions applied:] <what was withheld or redacted and the provision relied on>
Contact for questions: <privacy office or DPO contact>
```

## Extension notice

```text
Subject: Your request of <date received>, reference <case reference>
We need more time to answer your request because <complexity / number of requests: specific reason>.
We will reply by <new deadline>, which is within the extension the law allows (<basis from the ledger>).
You may complain to <authority> if you disagree.
```
Send before the original deadline; record `extend --notified-on` in the tracker.

## Refusal or partial refusal

Fields: request and date; what is refused or withheld; the reason and the exact provision (for example manifestly unfounded or excessive, an exemption, identity not verified); the right to complain to the authority and to seek a judicial remedy; for KVKK, the complaint window to the Board under Art. 14.

## Breach communication to data subjects

Required content (GDPR Art. 34(2), referring to Art. 33(3)(b)-(d); KVKK Art. 12(5) with the Board's breach decision): in clear and plain language.

```text
Subject: Important information about your personal data

What happened: <nature of the breach, when it was discovered, in plain terms>
What information was involved: <data types>; not involved: <...>
Likely consequences for you: <...>
What we have done and will do: <measures to address the breach and limit harm>
What you can do: <specific steps: reset passwords, watch for phishing that uses <data>, contact your bank, ...>
Contact: <DPO or contact point, dedicated channel>
```

Do not include other people's data, investigation details that help attackers, or speculation. Whether communication is required, the exceptions (for example encryption that makes the data unintelligible) and the timing are decided per incident with incident-reporting-obligations.

## Breach notification to the authority: content fields

Content checklist (GDPR Art. 33(3)); information can be provided in phases when not all of it is available at once (Art. 33(4)):

- Nature of the breach incl. categories and approximate number of data subjects and of records
- Name and contact details of the DPO or other contact point
- Likely consequences
- Measures taken or proposed, incl. mitigation of adverse effects
- Reasons for any delay

KVKK uses the Board's breach notification form; fill it from the same facts. The receiving authority, the deadline and whether notification is required at all come from incident-reporting-obligations.

## Rights comparison table

Generate the period columns from the ledger (`python3 scripts/dsr_tracker.py periods`) and paste them here when a deliverable needs a side-by-side table:

| Right | GDPR / UK GDPR | KVKK | CCPA/CPRA |
|---|---|---|---|
| Access / know | Art. 15 | Art. 11(1)(a)-(c) | Right to know (1798.100, .110, .115) |
| Rectification / correct | Art. 16 | Art. 11(1)(d) | Right to correct (1798.106) |
| Erasure / delete | Art. 17 | Art. 7, 11(1)(e) | Right to delete (1798.105) |
| Restriction | Art. 18 | Not a separate right | Right to limit use of sensitive PI (1798.121) |
| Portability | Art. 20 | Not a separate right | Portable copy with access |
| Objection / opt-out | Art. 21 | Art. 11(1)(g) for exclusively automated analysis | Opt-out of sale or sharing (1798.120) |
| Notify recipients | Art. 19 | Art. 11(1)(f) | Service providers notified on deletion |
| Automated decisions | Art. 22 | Art. 11(1)(g) | Regulations on automated decision-making technology |
| Compensation | Art. 82 | Art. 11(1)(h) | Private action limited to certain breaches (1798.150) |
| Response period | Ledger `gdpr`, `uk_gdpr` | Ledger `kvkk` | Ledger `ccpa` |
