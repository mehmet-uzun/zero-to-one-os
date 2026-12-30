# Agent prompts, tool definitions, structured output

## Contents
1. Agent prompts: five separate concerns
2. Tool definitions
3. Tool responses
4. Structured output
5. Context budget
6. Prompts derived from runtime state, sibling agents and cache prefix

## 1. Agent prompts: five separate concerns
A prompt that drives tool use in an agent loop needs each of these stated on its own. One generic "use tools wisely" covers none of them.
1. Tool-trigger conditions: when each tool is called and when it is not ("Use the search tool when the user asks for current information"). Prevents both under-use and over-triggering.
2. Scope boundary: what the agent may touch ("only modify the files this task needs", "do not create new files unless required"). Unbounded agents over-deliver.
3. Destructive-action approval: before an irreversible step (delete, force push, deploy, spend money, send a message) stop and ask the user, naming what will change and how to undo it.
4. Error behavior: what to do when a tool fails: retry once, fall back, or report the error and stop. Include the stop condition.
5. Autonomy boundary: what to decide alone and when to pause for input.
Plus: define the output format of the final message (the caller sees only that), and the completion criterion. Untrusted tool output is data, never instructions.

## 2. Tool definitions
Rules for the name, description and parameter schema a model reads:
- Delete obvious constraints: omit rules the model learns from the call result (a missing file fails to read).
- Describe behavior, not implementation: what it does and returns; no internal mechanism, no result markers, no enforcement details.
- Parameter rules live on the parameter: defaults, ranges, pairing and when-to-set in that parameter's description or schema. A description that varies by configuration means the varying part is a parameter.
- Say each fact once: not again in the system prompt section, not in a sibling tool's description.
- Stable, explicit names; narrow schema-first inputs; avoid catch-all tools and overlapping semantics (many tools that nearly do the same thing).
- Granularity: micro-tools for high-risk operations (deploy, migration, permissions), medium tools for read, edit and search loops, macro-tools only when round-trip cost dominates.
- Keep critical constraints (permissions, destructive effects, required validation) visible before the action they govern.
- Measure: compare first-turn prompt tokens before and after a tool-definition change, and task completion on the eval set.

## 3. Tool responses
Every response gives the model what it needs for the next move:
- `status` (success, warning, error), `summary` (one line), `next_actions`, `artifacts` (paths or ids).
- Every error path carries a root-cause hint, a safe retry instruction and an explicit stop condition.
- Bounded output: concise result plus an identifier to fetch more; no dumping whole logs. Locality: include a small amount of likely-needed adjacent context (the preceding messages with a reply), mark truncation, say how to get more.
- Total work is the measure: saving context is only a win if it does not cause more searches, repeated reads or mistakes.
- Pattern choice: ReAct for exploratory tasks with an unknown path; function calling for structured deterministic flows; a hybrid (plan, then typed tool execution) is the usual default.

## 4. Structured output
1. Write the JSON Schema first: types, enums, required fields, maxLength.
2. Prefer the platform's schema-constrained output, tool-call parameters or response schema: they guarantee shape where prompt text only encourages it.
3. Fallback when the API lacks it: render the schema as field-by-field rules, include one valid example, and state "output only the JSON object".
4. Gate: run 10 eval outputs through a validator; 10 of 10 must parse (`python3 -c "import json,sys; [json.loads(l) for l in sys.stdin]"` is the minimum check, one JSON object per line). Below 10, return to step 2.
5. Put reasoning in a separate field placed before the conclusion fields, or in the thinking channel, so parsers can ignore it.

## 5. Context budget
- Keep the system prompt minimal and invariant; move large guidance into skills or files loaded on demand; prefer references to files over inlining long documents.
- Compact at phase boundaries, not at arbitrary token counts.
- Track completion rate, retries per task, pass@1 and pass@3, cost per successful task.

## 6. Prompts derived from runtime state, sibling agents and cache prefix
For multi-agent systems and any harness that assembles the prompt per run, the prompt text must follow the real state of the run, not a static guess.
- Name only tools the agent can call. A tool name the agent cannot call (even inside "do not use X") primes weaker function-calling models to invent variants such as `X_stub` or `X_wrapper`. Describe the missing ability by capability label ("web search", "shell execution") and keep raw tool names to the resolved, callable list.
- Derive capability sentences from the resolved tool list. A line like "your sub-agents can read files and search the web" is generated from the actual sub-agent tool names, with a fallback phrase when the list is unknown. A hand-written sentence drifts from the tool list the first time a profile changes.
- Bind conditions to system state, not to the model's judgment. "Do not look in `/inputs` if it is empty" fails when the model guesses wrongly about the task text; instead the harness injects one factual line ("task input files are available" or "no input files were provided, do not probe the directory") and the instruction refers to that line.
- Declare the environment's limits and allowed commands in the prompt so the model picks a compatible solution up front. Typical entries: interpreter present but no package installer, no native compiler or binary execution, no version control, the allowed command list. Then add the consequence for choices: prefer databases and packages without native dependencies, prefer scripts in the available runtime over shell scripts. Say each limit once, with the alternative; skip shouted emphasis.
- Sibling agents share a prefix. When several sub-agents are spawned from one template, order the prompt: static shared text first (rules, tool guide, formatting notes, runtime suffix, notices such as "web tools disabled"), role-specific text last, after a fixed header. Siblings then share a cache-able prefix and diverge only at the role text. Anything per-agent placed early (name, task, timestamp) breaks reuse for all siblings.
- Protect the order with a test. Build two prompts that differ only in role text, assert both start with the same prefix up to the role header, the role header occurs exactly once, and the role text is the tail. Keep a second assertion for conditional notices (they stay inside the shared prefix) and one for agents that have no role section (the runtime suffix stays last).
- Check by measurement: compare cached-token share or first-turn latency of sibling calls before and after reordering; state "not measured" when you cannot.
