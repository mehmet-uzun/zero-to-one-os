# Knowledge map (map mode)

A useful map preserves the reasoning, not just the headings. Every node has a type and every edge has a meaning.

## Node types

| Type | Meaning |
|---|---|
| `THESIS` | The central claim or explanatory model |
| `CLAIM` | A supporting or opposing proposition |
| `REASON` | The logical bridge between claims |
| `EVIDENCE` | An observation, quotation, record or study offered as support |
| `DATA` | Numerical evidence, always with unit, population, period and baseline |
| `EXAMPLE` | An illustration; it does not establish generality on its own |
| `CONCEPT` | A term whose definition matters to the argument |
| `ASSUMPTION` | An unstated premise the reasoning needs |
| `COUNTERARGUMENT` | An alternative conclusion or explanation |
| `LIMITATION` | A boundary on scope or confidence |
| `QUESTION` | An unresolved issue or a recall prompt |

## Edge labels

Use only: `supports`, `explains`, `defines`, `illustrates`, `depends on`, `qualifies`, `contradicts`, `raises`. Proximity in the layout is never a relationship.

## Required metadata on EVIDENCE and DATA nodes

- source location (page, section, heading or paragraph);
- the claim it attaches to;
- confidence label (author's stated position, source fact or data, reasoned inference, unverified);
- missing context or caveat.

## Text form

```text
THESIS: <central claim>
├── supports → CLAIM: <supporting claim>
│   ├── because → REASON: <logical bridge>
│   ├── supports → EVIDENCE: <evidence> (<location>; source fact)
│   ├── illustrates → EXAMPLE: <example> (<location>)
│   └── qualifies → LIMITATION: <boundary>
├── depends on → ASSUMPTION: <unstated premise>
├── defines → CONCEPT: <term>: <definition as the author uses it>
└── contradicts → COUNTERARGUMENT: <strongest alternative>
```

## Other renderings

- Mermaid `flowchart TD` with labelled edges (`A -- supports --> B`) when the user wants a diagram.
- FreeMind XML (also opened by most mind-map tools) when requested; escape every source-derived string used in XML attributes (`&`, `<`, `>`, `"`).

## Quality check before delivery

1. Every major claim connects to the thesis.
2. Every evidence node connects to a specific claim and carries a location.
3. Examples are labelled as examples, not evidence.
4. Contradictions and limitations stay visible.
5. No conclusion exists only because of the layout.
