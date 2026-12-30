# Agent stack audit

Agent and LLM applications hide failures behind wrapper layers, stale memory, retry loops and transport mutations. The model is the last suspect: falsify the wrapper layers first.

## 1. The 12-layer stack

| # | Layer | What goes wrong |
|---|---|---|
| 1 | System prompt | conflicting instructions, instruction bloat, rules written for an older model |
| 2 | Session history | stale context from earlier turns injected into new ones |
| 3 | Long-term memory | pollution across sessions; old topics resurface in new conversations |
| 4 | Distillation | compressed summaries re-enter as pseudo-facts |
| 5 | Active recall | redundant re-summary layers wasting context |
| 6 | Tool selection | wrong tool routed; required tool skipped |
| 7 | Tool execution | hallucinated execution: the model says it called a tool that never ran |
| 8 | Tool interpretation | tool output misread, ignored or truncated |
| 9 | Answer shaping | format corruption in the final response |
| 10 | Platform rendering | UI, API or CLI mutates a valid answer (markdown, JSON parsing, stream fragments) |
| 11 | Hidden repair loops | silent fallback, retry or "auto-fix" agents running a second LLM pass |
| 12 | Persistence | expired state or cached artifacts reused as live evidence |

## 2. Failure patterns and their symptoms

1. **Wrapper regression.** The model answers correctly in a playground or a direct API call but worse inside the app; behavior degraded after a new prompt layer; "it worked before the last update".
2. **Memory contamination.** Unrelated past topics appear; user corrections do not stick because older memory overwrites them; memory grows without bound.
3. **Tool discipline failure.** "Must use tool X" exists only in prompt text, not in code; results look right but the tool never ran; two tools own the same responsibility.
4. **Rendering or transport corruption.** Logs show a correct answer, the user sees a broken one; output differs between terminal and UI; a fallback quietly replaces the answer before delivery.
5. **Hidden agent layers.** Repair, retry, summarization or recall agents run without explicit contracts; several layers modify the same output without coordination.

## 3. Evidence collection (read-only)

Prefer `rg`; fall back to `grep -rn` when it is missing. Adjust globs to the project.

```bash
# where the model is called (look for calls outside the main loop too)
rg -n "messages\.create|chat\.completions|\.generate\(|llm\.invoke|completion\(" --glob '!**/node_modules/**'
# tool rules that live only in prompt text
rg -n -i "must (use|call)|always (use|call)|required tool" --type md --type txt
rg -n -i "must (use|call)|always (use|call)" --glob '*prompt*'
# tool call handling and validation
rg -n "tool_use|tool_calls|toolCall|function_call|tool_result"
# fallback, retry and repair passes that may call the model again
rg -n -i "fallback|retry|repair|re-?prompt|self[-_ ]?correct|auto[-_ ]?fix"
# memory admission and persistence
rg -n -i "memory.*(add|admit|save|persist|upsert)|long[-_ ]?term|summar(y|ize).*(store|save)"
# output mutation before delivery
rg -n -i "rewrite.*(response|answer|output)|post[-_ ]?process|sanitiz|transform.*output"
# retrieval and rerank
rg -n -i "similarity_search|vector|embed|top_k|topK|rerank|cross[-_ ]?encoder"
# secrets in source (report the location and type, mask the value)
rg -n "(sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|api[_-]?key\s*[:=]\s*['\"][^'\"]{12,})" --glob '!**/*.lock'
```

Read logs or traces when the handoff provides them: the most reliable evidence of a hidden second pass or a rendering mutation is a trace where the internal answer differs from the delivered one.

## 4. Quick diagnostic questions

| # | Question | If yes |
|---|---|---|
| 1 | Can the model skip a required tool and still answer? | tool requirement not code-gated |
| 2 | Does old conversation content appear in new turns? | memory contamination |
| 3 | Is the same information in the system prompt and memory and history? | context duplication |
| 4 | Does the platform run a second model pass before delivery? | hidden repair loop |
| 5 | Does the output differ between internal generation and delivery? | rendering corruption |
| 6 | Are "must use tool X" rules only in prompt text? | tool discipline failure |
| 7 | Can the agent's own monologue become persistent memory? | memory poisoning |

## 5. Per-finding record

- **Symptom**: what the user sees.
- **Mechanism**: how the wrapper causes it.
- **Source layer**: one of the 12 (or the review section A-F).
- **Root cause**: the deepest cause you can show.
- **Evidence**: `file:line` or `log:row`; several refs when the mechanism spans files.
- **Confidence**: 0.0-1.0. Below 0.5 means inferred, not shown.
- **Smallest useful fix**.

## 6. Severity

| Level | Meaning | Action |
|---|---|---|
| critical | the agent can confidently produce wrong operational behavior, leak data or credentials, or act without authorization | fix before the next release |
| high | frequently degrades correctness or stability | fix this cycle |
| medium | correctness usually survives but output is fragile or wasteful | plan it |
| low | cosmetic or maintainability | backlog |

## 7. Fix order: code first, prompt last

1. Code-gate tool requirements: enforce in code that a required tool ran (and its result was used) before an answer is accepted.
2. Remove or narrow hidden repair agents; make any fallback explicit, logged and contract-bound.
3. Reduce context duplication across prompt, history, memory and distillation.
4. Tighten memory admission: user corrections outrank agent assertions; the agent's own monologue is not memory.
5. Tighten distillation triggers: do not compress what must stay verbatim.
6. Reduce rendering mutation: pass the answer through; validate instead of rewriting.
7. Convert internal hand-offs to typed JSON envelopes instead of free prose.
8. Only then adjust prompt text.

## 8. Anti-patterns in the review itself

- Blaming the model before falsifying wrapper-layer regressions.
- Blaming memory without showing the contamination path.
- Letting a clean current state erase a dirty historical incident in the logs.
- Treating markdown prose as a trustworthy internal protocol.
- Accepting "must use tool" in prompt text when code never enforces it.
- Leading with compliments or a summary when the system is broken.

## 9. JSON report shape (when the handoff asks for machine-readable output)

```json
{
  "schema_version": "llm-app-review.v1",
  "decision": "APPROVE | APPROVE WITH CONDITIONS | BLOCK",
  "executive_verdict": {"overall_health": "healthy | at_risk | high_risk", "primary_failure_mode": "", "most_urgent_fix": ""},
  "scope": {"target": "", "entrypoints": [], "model_stack": [], "sections": ["A", "B", "C", "D", "E", "F"], "layers_audited": []},
  "evaluation_coverage": {"harness": "present|partial|absent", "baseline": "", "thresholds": "", "slices": "", "regression_delta": "", "ci_gate": ""},
  "findings": [
    {"severity": "critical|high|medium|low", "title": "", "section": "A-F", "source_layer": "", "mechanism": "",
     "root_cause": "", "evidence_refs": ["path/file.py:42"], "confidence": 0.0, "user_impact": "", "recommended_fix": ""}
  ],
  "ordered_fix_plan": [{"order": 1, "goal": "", "why_now": "", "expected_effect": ""}],
  "handoffs": [],
  "gaps": []
}
```
