# Intent routing, owner-decisions and ideal-state rows

Use this when the request is fuzzy, when deciding what to ask versus research, or when the design must be traceable to the affected user.

## 1. Clear or fuzzy outcome

Judge the desired OUTCOME, not the length of the request. Announce the verdict in one line so the user can correct it.

| Verdict | Test | Behavior |
|---|---|---|
| Clear | The user knows the outcome; only preferences or trade-offs the repo cannot answer are open. Example: "add a 5/min-per-IP rate limit to /login". | Explore first, then ask only the surviving forks (section 2), each with WHY. |
| Fuzzy | The outcome itself is open-ended. Example: "make auth better". | Do the homework: research, adopt best-practice defaults, record each in the assumptions ledger, announce them loudly. Do not interrogate. |
| On the fence | Cannot tell. | Treat as clear and ask exactly one question. Wrongly silencing the user costs more than one extra question. |

- If the user asks to be questioned ("ask me", "interview me"), route clear and ask every surviving fork instead of defaulting it.
- Fuzzy does not mean smaller: never invent a reduced "MVP" or "phase 1", and never expand into adjacent features the request or evidence does not support (name them as out of scope).
- Open the approval stage with the routing call: "I treated this as open-ended and chose defaults; if you had a specific outcome in mind, say so and I will switch to asking." A wrong fuzzy reading then costs one line.

## 2. Two filters for every candidate question

1. Could evidence answer it (repo, docs, running system)? Then look it up and present a cited confirmation, not a question.
2. Does the ideal state for the affected user settle it, or failing that the stated intent plus a defensible default? Then resolve it, record it, do not ask.

Exception: an owner-decision always survives as a question, even with a default available:

- irreversible, destructive or safety-critical actions;
- public configuration or API surface, distribution or packaging;
- a new external dependency or pinned version;
- data or schema shape;
- real spend on a paid service;
- expected scale or capacity target;
- target audience, compliance or legal limits.

Ask format: what you explored, why it did not settle the question, which part of the design forks on the answer; 2-4 options with the recommended default first (a skipped question resolves to it). Default reversible internals.

## 3. Extrinsic constraint sweep

Budget, mandated stack, scale and audience leave no trace in the repo, so exploration never finds them. Sweep these four axes once per design and classify each as explored, defaulted (with ledger entry) or asked. An axis not swept is a silent assumption.

## 4. Assumptions ledger (fuzzy path and defaulted forks)

| Assumption | Default adopted | Rationale | Reversible? |
|---|---|---|---|

The ledger is the audit trail; no numeric scoring. Escalate to one focused question only a default that is irreversible, destructive, safety-critical or commits spend the user never authorized. Run one contrarian pass on the highest-leverage default: is this constraint real or habitual, does a default add complexity the request never asked for? The pass targets incidental complexity (extra abstraction, speculative capacity), never the feature set; fold a reframe in only as a recommended default with rationale.

## 5. Affected user, ideal state, gap rows

Before the first approach, name who the result touches (a customer, another developer, a program or agent consuming it; often several) and how each uses it today and afterwards.

- Ideal-state rows (IS-n): one per property, with its reason: what they do, what they see, what never breaks for them.
- Gap rows (GAP-n): every difference between the ideal state and today, each with its reason.
- Hold every fork against these rows. Each design element closes at least one gap row; each IS row maps to a success check in the design file (IS row, delivering element, proving check).
- If the ideal state is larger than the literal request, say so in one line and design for the ideal state; scope is still the user's call (step 8 of the main flow).

## 6. Components lock

From the request plus exploration, list the 1-6 top-level components that can succeed or fail independently and confirm them in one message. Do not collapse to one component because the request looks small. Every design element traces to a component.

## 7. Handoff notes for the plan stage

- Every executable item in the plan is a checkbox row with an exact path, an acceptance check and a failure check; leave the implementer no judgment call.
- Add a final verification wave: plan compliance, code quality, manual run, and ideal-state fidelity (delivered behavior against every IS row, 1:1; a shortfall becomes a new task, not a note).
- Dispatch independent research in parallel and treat subagent output as claims until verified.
- Stop exploring a question once evidence answers it or two waves add nothing new.
