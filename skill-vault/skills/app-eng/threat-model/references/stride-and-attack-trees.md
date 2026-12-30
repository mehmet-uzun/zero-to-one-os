# STRIDE, attack trees and diagram rules

## STRIDE categories

| Category | Question | Control family |
|---|---|---|
| Spoofing | Can an attacker pretend to be someone or something else? | Authentication |
| Tampering | Can an attacker modify data in transit or at rest, or the logic? | Integrity |
| Repudiation | Can an actor deny an action, or can the record be altered? | Logging and audit |
| Information disclosure | Can an attacker read data they should not? | Encryption and access control |
| Denial of service | Can an attacker disrupt availability? | Rate limits, quotas, redundancy |
| Elevation of privilege | Can an attacker gain rights they should not have? | Authorization and least privilege |

### Questions per category

- Spoofing: Can a user be impersonated? Are tokens validated on every request (signature, algorithm, expiry, issuer, audience)? Can session identifiers be predicted or stolen? Is a second factor available where it matters?
- Tampering: Can data be modified in transit or at rest? Are inputs validated at the boundary? Can parameters or hidden fields change logic? Are updates, artifacts and messages integrity-checked?
- Repudiation: Are security-relevant actions logged with the actor? Can logs be altered or deleted by the actors they record? Are timestamps reliable?
- Information disclosure: Is sensitive data encrypted at rest and in transit? Do errors reveal internals? Are object and property level access controls enforced? Do caches or logs hold sensitive data?
- Denial of service: Are there rate limits, size limits and timeouts? Can one request trigger unbounded work (regex, decompression, recursion, fan-out)? Are there single points of failure?
- Elevation of privilege: Are authorization checks consistent across every path to an action? Can users reach other users' resources? Can a parameter change a role or scope? Is least privilege applied to services and workloads?

## STRIDE per element

| DFD element | S | T | R | I | D | E |
|---|---|---|---|---|---|---|
| External entity | x |  | x |  |  |  |
| Process | x | x | x | x | x | x |
| Data store |  | x | x | x | x |  |
| Data flow |  | x |  | x | x |  |

Apply each marked category to each element; record a threat or a one-line reason it does not apply.

## STRIDE per interaction

For flows that cross a trust boundary, ask the category questions of the interaction itself:

| Source -> target | Threats to consider |
|---|---|
| External entity -> process | spoofing the sender, tampering with the request, the sender denying it, exposure in transit, flooding the process, exploiting the process to gain privilege |
| Process -> data store | tampering with stored data, the process denying a change, unauthorized reads, exhausting storage |
| Process -> process | one process spoofing another, tampering with inter-process data, leakage between them, one overwhelming the other, gaining the other's privileges |

Rank boundary crossings by the gap in trust between the two sides: an unauthenticated internet client reaching an internal process is a larger gap than one internal service calling another. Unencrypted flows across a boundary deserve a threat even when the code looks correct.

## Attack trees

An attack tree decomposes one attacker goal.

- Root: the goal ("read another tenant's invoices").
- OR node: any one child achieves the parent.
- AND node: all children are required.
- Leaf: an atomic step with attributes: cost (free, low, medium, high), skill (low, medium, high, expert), time (hours, days, weeks), detection risk (none, low, medium, high), and whether it needs an insider or physical access. Attach mitigations to the leaves they block.

### Path math

Score each leaf on a small ordinal scale (for example cost free=0, low=1, medium=2, high=3; difficulty trivial=1 ... expert=5). Then, from the leaves up:

| Node | Cost | Difficulty | Detection risk |
|---|---|---|---|
| OR | minimum of the children | minimum of the children | minimum of the children |
| AND | sum of the children | maximum of the children | maximum of the children |

- The cheapest path follows the minimum-cost child at every OR node and all children at every AND node. That path is the attacker's most likely route and the first defense priority.
- Enumerate all root-to-leaf paths (an AND node contributes the combination of its children). Count how many paths each node sits on: nodes on the most paths are critical nodes; mitigating one blocks many attacks.
- Mitigation coverage: a path is blocked when at least one of its leaves is mitigated. Coverage = blocked paths / all paths. Prioritize mitigations by the number of open paths they would block, then by the cost of the path they block (cheapest first).
- Unmitigated leaves on the cheapest path are gaps to report.

### Worked example (account takeover)

- G1 OR: take over a user account
  - S1 OR: steal credentials
    - A1 phishing (cost low, difficulty low, detection medium); mitigations: awareness, mail filtering
    - A2 credential stuffing (cost low, difficulty trivial, detection high); mitigations: rate limiting, second factor, breached-password checks
  - S2 OR: bypass authentication
    - A3 session hijacking (cost low, difficulty medium, detection low); mitigations: secure session handling, TLS only
  - S3 AND: abuse account recovery
    - A4 gather personal data (cost free, difficulty low, detection none)
    - A5 social-engineer the support desk (cost free, difficulty medium, detection medium); mitigation: recovery verification procedure

Cheapest by difficulty: A2 alone (trivial). Cheapest by cost: S3 (free + free) but it needs both leaves. Rate limiting plus a second factor block A2; the second factor also weakens A1, so it sits on more open paths and comes first.

## Mermaid rules

Diagrams must render cleanly in common viewers:

- Use `flowchart TD` or `flowchart LR` and only `-->` arrows.
- Node IDs use letters, digits and underscores only; labels are quoted: `A["Label"]`. Do not use shape syntax such as `A(Label)` or `A((Label))`.
- No `title` lines and no `style` or `classDef` directives.
- Edge labels are plain words: `-->|label|`; no braces, brackets, parentheses or quotes inside them (drop the label if needed).
- Keep node labels short; no file paths, URLs or socket paths (put those in prose).
- For trust zones, a `subgraph` with a plain title is fine.
- For attack trees, put the node type in the label text (`"OR: Steal credentials"`, `"AND: Abuse recovery"`) and the leaf attributes in parentheses inside the quoted label.

## Risk matrix

| Likelihood \ Impact | low | medium | high |
|---|---|---|---|
| low | low | low | medium |
| medium | low | medium | high |
| high | medium | high | critical |

Adjust down one step when an existing control with evidence materially reduces likelihood or impact; say which control.
