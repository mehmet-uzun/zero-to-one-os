# Model assignment configuration (slots)

For an LLM application with many call sites (outline, summarize, classify, agent, image, search) where each use should be tunable and roll-backable without code changes. A small config format, validated completely at startup. Complements the "model names live in configuration" guard in [gate-patterns.md](gate-patterns.md) section 8.

## 1. Concepts

- **Provider:** an account the app can call (an API key, a self-hosted server). Id chosen by you (lowercase letters, digits, dashes); a preset names the vendor and the capabilities it covers; the secret is a `${VAR}` reference, never a value.
- **Slot:** one use of AI in the product, arranged as a tree per capability (`llm` > `outline`, `content` > `content.slide`, `agent` > `agent.title`).
- **Assignment:** which provider and model a slot uses, written `provider:model` (the model id may itself contain colons), optionally with call parameters (reasoning effort, output limit) and a fallback.

```yaml
providers:
  main:    {preset: <vendor>, apiKey: ${MAIN_API_KEY}}
  local:   {preset: openai-compatible, baseUrl: http://localhost:11434/v1, models: [small-local]}
slots:
  llm: main:<default-model>                    # every chat slot without its own assignment follows this
  outline:
    model: main:<capable-model>
    fallback: main:<cheaper-model>             # tried once on a retryable failure
  content.slide: {model: local:small-local, thinking: {enabled: false}}
  agent: {model: main:<tool-calling-model>}    # slot with a requirement
  video: null                                  # capability off
lock: [video]                                  # fixed for everyone, with its subtree
allowUserKeys: false
```

## 2. Resolution rules

1. Start at the slot of the call and walk up to the capability root; the first assignment found wins, so a parent is the default for its whole subtree.
2. `null` stops the walk: the slot and every unassigned slot below it are off. A call on an off slot fails immediately with the slot name; never fall back to some other vendor.
3. Reaching the root with no assignment means unconfigured: fail with an error that names the slot.
4. Locked slots (a slot or an ancestor named in `lock`) resolve from the server file only. Elsewhere user or workspace choices win over server defaults, walked from the slot up.
5. Requirements belong to the slot and are checked against the model it resolves to, assigned or inherited (an agent slot needs tool calling; a title slot has none, so it can use a small model). A model the catalogue does not know is allowed; one it knows to lack the capability is refused.
6. A fallback belongs to the assignment and is inherited with it. It applies only to language-model slots, and only to retryable failures after the primary's own retries (transient SDK error, timeout, network error, 429, 503, empty output). Safety refusals and other 4xx never fall back. A fallback that fails the slot's requirement is not used.

## 3. Fail-fast validation

Read the file once at startup and validate everything before serving: unset `${VAR}`, unknown preset or slot, reference to an undeclared provider, a provider that does not offer the slot's capability, a lock that names a slot the file does not write, a fallback on a non-language slot, a provider-only reference where a chat slot needs a model. List every problem with its path (`providers.main.apiKey`, `slots.outline`), then refuse to start. Never print a value that came from an environment variable.

Where users may add their own providers, `allowUserKeys: false` restricts them to the declared ones.

## 4. Cost use

- Point cheap, high-volume slots (titles, query rewrites, classification) at a small tier and keep the capable tier for the slots whose quality matters; a child slot inherits the parent, so change the parent last.
- Log the resolved provider and model with each call so cost per slot is measurable, and keep the slot name in the routing log from [gate-patterns.md](gate-patterns.md).
- Roll back by editing one assignment; no code change and no redeploy of call sites.
