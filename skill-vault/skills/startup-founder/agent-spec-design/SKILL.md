---
name: agent-spec-design
description: "Specify an AI agent product before code: is an agent needed, job, tool table with authority, human approval points, guardrail limits, first test cases, cost cap, rollout. TR: ajan tasarımı, ajan spec'i, araç yetkileri, insan onayı noktaları."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Agent spec design

Produce the document a developer builds an agent from: level, job, tools, approvals, limits, first test cases, cost and rollout. No code. The expensive agent mistakes are made here: too much authority, no stop condition, no way to tell whether it works.

## When to use

- A new agent, assistant or tool-using LLM feature is about to be built for a product or a customer, and only the idea exists.
- An existing agent design needs a pre-build or pre-launch audit of authority, limits and tests.
- A request says "build an agent" and it is not clear that one is needed.

## When not to use

- A recurring or unattended loop inside a coding workflow: `agent-loop-design`.
- Building the eval suite, graders and gate: `llm-eval-harness` (this skill hands it the first cases).
- Threat modeling and injection tests of code that exists: `llm-app-security`.
- Inventory of LLM features already in a repository: `llm-capability-map`. Writing an MCP server: `mcp-server-builder`.
- Splitting today's coding task over subagents: `parallel-agent-dispatch`.

## Steps

1. **Choose the lowest level that does the job** and state why the one below fails.

   | Level | When |
   |---|---|
   | 0 rule or script | structured input, the rule can be written |
   | 1 single model call | one judgement on messy input |
   | 2 fixed workflow | known steps, some are model calls |
   | 3 single agent | the next step depends on what was found |
   | 4 several agents | separate contexts are really needed: parallel work, independent review |

   If 0 to 2 is enough, write that spec and stop.
2. **Define the job.** Goal in one sentence with a checkable result; trigger, input, output; forbidden actions; separate conditions for finished, gave up, and handed to a human; owner after launch; who the users are (staff, consumers, children).
3. **Tool table, one row each.** Name and the description the model reads (what, when, when not); input fields, types, limits; output shape and maximum size; error results and what the agent does next; authority (`read`, `write-reversible`, `irreversible`); identity it runs with and tenant isolation. Enforce limits in the tool. A limit in the prompt is a request.
4. **Approval points.** Reads in scope are free; reversible writes are free and logged; messages to customers and public posts need approval until results justify less; payment, deletion, price, contract and permission changes need approval every time. The request shows the exact action, target and effect. No answer means no action.
5. **Guardrail table.** Fill every row with a number or a mechanism, or write "not applicable":

   | Risk | Specify |
   |---|---|
   | Endless loop | step cap, time cap, no-progress stop |
   | Overspend | cost cap per run and per day, behavior at the cap |
   | Injected instructions | which inputs are data only; what they can never trigger |
   | Data leak | fields that reach the model, logs, third parties |
   | Wrong irreversible action | approval, dry run, idempotency key |
   | Invented answer | allowed sources, "I do not know" path, handover |
   | Tool or model failure | retry limit, fallback, user message |
   | Silent degradation | metric, alert, named receiver |

6. **First 20 test cases, before the build:** about 10 normal, 6 edge, 4 hostile. Columns: id, type, input, expected behavior, must not happen, scoring. Prefer checks on actions (tool called or not, limit held) over checks on wording. Real inputs with personal data removed; mark invented ones synthetic. Set the release gate now: a pass rate for normal cases, zero failures on irreversible actions and leakage. Hand the table to `llm-eval-harness`. Twenty cases catch gross errors; they do not prove an accuracy rate.
7. **Cost and rollout.** Cost per run is steps x tokens x current price; read the price from the provider's page with the date, otherwise leave the formula. Stages: internal, one customer with approval on, wider with approval relaxed action by action; each has an entry condition and a way back.
8. **Several agents only:** per role its input, output and authority; how the verifier rejects work; the round limit; who decides on disagreement.

Audit mode: run steps 1 to 6 as a checklist over the prompt, tool list and logs. Each finding has the evidence line, damage, likelihood and fix. Without logs, say the audit covers the design only.

## Output

One document in this order: recommendation and level, job, flow, tools, approvals, guardrails, test cases, cost, rollout, open decisions with a recommended option for each.

## Verification

- [ ] The level is justified against the one below
- [ ] Every tool has an authority class, error behavior and identity
- [ ] No irreversible tool without an approval row and duplicate protection
- [ ] Every guardrail row has a number, a mechanism or "not applicable"
- [ ] 20 or more cases exist, at least 4 hostile, each scorable without reading the author's mind
- [ ] No price, benchmark or model capability without a source and date

## Pitfalls

- Designing an agent because the request used the word.
- One broad tool such as "run query" instead of three narrow ones. Authority then lives in the prompt.
- Testing the answer and not the action. The agent says the refund was declined and issues it.
- Approval on everything. People stop reading; keep it for what cannot be undone.
- Several agents to look thorough. Each hand-off loses context and adds cost.
