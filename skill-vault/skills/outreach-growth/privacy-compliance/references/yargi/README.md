# Jurisdiction files

One file per regime, all with the same sections so a team can compare them line by line and add a new country without changing the method. The response periods used by the tracker live in `../source-ledger.json`, not in these files.

| File | Regime |
|---|---|
| [kvkk.md](kvkk.md) | Türkiye, Law No. 6698 (KVKK) and Board secondary rules |
| [ab-gdpr.md](ab-gdpr.md) | EU GDPR (Regulation (EU) 2016/679) and the Member State layer |
| [bk-gdpr.md](bk-gdpr.md) | UK GDPR, Data Protection Act 2018, Data (Use and Access) Act 2025 |
| [ccpa.md](ccpa.md) | California CCPA as amended by the CPRA, and CPPA regulations |

## Template for a new jurisdiction

```markdown
# <Regime>: <instrument and number>

## Sources
| Provision | Official source | Accessed | Status |
(official publisher only: gazette, legislature, authority; Accessed = date you read it, or "not verified")

## Scope
## Roles
## Lawful processing conditions
## Special categories
## Transparency
## Data subject rights (cite articles; period: ledger key <name>)
## Records, registration and fees
## Risk assessment
## Security and breach (clocks: incident-reporting-obligations)
## Transfers
## DPO or representative
## Authority and enforcement
## Differences that trip GDPR-trained teams
## To verify
```

Rules: write from the official text, cite the article for every statement, mark anything not read in the official text as "to verify", and list pending bills or proposals only under "To verify" with the label "not in force".
