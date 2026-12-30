# Instrumentation as a ticket plan, and proving it with a correlation ID

Use this when the change touches many files or several workers, or when a trace backend validates instrumentation. For a small change the steps in SKILL.md are enough.

## 1. Plan as edit tickets

Before editing, write the plan as a list of tickets, one per placement. Each ticket carries fields that are copied verbatim into the code, never paraphrased or guessed:

| Field | Content |
|---|---|
| `key` | stable name of the unit, used as the span name or attribute (`checkout.submit`) |
| `target` | file plus qualified function name that locates the code |
| `kind` | entry point, model call, tool call, retrieval, workflow, background job |
| `grain` | one span per run, per turn, or per call; a run-grain unit is not wrapped inside a turn-grain one |
| `required_attrs` | attributes the span must carry (identity, model, tokens, prompt version) |
| `required_children` | nested spans that must appear under it, with their own target file |

Rules:
- A missing or empty plan means stop and report; do not invent keys, anchors or grains.
- Never put secrets in captured arguments; redact before capture.
- Specialized spans (model, tool, retrieval) nest under the run span, not beside it.
- Fan-out: derive the touched files of each ticket from `target` and every `required_children[].target`. Tickets that share a file go to one worker, so two workers never edit the same file. The parent integrates the groups and owns all verification.

## 2. Approval packet before any run

Verification starts a real application run, which can have side effects and cost. Show one packet and wait for an explicit choice; any unknown field is written `needs user input` and the run does not start:

- command or input to run, and whether it is a real run or a bounded smoke run (synthetic or read-only input);
- environment and provider or model used;
- expected side effects;
- the generated correlation value;
- the number of approved attempts. A retry needs new approval unless the approval named a bounded retry count and the exact input.

## 3. Verify by correlation, not by hope

1. Generate a unique value (`verify-<random>`) and stamp it as `conversation.id` (or `session.id`) before the run.
2. Run only the approved input; flush spans (`force_flush()` in short-lived processes).
3. Query the backend for root spans with that value, polling a fixed number of times for ingestion delay (for example 6 tries, 5 s apart).
4. Require exactly one trace. Zero or several roots is a correlation failure, not a pass; fix propagation or the stamping point first.
5. Check the single trace: one root, no orphans, required attributes present, children nested as planned. Run `python3 scripts/trace_tree.py` on its export.
6. A trace larger than the backend's or checker's span limit is a reported blocker, not a partial pass.
7. Report two results separately: application outcome (did the run succeed) and instrumentation outcome (did the trace meet the plan). A successful run does not prove good instrumentation, and a failed run does not prove bad instrumentation.

If identity, nesting, payload, correlation, truncation or coverage is wrong, name the repair and return to editing before asking for another real run. Verification is read-only: it does not write spans or scores.

## 4. Coverage and unknown values

- Never zero-fill. A token count or cost that the provider did not report is omitted from the span, not set to `0`; a zero would be read as a real measurement.
- Report coverage as N of M: M instrumented components in the inventory, N that produced a conforming span. Name the silent components. This number goes into the maturity report.
