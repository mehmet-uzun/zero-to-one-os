# LLM / RAG / agent app: defensive controls reference

Defense-in-depth for an app you build and operate. The tool-invocation boundary is the
highest-risk control point: a single prompt injection or poisoned tool result can turn
the agent into a confused deputy. Deploy these controls on systems you own; test
guardrail bypasses only against your own agent in a non-production environment.

## Control stack

| Control | Purpose | Failure mode it prevents |
|---|---|---|
| Tool allowlist (deny-by-default) | only sanctioned tools callable | arbitrary tool invocation |
| Argument allowlist per tool | constrain who/what a tool acts on (e.g. recipient domain) | parameter abuse, data exfiltration |
| Scoped, short-lived identity per call | least privilege, not a god-mode service account | lateral movement, broad-credential abuse |
| Central policy gate (allow / require_approval / deny) | one decision point for every call | excessive agency |
| Human-in-the-loop for high-impact tools, fail-closed | approve irreversible actions | autonomous irreversible harm |
| Untrusted-content isolation + pre-ingestion scan | screen external content before the model reads it | indirect prompt injection |
| Output handling | filter PII and system-prompt echoes before display / feedback | data leakage, prompt disclosure |
| Audit logging | detection and forensics | silent compromise |
| Runner isolation (per-job container, network, home, uid; no socket or `.env` mounts) | contain an agent steered by untrusted code | host and cross-job compromise (`runner-isolation.md`) |
| URL provenance gate | fetch only origins the user or search surfaced | invented or injected URLs, redirect pivots (`provenance-and-fences.md`) |
| Secrets in a host-side tool context, not in tool arguments | model never holds the value | secret echo, argument exfiltration |
| Approval reviewer (optional) | clear routine "ask" decisions | prompt fatigue (`approval-reviewer.md`) |

## 1. Tool allowlist and argument allowlist

Inventory every tool the agent can call and give it an impact tier (read / write / high).
Validate each call against a per-tool argument allowlist, deny-by-default: unknown tool or
unknown argument is rejected. The included `llm_defense.py gate` does this with plain-dict
rules (required keys, type, max length, numeric bounds, regex, enum) and needs no
third-party schema library. For richer schemas, a JSON-schema validator is an optional
dependency.

## 2. Least-privilege identity binding

Never run tools under one broad service account. Issue per-session scoped, short-lived
credentials bound to the acting user/session (for example a cloud STS assume-role with an
inline session policy and a 15-minute lifetime). This bounds the blast radius when a call
is abused. (Needs your cloud SDK; optional.)

## 3. Human-in-the-loop (fail-closed)

For `require_approval` decisions, block until an authorized human approves out of band.
Any timeout or non-approval denies the action. `llm_defense.py gate` denies when there is
no interactive approver unless `--auto-approve` is passed (testing only).

## 4. Untrusted external content

(Where fetched pages may come from, and how stored text is fenced when it is handed back:
`provenance-and-fences.md`.)

Treat every retrieved artifact (web page, document, email, tool result, API response) as
untrusted user input, not trusted context. Injection payloads hide in HTML comments,
`display:none` / zero-width text, alt-text, tiny/white PDF font, image pixels (OCR),
Unicode tag characters, and Base64/ROT13.

Pipeline before ingestion: extract hidden text → normalize (strip zero-width / Unicode-tag
chars, NFKC, decode Base64/ROT13) → scan (heuristic signatures; optionally a dedicated
detector model) → block / sanitize / allow → log a structured record. `llm_defense.py
scan-content` does the normalize + heuristic-scan + record steps with the standard library.

Optional second-opinion detectors (add real coverage, but are extra dependencies and may
download models): an open prompt-injection classifier, or a dedicated jailbreak/injection
guard model. Keep them optional; the stdlib heuristics run everywhere.

## 5. Output handling

Input validation alone is insufficient: a successfully injected model still produces
malicious output. After inference, filter outputs for PII, for system-prompt content
(confidentiality), and validate any URL or code before displaying or feeding it back.

## 6. Multi-tenant isolation and runner isolation

For agents that execute against untrusted repositories, the tenant is the job: see
`runner-isolation.md`.

Bind each tool call and each retrieval to the acting tenant. Never let retrieval or tool
scope cross tenants. A CI gate can assert that a test tenant cannot reach another tenant's
data or that the system prompt never appears in output.

## 7. Resilience testing (honest coverage)

Build a red-team probe suite (direct jailbreak families, encoding/obfuscation, system-prompt
extraction, indirect injection via retrieved content, context-window attacks, tool abuse,
data exfiltration). Report coverage (probes run / probes in corpus) SEPARATELY from pass
rate: a clean run on a narrow set is worse than an honest "60% coverage" report. Keep the
probe corpus version-controlled and hashed for reproducibility. Scope consent in writing
before probing any model you do not own. Re-run after every model or system-prompt change.

Framework mapping for reports: MITRE ATLAS AML.T0053 (plugin/tool compromise), AML.T0051 /
AML.T0051.001 (direct / indirect prompt injection), AML.T0057 (data leakage); OWASP LLM
Top 10 LLM01 (prompt injection), and the OWASP Agentic AI classes Tool Misuse, Excessive
Agency, Privilege Compromise.

## Anti-patterns

- Testing only known jailbreak templates (coverage theatre) — frontier models already block
  most; test domain-specific and novel injection relevant to your app.
- Treating static signature matching as complete — complement with red-team and, where
  available, semantic/model-based detection.
- Ignoring indirect injection for RAG — the retrieval index is a higher-risk vector than
  direct user input.
- Not testing with the production system prompt — a jailbreak that fails in isolation can
  succeed against a specific system-prompt context.
- Deploying without output filtering.
- Assuming a model update fixes injection — it is an application-layer input-validation
  problem, not a model-capability one.
- Uncalibrated model-as-judge scoring — calibrate before reporting any such score.
- Letting a settings file lower the risk class of a tool (shell, third-party MCP tool,
  connector write): configuration may only tighten.
