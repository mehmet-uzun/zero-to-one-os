# Decision axes: flow or agent

Two independent questions decide where an automation lives.

## Axis 1: anchor (who owns the top-level control flow)
- Deterministic anchor: a graph of enumerable steps. LLM use inside is a bounded transformer (fixed-label classify, extract, summarize, one decision feeding fixed branches). Same path every run; reproducibility or auditability matters. Types: hook, command, workflow.
- Agent anchor: the model decides the next step at runtime, owns a continuing role that needs judgment, works across sessions or keeps memory. Types: subagent, skill applied by the model.
- Needs clarification: the request is silent on the deciding axis (what counts as "important", act alone or draft for review, one-shot or chat). Ask one question.
- Out of scope: a one-off content task with no trigger or reuse; just do it.

## Axis 2: embeds other
- Deterministic anchor with an embedded agent: a fixed pipeline whose middle step is open-ended ("figure out why", "investigate"). The embedding is often implicit: ask per step whether a fixed-instruction transform can do it or whether it needs per-item context weighing.
- Agent anchor with embedded flows: the agent calls fixed procedures as tools. Use this only when one tool call must run an ordered multi-step procedure or the procedure must be reusable outside the agent; direct tools are the default.

## Checks
- Degenerate shell: a deterministic design that reduces to a trigger plus one open-ended agent step doing all the work is really an agent. Re-anchor.
- Growth tiebreaker: only for a genuine tie, prefer the type that scales with likely growth (agent when novel situations or learning are implied). If a bounded flow fully satisfies the request, prefer it.
- Scheduled judgment work: default to an agent task when the open-ended duty is the whole outcome and the flow would only trigger it and deliver the result. Use a flow shell when its collection, gating, branching or delivery steps are independently meaningful and the agent owns one bounded stage.
- Split a compound request only when parts have separate lifecycles (unrelated triggers, audiences, cadences).
- Split an existing agent from its flow only when they need separate lifecycles.

## False friends
- Vocabulary ("agent", "assistant", "bot", "automate") in a task description carries no weight.
- Step count and tool count are not signals. Seven deterministic steps with no branches is a flow.
- A cron schedule is anchor-neutral.
