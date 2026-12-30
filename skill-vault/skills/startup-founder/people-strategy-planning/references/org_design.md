# Org design

Spans of control, when to add layers, functional vs. product structure, title frameworks, career ladders, reorg process and the founder-to-professional-management transition.

## Contents

1. Core principles
2. Spans of control
3. When to add management layers
4. Functional vs. product structures
5. Title frameworks
6. Career ladders
7. Reorg playbook
8. Founder to professional management

---

## 1. Core principles

1. **Structure follows strategy.** Reorganize after the strategy shifts, not before.
2. **Optimize for the bottleneck.** Find where work slows down and design around it.
3. **Minimize coordination cost.** Org structure tends to become product architecture (Conway's law); design it on purpose.
4. **Stay flat until it breaks.** Each layer adds cost and slows decisions.
5. **Reorgs have transition costs.** Relationships reset; count the cost before restructuring.

---

## 2. Spans of control

Span of control = number of direct reports.

| Role type | Optimal | Min | Max |
|---|---|---|---|
| Manager of ICs, predictable work | 7-10 | 5 | 12 |
| Manager of ICs, complex or creative work | 5-7 | 4 | 8 |
| Manager of managers | 4-6 | 3 | 7 |
| Director / VP | 4-7 | 3 | 8 |
| Chief executive | 5-9 | 4 | 10 |

- **Too narrow (< 4 ICs):** over-management, high cost per output, the manager becomes a bottleneck.
- **Too wide (> 12 ICs):** under-management, 1:1 quality degrades, feedback loops collapse.

Wider spans work with: autonomous senior ICs, predictable well-defined work (support, operations), strong tooling and process, an experienced manager.

Narrower spans are needed for: high-complexity or undefined problems (research, early product), junior or newly promoted reports, high interdependence between reports, a player-coach manager who still does IC work.

---

## 3. When to add management layers

- Wrong reason: "we need somewhere for good people to grow."
- Right reason: "this manager has too many reports to do the job well."

### Layer triggers by company size

| Headcount | Typical structure |
|---|---|
| 0-15 | No layers; everyone reports to the founders. |
| 15-30 | First managers emerge (technical or function leads), still player-coaches. |
| 30-60 | Second layer forms: engineering splits into teams, sales gets a frontline manager, each function has a head. |
| 60-150 | Director layer in large functions: VP, directors, team managers. |
| 150+ | VP layer fully staffed; senior director / director split; clear IC, manager, senior manager, director, VP paths. |

### Rule of 7

When a manager has 7 or more reports and 1:1s are skipped regularly, feedback quality drops, or the manager cannot say how each person is doing without checking notes: split the team or hire a manager.

### Overhead

Each layer slows decisions (one more communication hop). A management role without a team is pure overhead.

Litmus test for each management role:
- Does the person have at least 4 ICs under them?
- Would removing the role speed decisions up?
- Is this a management job, or a "we ran out of IC levels" job?

---

## 4. Functional vs. product structures

### Functional (by discipline)

```
Chief executive
├── Head of Engineering
│   ├── Backend team
│   ├── Frontend team
│   └── Infrastructure
├── Head of Product
│   ├── PM (area A)
│   └── PM (area B)
└── Head of Design
    └── Designers
```

- **Best for:** early stage, under about 100 people, single product.
- **Advantage:** deep expertise, clear discipline career paths.
- **Disadvantage:** heavy cross-functional coordination; features need synchronization across silos.

### Product or pod (by product area)

```
Chief executive
├── Product area A (autonomous team: engineering manager, PM, designer, engineers)
├── Product area B (autonomous team)
└── Platform (shared services)
```

- **Best for:** several products or large user segments, 50+ people in product and engineering.
- **Advantage:** speed and autonomy; fewer cross-team dependencies per feature.
- **Disadvantage:** duplication risk, harder technical coherence, harder discipline career paths.

### When to move from functional to product

- Two or more distinct product lines that rarely share features.
- Cross-functional delivery regularly needs more than three sprints of coordination.
- Teams above 8 engineers still wait on shared resources.

### Matrix

Dual reporting (for example to an engineering manager and a PM) blurs accountability. Avoid below about 500 people.

---

## 5. Title frameworks

### Title inflation

Early companies over-title to compete with cash: a VP with two reports, a head of a function with no team.

Consequences:
- Leadership cannot be added above inflated titles without awkward conversations.
- Candidates from mature companies expect scope that matches the title.
- Internal equity breaks when one title means different things.

### Preventing it

1. VP titles require managing managers, not only ICs.
2. Director titles require managing multiple ICs or a large function.
3. At most one "Head of X" per function.
4. Document scope expectations per title before making offers.

### Example: engineering ladder

| Title | Level | Scope | Reports |
|---|---|---|---|
| Engineer I | L1 | Executes defined tasks | none |
| Engineer II | L2 | Independent delivery | none |
| Senior Engineer | L3 | Leads features, mentors | none |
| Staff Engineer | L4 | Cross-team technical leadership | none |
| Principal Engineer | L5 | Company-wide technical direction | none |
| Distinguished Engineer | L6 | Defines practice, external recognition | none |
| Engineering Manager | M1 | Team of 4-8 engineers | 4-8 ICs |
| Senior Engineering Manager | M2 | Larger team or manager of managers | 2-4 managers |
| Director of Engineering | M3 | Functional area | multiple managers |
| VP of Engineering | M4 | Engineering org | directors |
| Chief technology officer | M5 | Technical organization and strategy | VPs |

Keep the IC and management tracks explicitly separate: senior ICs must not need to manage to advance.

### Example: go-to-market ladder

| Title | Level | Focus |
|---|---|---|
| Sales development rep | S1 | Outbound prospecting |
| Account executive I | S2 | Small-business closing |
| Account executive II | S3 | Mid-market closing |
| Senior account executive | S4 | Enterprise closing |
| Strategic account executive | S5 | Named accounts, complex deals |
| Sales manager | M1 | 6-8 reps |
| Director of sales | M2 | Several teams or segments |
| VP of sales | M3 | Full sales org |
| Chief revenue officer | M4 | Sales, customer success and marketing |

---

## 6. Career ladders

A career ladder documents expectations per level in behavioral terms, not aspirations: "what does an L3 do that an L2 does not?"

Why it matters:
1. **Retention:** people can see where they are going.
2. **Consistency:** managers promote on the same criteria.
3. **Compensation:** bands anchor to levels; levels need definitions.
4. **Fairness:** removes "the manager's favorite" from promotion decisions.

Define four dimensions per level:
1. **Scope:** team, cross-team, org-wide, company-wide.
2. **Impact:** task, feature, product, business.
3. **Craft:** functional skill expectations.
4. **Influence:** self, peers, team, org.

Example, L3 vs. L4 engineer:

| Dimension | L3 Senior | L4 Staff |
|---|---|---|
| Scope | Owns features or services | Owns technical domains across teams |
| Impact | Ships features that improve user outcomes | Shapes technical direction for a product area |
| Craft | High-quality work, good design | Sets standards, contributes to architecture |
| Influence | Mentors L1-L2, reviews work | Mentors L3+, finds org-wide gaps |

Building one from scratch:
1. **Interview top performers:** "what do you do that junior peers do not?" Collect behaviors.
2. **Draft three levels** (junior, mid, senior). Add staff and principal only when enough people exist.
3. **Calibrate:** each manager rates five current employees against the draft; gaps surface immediately.
4. **Publish and iterate:** a 70% ladder in use beats a perfect one in a drawer.

---

## 7. Reorg playbook

### When a reorg is necessary
- A strategy pivot needs a different structure (single product to multi-product).
- Acquisition or team merger.
- A function is genuinely slow because of coordination overhead.
- A leadership departure creates a structural opportunity.

### When it is a mistake
- "We need to shake things up."
- Avoiding a specific personnel decision (use the right tool).
- Solving a cultural problem with structure.
- Reacting to one team's complaint without systemic evidence.

### Process (4-8 weeks)

**Weeks 1-2, diagnose:** map every role, reporting line and team output; find where work is slow, duplicated or dropped; interview 5-10 people ("what takes longer than it should? which decisions are hard to make?").

**Weeks 3-4, design options:** draft 2-3 alternatives; for each estimate coordination cost, span impact and new open roles; validate with the chief executive and one or two trusted operators. Do not crowdsource the design.

**Weeks 5-6, decide and prepare:** pick an option; finalize every reporting change; prepare a conversation for every affected person; write the business reason ("why"), not only the result.

**Weeks 7-8, communicate and implement:** individual conversations for every manager-and-above change first; team conversations led by managers second; all-hands with full context third; publish the updated org chart within 24 hours of the announcement.

### Communication sequence (non-negotiable)

1. Affected individuals first, in private.
2. Affected managers second, so they can prepare their teams.
3. Full team or company third.
4. External parties (clients, board) only if materially affected.

Never: an email blast first, no individual conversations, or people discovering the change on the org chart. The announcement package itself (messages, manager talking points, FAQ) belongs to the internal communications skill.

---

## 8. Founder to professional management

### Stage 1: founder-led (0-30 people)
Founders decide, know everyone, set culture by behavior. It works because trust and context are direct.

What breaks: decisions bottleneck at founders; new hires lack context; culture travels by osmosis, not documentation.

### Stage 2: first managers (30-80 people)
Founders can no longer manage all ICs; the first managers are usually promoted high performers.

The "strong IC, struggling manager" trap: IC skills are not management skills; promoted ICs keep doing IC work and neglect management work; nobody holds them to management output (1:1 quality, team health, feedback).

What to do:
- Train managers before promotion, not after.
- Separate management KPIs from IC KPIs.
- A monthly peer cohort for new managers.
- People-team check-ins on new managers at 30, 60 and 90 days.

### Stage 3: professional management (80-200 people)
External director and VP hires bring management skill but lack company context.

Failure modes:
- Hired too senior: a leader used to 200-person teams running a 50-person function.
- Culture clash: big-company process that kills speed.
- Authority vacuum: the new leader does not earn trust, the team ignores them, the founder keeps bypassing the hierarchy.

Mitigation:
- Hiring bar: has this person built a team from this stage to twice this size before (not just managed one at that size)?
- Explicit onboarding on how decisions are made here.
- 90-day milestones focused on relationships before any structural change.
- Founders hand off ownership explicitly and reinforce the new leader's authority in public.

### Stage 4: founder from operator to executive

Signs the transition has not happened:
- The founder is still in every technical decision.
- Teams go to the founder instead of their manager for approvals.
- The founder knows more about the team's work than its manager.
- Managers feel they must check in before acting.

What it takes:
- Written delegation of authority, not only verbal.
- Letting managers make decisions the founder would make differently.
- Consistently redirecting people to their manager.
- Measuring managers on outcomes, not only process.
- Letting managers hire and fire without founder override (final call kept only for VPs).
