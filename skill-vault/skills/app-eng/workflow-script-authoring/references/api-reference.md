# Workflow script API reference

Surface of the Workflow tool as this skill's scripts and linter assume it. Version note: written against the runtime behavior documented for Claude Code v2.1.2xx. If this file disagrees with the host's own workflow reference (for Claude Code, load the bundled `/workflow-authoring` skill), the host wins. Re-check any global marked "verify" below against the host before relying on it.

A script has two parts in order: a `meta` literal, then an async body with top-level `await` that uses the injected globals.

## 1. `meta`

`meta` is the first statement and a pure object literal: no variables, spreads, template strings or calls. Reserved keys (`__proto__`, `constructor`, `prototype`) are rejected. If it is not literal, the workflow drops out of `/` autocomplete.

```js
export const meta = {
  name: 'workflow-name',            // required
  description: 'One-line summary',  // required
  whenToUse: 'When to run this',    // optional
  phases: [{ title: 'Phase Name', detail: 'Description', model: 'haiku' }]  // optional
}
```

If you list `phases`, each title must equal the string passed to `phase()`; a `phase()` title without an entry gets its own progress group.

## 2. Globals

| Global | Signature | Returns |
|---|---|---|
| `agent()` | `agent(prompt, opts?)` | text, or a validated object when `schema` is set; `null` if stopped or unrecoverable |
| `pipeline()` | `pipeline(items, ...stages)` | per-item results, streamed, no barrier; `null` entries are kept |
| `parallel()` | `parallel(thunks)` | all results after a barrier |
| `phase()` | `phase(title)` | groups later agents under a heading |
| `log()` | `log(message)` | message above the phases |
| `args` | any | input passed at launch; `undefined` when omitted |
| `budget` | `{ total, spent(), remaining() }` | verify in the host: token tracking for loop guards |
| `workflow()` | `workflow(nameOrRef, args?)` | verify in the host: nested workflow, one level |

The script `return`s its result; only that final answer reaches the main conversation.

## 3. `agent()` options

```js
agent(prompt, {
  label: 'string',            // display name
  phase: 'phase-name',        // progress group
  schema: { type: 'object' }, // JSON Schema: the sub-agent must return matching JSON
  model: 'haiku',             // 'haiku' | 'sonnet' | 'opus' | 'inherit' | full model id
  isolation: 'worktree',      // run in an isolated git worktree
  agentType: 'name',          // custom sub-agent type
  stallMs: 180000             // stall timeout override
})
```

- Always pass `model` explicitly; an omitted model runs on the session model, often the most expensive.
- Schema is checked before the sub-agent starts; a provably contradictory schema (for example a `required` key that `additionalProperties: false` forbids) fails the call. Output that still fails validation after five attempts fails the call with the last validation error.
- Agents with the same model, effort, agent type, tools, schema and working directory share a prompt-cache prefix; a fan-out starts the first agent and releases siblings shortly after so they read the cache.

## 4. `pipeline()` vs `parallel()`

`pipeline(items, stage1, stage2, ...)`: each item flows through all stages on its own; stage callbacks get `(prevResult, originalItem, index)`. Default for multi-stage work.

`parallel(thunks)`: runs `() => agent(...)` thunks together and waits for all. Use only when the next step needs the whole set (dedup, merge, count-based exit). Bare promises are wrong: `parallel([() => agent(a), () => agent(b)])`.

## 5. Limits

| Limit | Value |
|---|---|
| Agents per run | 1000 total |
| Concurrent agents | up to 16, fewer on small machines (env var can change it) |
| Items in one `parallel()` or `pipeline()` call | 4096, a longer list errors |
| Script size | 524,288 bytes |
| Per-agent stall | about 3 minutes, then abort and retry |

## 6. Sandbox

- `Date.now()`, `Math.random()` and argless `new Date()` throw: they break resume. Pass timestamps through `args`; vary prompts by index instead of randomness.
- No filesystem, shell, network or `require`; `import()` fails before the run starts. Agents do that work.
- No mid-run user input. For sign-off between stages, run each stage as its own workflow.

## 7. Execution and resume

1. The runtime saves the script under the session directory and runs it in the background.
2. A journal records each `agent()` call by a hash of its prompt and options.
3. Relaunch with the same script in the same session: completed calls return saved results; the first call whose prompt differs, and every call after it, runs again. A failed agent reruns together with every agent started after it, so a mid-fan-out failure re-runs finished work.
4. Option changes that invalidate the cache: `schema`, `model`, `isolation`, `agentType`. `label` and `phase` do not.

## 8. Saving, passing input, distributing

- Save to `.claude/workflows/` (project) or `~/.claude/workflows/` (personal); the file runs as `/<name>`. After editing a saved file, reload skills and run it again.
- Plugin workflows live in the plugin's `workflows/` folder and run as `/<plugin>:<name>`.
- Input arrives as `args`, structured; read fields directly.
- Workflows can be switched off by a setting or environment variable; if the tool is missing, say so and fall back to subagents.
