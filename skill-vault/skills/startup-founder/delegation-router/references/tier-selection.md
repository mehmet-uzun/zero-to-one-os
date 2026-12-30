# Tier and effort selection

Tiers describe the work. The work-shape table never names a model, so it survives model releases. Map each tier to what the environment offers: a small and fast model, a general coding model, the strongest available model.

## One tier vocabulary

This is the only tier dictionary. Other vocabularies map onto it; model names come from one place, the profile key `routing.model_tiers` (keys `fast`, `balanced`, `deep`; a key the profile does not set keeps its default).

| Tier | Default model (`routing.model_tiers`) | z2o-startup-founder `model_kademesi` (catalog steps, agents) | Router decision `model_tier` (am-route/1, am-toolchain/1) |
|---|---|---|---|
| `fast` | `haiku` | `specialist` when the step is state reading or a deterministic check | `fast` |
| `balanced` | `sonnet` | `lead`; `specialist` when the step needs interpretation | `balanced` |
| `deep` | `opus` | `director` | `deep` |

An explicit model in an agent definition or in the call wins over this table: the appbuilder agents keep their own `model:` lines (`opus` for directors, `sonnet` for leads and specialists), and the independent reviewers `independent-verifier` and `code-reviewer` keep `model: opus`. Agents that host recipes of mixed difficulty (`readonly-worker`, `readonly-runner`, `scoped-task-worker`, `build-fixer`) have no model line on purpose: the caller picks the tier per task.

The agent-scope gate logs one `route-events.jsonl` line per Agent call with `kaynak: "ajan"`, `model_onerilen`, `model_kullanilan`, `model_uygulanacak` and `uygulanmama`. A suggestion is made only for an agent whose definition has no model field or `model: inherit` and when the call passes no model. Its tier is the `model_tier` of the last router decision of the same session; without one, the asymmetric rule below decides (a risky action or `irreversible_p` of 0.5 or more is `deep`; no confidence means `balanced`, never down). The flag `jev-router ajan_modeli` sets the phase: `oneri` (phase A) logs only; `uygula` (phase B) also writes the model into the call when a rule fires, except for scoped agents or when `CLAUDE_CODE_SUBAGENT_MODEL` is set; `kapali` turns it off (`/z2o-commands:toggle set jev-router ajan_modeli kapali`). Most calls end without a rule, so do not rely on the gate to set a model.

## Main model above the deep tier

When the main session runs a model priced above the deep tier (as of November 2026: Fable), an agent with no model line inherits it. Then pass the model explicitly on every Agent call and on every workflow `agent()` call (`opts.model`), chosen by the work shape below; use the main model in a subagent only when the user asks for it. Keep it on the call, not in a new agent file.

## Work shape per tier

| Tier | The work is | Typical examples |
|---|---|---|
| Fast | Mechanical and local, with explicit checks | Fixtures, extraction, renames, doc updates, an isolated helper, formatting |
| Balanced | Ordinary engineering | A bounded feature, a bug with a known area, a moderate investigation |
| Deep | Hard or high-stakes | Ambiguous requirements, hard or intermittent debugging, cross-cutting design, independent review of a large diff, any irreversible action |

## Asymmetric confidence

Spending more and spending less are not equal mistakes.

- Move to a bigger tier or more effort when you are even mildly unsure (confidence around 0.3). A wrong move costs money.
- Move to a smaller tier or less effort only when you are clearly sure (confidence around 0.6 or higher). A wrong move gives the task too little capability.
- If you cannot say how sure you are, never move down.
- A risky task takes the deep tier with real reasoning, regardless of confidence.

## What counts as risky

Risk is about the action, not the topic.

- Risky: changing a live system, touching production configuration, using credentials, spending money, deleting or rewriting data that cannot be restored, publishing or sending.
- Not risky: writing code that handles payments, reading logs, drafting a migration that is only reviewed, editing a local file under version control.

## Effort

Set reasoning effort once at the start of a turn. Low for mechanical work, higher for diagnosis, design and review. A subagent's effort can be set in the agent's frontmatter, with `opts.effort` on a workflow `agent()` call and, since Claude Code 2.1.292, on the Agent call; when none is given it inherits the session's level. Choose the model by work shape first, then move effort one step if the task needs it. Use `xhigh` only where a measured gain justifies it.

## Cache cost

Changing the main loop's model mid-session invalidates the prompt cache. On a long context, re-reading that context at the new model can cost more than the cheaper tier saves. Default: do not switch the main model; route work to subagents, which start with their own context and cost nothing to configure. Measure your own sessions before changing that default.

## Cost evidence

Do not compare models by running paid calls. For price-sensitive choices consult the provider's current published model and pricing pages, and separate subscription allowance from API token prices. Task cost also includes context transfer, reasoning, retries and the host's verification. If the sources cannot be checked, leave numbers out and label the cost assumption. Never promise savings without evidence, and never call one model universally stronger.
