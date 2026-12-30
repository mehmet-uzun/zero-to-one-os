# Capability card schema and rules

## File shape

```json
{
  "repo_summary": "one paragraph: what the codebase is and where its AI components sit",
  "capabilities": [ { ...card... } ],
  "llm_utilities": [ { "name": "", "purpose": "", "called_by": "<parent slug_hint>", "source_path": "", "entrypoint_fn": "", "model": "", "io_contract": "in: ... -> out: ...", "cardinality": "per_run | per_row | per_candidate | unknown", "prompt_excerpt": "", "structured_output": true, "provenance": {"paths": ["path.py#L10-L30"]} } ]
}
```

A capability record:

| Field | Meaning |
|---|---|
| `name`, `slug_hint` | human name; url-safe short id, used by `called_by` |
| `description`, `source_path`, `entrypoint_fn` | purpose; entry file; function, class or variable that starts this purpose (for multi-agent frameworks the agent variable or role id, not the crew kickoff) |
| `model` | primary model id if known, else empty |
| `system_prompt_span` / `system_prompt` / `system_prompt_excerpt` | span of a literal prompt; or reconstructed assembled text with `{placeholders}`; plus a short excerpt |
| `tools_summary`, `decision_logic`, `policy_markdown` | brief prose |
| `modes[]` | stages, roles or tasks inside the purpose: `name`, `entrypoint_fn`, `source_path`, `purpose`, `routing`, `model`, `output`, `prompt_span` or `prompt`, `prompt_excerpt` |
| `capability_card` | the structured card below |
| `eval_matrix[]` | starter metrics, see `eval-seed.md` |

Card body:

| Field | Content |
|---|---|
| `task` | one precise sentence: what it does to each input |
| `modality` | `text`, `tabular`, `image`, `audio`, `code` or `multimodal` |
| `domain` | subject area |
| `input_schema`, `output_fields` | field name to type and meaning, using names the code really reads and writes |
| `expected_output` | `description` of a good output row, an `example`, and `quality_signals[]` |
| `tool_spec[]` | `name`, `purpose`, `args`, `arguments[]` (name, type, required, description), `returns`, `side_effect`, `integration`, `cluster`, `provenance[]` |
| `vocabulary` | domain terms as this product uses them |
| `success_criteria[]`, `failure_modes[]` | what success and concrete failure look like |
| `output_schema` | `required_keys`, `properties`, `provenance`; the real schema or validator the code enforces; `{}` when none |
| `constraints[]` | `rule`, `type` (`tool_discipline`, `budget`, `ordering`, `output_format`), `params`, `provenance` |
| `tool_protocol[]` | `rule`, `tools[]`, `kind` (`precondition`, `ordering`, `evidence`), `provenance` |
| `trajectory_map[]` | see below |
| `anchors[]` | `qualname` (module dotted path plus qualified name), `kind` (`entry_point`, `tool`, `function`), `file` (definition span) |
| `provenance.paths[]` | at least one real span you read |

Spans are `relative/path.py#Lstart-Lend`, 1-based, inclusive, inside the file.

## Merge, split, exclude: worked cases

| Situation | Result |
|---|---|
| A CLI with `plan`, `execute`, `review` stages sharing one run object | one capability, three modes |
| A support bot and a separate nightly summarisation job, each with its own entry and output | two capabilities |
| A crew of researcher, writer and editor agents kicked off by one function | one capability, three modes |
| A function that asks a model to compile a grading rubric for the main flow | `llm_utilities`, `called_by` the main capability |
| A retry wrapper around the provider client | excluded (transport) |
| A regex-based router with no model call | excluded (deterministic) |

## Tool side effects

| Value | Use when |
|---|---|
| `none` | pure computation |
| `read` | reads state (database select, file read, vector search) |
| `write` | mutates state (insert, file write, send, delete) |
| `external` | network or paid call outside your system (web fetch, third-party API, another model) |

Pick the strongest effect the tool can have. Cluster tools by function with a short stable noun phrase, 3 to 12 clusters for a large registry, the same string for every member.

## Prompt capture

- Literal (string constant, triple-quoted block, template in source): set the span of that literal; leave the text field empty so nothing is retyped.
- Built by code (builder function, f-strings, joins, template filled at call time): leave the span empty; write the assembled text with placeholders such as `{user_question}`.
- Never point a span at a `def` or `class`. Every capability and mode ends with readable prompt text, from one route or the other.

## Trajectory map

Walk the entrypoint control flow statically and emit the strongest claim the code supports per region. Do not assume any tracing exists.

| Claim | When | Required |
|---|---|---|
| `code_path` | control flow decides the route: pipeline, staged workflow, guard branch, retry, confirmation gate | cite the branch span |
| `declared_task` | the architecture names the unit: a mode, router arm, graph node, or a prompt-declared duty with detectable structure | quote the naming text in `prompt_quote` or cite the span; when it matches a mode, copy the mode name exactly into `mode` and slug it for `id` |
| `decision_surface` | a model chooses the route at runtime (a tool loop, free dispatch, a coding agent choosing among tools) | only the decision point: deterministic prelude, the model invocation with input, action and output, postlude to the terminals; the option space is the whole `tool_spec`; never list imagined user intents |

Precedence: an entry that contains a free tool loop is `decision_surface` even if its trigger has a name; put the name in `prompt_quote` and the trigger in `routing`.

Each entry: `id`, `name`, `mode`, `claim`, `prompt_quote`, `routing`, ordered `sequence[]` of backbone steps (`step`, `kind` of `agent_step` or `model_invocation`, `anchors`, and for model invocations `input`, `action`, `output`, `may_use`), `anchors`, `tools`, `terminal` (`emits_record`, `returns_empty`, `escalates`, `error_exit`, with what the user concretely receives), `divergences`, `provenance`.

- A step is a deliberate unit of work in plain language, never an exception class and never bookkeeping.
- Model invocations are explicit steps; list every possible output and where it goes.
- `may_use` only when the harness really restricts the tools at that step (a confirm gate, say); never a guessed intent-to-tool table.
- Terminals are outcomes, not steps.
- Anchors prefer functions that discriminate between sibling paths; the entrypoint anchor comes first.

## Verification model

Deterministic checks decide what the model may keep: anchors absent from the AST inventory are dropped, entries whose anchors are not reachable from the entry anchor are stamped `verified: false` instead of deleted, prompt spans on definitions are rejected, spans outside files are errors, and the working-tree fingerprint at scan end must equal the one at scan start.
