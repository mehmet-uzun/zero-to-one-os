# Intake forms and output format

## Stage 1 intake (always)

Collect only what the legal screen needs. Use aliases for every legal entity; real names stay with the user.

### Entity and regime matrix

| Alias | Member states of establishment | Affected service, product or processing | NIS2 candidate (sector, size band) | GDPR / national data law role | DORA category | CRA role | Other sector |
|---|---|---|---|---|---|---|---|
| Entity A | | | essential / important / no / unknown | controller / processor / none | financial entity / ICT third-party provider / none | manufacturer / importer / distributor / steward / none | |

Roles are independent per regime; one entity can hold several, and group companies can hold different ones.

### Incident facts (coarse)

- Class: ransomware, data exfiltration, unauthorised access, ICT outage, integrity loss, exploited vulnerability, other.
- Impact bands: service down (users in orders of magnitude, duration band), data possibly accessed, data confirmed exfiltrated, cross-border effects.
- Ongoing or contained; prior notifications already sent (to whom, when).

### Timestamps per entity and regime

| Alias | Regime | Trigger event as the provision words it | Timestamp with UTC offset | Source of the timestamp | Confidence |
|---|---|---|---|---|---|
| Entity A | GDPR | became aware of the breach | 2026-10-01T09:30+03:00 | SOC ticket | confirmed |
| Entity A | DORA | classified as major | | | |

Never reuse one entity's timestamp for another, or one regime's trigger for another.

## Stage 2 intake (only when a fetched test needs it)

Ask for the specific fact a provision turns on, generalised: where decisions on purposes and means are taken (GDPR Art. 4(16)); when a product version was placed on the market (CRA Art. 69); the entity's size band (NIS2 Art. 2); the classification criteria values (DORA RTS).

## Output

### 1. Notification map

| Entity | Regime | Duty (incl. communications to users, clients, data subjects) | In force for this incident? | Trigger test met? | Receiving body (as resolved) | Period as served + trigger event | Applied to this entity's timestamp | Citation (article + source URL) |
|---|---|---|---|---|---|---|---|---|

- "Period as served" is a verbatim quote. "Applied" is the line from `notify_clock.py` (start + period = deadline, in UTC and local time).
- "Receiving body" shows the authority class with its citation and either a concrete name from a fetched designation or `regulatory basis unresolved`.

### 2. Regimes ruled out and regimes not evaluated

- Ruled out: regime, the fetched test it fails, citation.
- Not evaluated: sector or national regimes outside this method that the facts suggest.

### 3. Research log

Searches run (query terms, scope), relaxed matches labelled as such, and every item in one of three outcome classes, kept distinct:

| Outcome | Meaning | What to write |
|---|---|---|
| No matching provision | Searches completed and nothing relevant was served | The searches run; no conclusion that a duty exists or not beyond that |
| Retrieval incomplete | Error, timeout, quota, truncation | The failure; draw no legal conclusion from it |
| Answered with citations | Duty, period and recipient from fetched text | The citations |

Anything left without a fetched legal basis is `regulatory basis unresolved`.

### 4. Closing note

"Cited research support for professional review under time pressure; not legal advice. Notification texts are out of scope."

## Example skeleton

```markdown
# Notification map: INC-7 (as of 2026-10-02T12:00Z)
| Entity | Regime | Duty | In force? | Test met? | Receiving body | Period as served | Applied | Citation |
| Entity A | GDPR | Art. 33(1) notify lead supervisory authority | yes (Art. 99) | yes: Art. 4(12) breach, risk not excluded | lead authority under Art. 56: concrete name unresolved | "<quote>" from awareness | 2026-10-01T09:30+03:00 + <n> hours = ... | Art. 33(1), <EUR-Lex URL> |
| Entity B | NIS2 (national act) | early warning to CSIRT | check national act commencement | significance test: pending classification facts | CSIRT per national act: <name from fetched row> | "<quote>" | ... | <national gazette URL> |
Ruled out: Entity B under DORA (Art. 2(1): not a listed financial entity).
Not evaluated: telecom sector rules (Entity B operates a network).
Retrieval incomplete: national designation search for Member State X timed out.
```
