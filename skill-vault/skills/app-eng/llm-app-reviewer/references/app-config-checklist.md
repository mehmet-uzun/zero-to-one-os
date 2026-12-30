# Application checks: retrieval, eval policy, SDK and configuration, resilience, safety

Each section ends in a status: PASS, PASS WITH WARNINGS or FAIL, plus findings. Mark a check "not verified" when it needs something outside the read-only boundary (network, a paid run, a tool that is not installed).

## A. Retrieval (RAG apps)

- [ ] Vector store, embedding model, chunking strategy and top-k identified (file:line for each).
- [ ] Context is pruned before the model: a reranker or relevance threshold sits between vector search and the model call. Raw top-k (for example top-5) forwarded unfiltered is a finding: cosine similarity alone surfaces near-duplicates and tangential text.
- [ ] The reranker actually reorders: its scores drive the order passed on (not computed and discarded). With approved sample data, the reranked top-1 differs from the raw top-1 on at least some queries; otherwise it is a pass-through.
- [ ] Low-score fallback: when results still score poorly after rerank, the pipeline retries with adjusted parameters or declines; it does not forward whatever it has.
- [ ] "Not enough context" behavior: the system signals insufficient grounding (asks for more documents or declines) instead of answering anyway.
- [ ] Citations: claims are attributed only to retrieved, verified chunks; no free-generated text passed off as sourced.
- [ ] Same embedding model and version at index and query time; index dimension and distance metric match the model.
- [ ] Metadata filters run natively during search (not post-filtering top-k); tenant and permission filters are added by code, not by the prompt.

## B. Evaluation policy

Use only what the project already has. Do not install packages. Running an eval that calls a paid model needs the user's approval of the expected cost.

| Item | Present / partial / absent | Evidence |
|---|---|---|
| Runnable harness (RAGAS or equivalent, or the project's own) | | |
| Minimum metrics: faithfulness, context recall, context precision (RAG); task success metric (agents) | | |
| Versioned baseline dataset and its current score | | |
| Acceptance thresholds, justified by the task's risk and data quality | | |
| Slices for important query types, languages, tenants or failure modes | | |
| Allowed regression delta per metric | | |
| CI gate that fails the build on regression | | |

There is no universal near-1.0 threshold. Flag absolute scores below the project's own threshold and meaningful regressions from its baseline. No harness, or a harness that cannot run, is a blocking gap; thresholds missing is a policy gap to close before treating the pipeline as production-ready.

## D. SDK and configuration (detect the language first)

Python (`pyproject.toml`, `requirements*.txt`, `Pipfile`):
- [ ] The LLM or agent SDK is declared with a version constraint; the lockfile pins it. Note the installed version; judge "reasonably current" only from local information (lockfile dates, changelog in the vendored package). When current docs must be consulted, record a `docs-lookup` handoff instead of fetching.
- [ ] Python version constraint documented; environment reproducible (lockfile or pinned requirements).
- [ ] Syntax check without writing bytecode: `python3 -c "import ast,sys; [ast.parse(open(f).read(), f) for f in sys.argv[1:]]" <files>`.

TypeScript / JavaScript (`package.json`, `tsconfig.json`):
- [ ] SDK declared and locked; `"type": "module"` (or a matching module setup) when the SDK is ESM-only; `engines` sets the Node version.
- [ ] `tsconfig.json` module and moduleResolution support the SDK's module type; target modern enough.
- [ ] Type check only with the project's installed compiler and only when the handoff allows it: `npx --no-install tsc --noEmit`. If the compiler is not installed, mark "not verified"; never let `npx` download it.
- [ ] Build, start and typecheck scripts exist.

Both:
- [ ] Imports and client initialization follow the SDK's documented pattern; parameters passed are ones the SDK accepts.
- [ ] Streaming versus single-response handling is correct (stream consumed fully, final message assembled, partial tool input validated before use).
- [ ] Permissions or tool scopes are as narrow as the task needs; no blanket bypass modes in production paths.
- [ ] MCP servers, subagents and session handling configured explicitly and documented.
- [ ] `.env.example` lists every required variable without values; `.env` is in `.gitignore`; no key is hardcoded (report file:line and key type, value masked).
- [ ] Errors around API calls are handled with typed exception classes, not string matching.
- [ ] Model names live in configuration, not scattered through code.
- [ ] README documents setup, environment variables and how to run the evals.

Do not grade general style (formatting, naming, import order); grade SDK usage and readiness.

## E. Resilience and cost

- [ ] Retries only on transient errors (connection, rate limit 429, server 5xx), with exponential backoff and a cap; authentication and validation errors fail fast.
- [ ] Timeouts set on every external call; total wall-clock bounded (timeout x retries).
- [ ] A budget or spend check runs before a call, not only after; batch jobs fail early when the budget is exceeded.
- [ ] `max_tokens` (output cap) set per endpoint from measured output length, not one global value; truncated outputs (`max_tokens` stop reason) are treated as failures, not answers.
- [ ] Fallbacks to another model or provider are explicit, logged and tested; no silent second pass.
- [ ] Per-user rate limits and spend alerts exist for user-facing endpoints.
- [ ] Cost per request or per task is logged with model and token counts; deeper cost work goes to the cost-routing skill.

## F. Safety layers and production readiness

Defense layers, in order:
1. Input validation: injection patterns screened before the model; untrusted retrieved or fetched content isolated and treated as data.
2. System prompt hardening: explicit scope and refusal rules; the system prompt is not echoed to users.
3. Output validation: PII check, format contract validation, moderation where relevant, before returning to the client.
4. Grounding check: for RAG, factual claims verified against retrieved context (faithfulness as a soft gate).
5. Audit logging: inputs and outputs with timestamp, model version, hashed user id, latency; retention per data residency rules.

Production readiness:
- [ ] Load tested at 2x expected peak; p95 latency and error rate recorded.
- [ ] A documented failure mode for each external dependency (vector store, model API, embedding API).
- [ ] Model version pinned; previous version runnable within minutes (rollback plan).
- [ ] Per-user rate limits and monthly spend alerts.
- [ ] Safety evaluation run on an adversarial prompt set.
- [ ] Runbook for latency degradation, cost spike and safety incident.

Deep security testing (injection red-team, tool allowlists, tenant isolation attacks) is a handoff to the LLM app security skill, not part of this review.
