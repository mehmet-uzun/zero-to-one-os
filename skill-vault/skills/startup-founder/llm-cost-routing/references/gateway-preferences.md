# Gateway routing preferences: data policy and fallbacks

For apps that reach several providers through one multi-provider gateway (hosted or self-hosted). The gateway can filter providers per request; set the filters from your data policy, not only from price. This is privacy and reliability configuration, not a savings lever.

## 1. Request-level preferences (typical fields)

| Field | Effect | Use |
|---|---|---|
| data collection `deny` | only providers that do not store prompts non-transiently or train on them | default for any personal or customer content |
| zero data retention `true` | only endpoints that do not retain prompts | stricter; fewer endpoints, may raise price or fail |
| allow fallbacks `false` | use only the primary or ordered providers; return the upstream error | when a fallback would break the data policy |
| require parameters `true` | skip providers that do not support every parameter you send (tool calling, structured output) | otherwise a provider silently ignores unsupported parameters |
| order, only, ignore | explicit provider sequence, allowlist, denylist | pin known-good providers; ban a failing one |
| max price | per-token or per-request ceiling | hard cost cap on one call |
| preferred latency or throughput | deprioritizes slow endpoints | interactive paths; note it may move traffic to a fallback model |
| quantization filter | accept only listed quantization levels | quality-sensitive tasks |

If no provider meets the requirement the request errors; treat that as the correct fail-closed outcome and surface it, do not relax the filter automatically.

## 2. Rules

1. Choose the preference set per data class: public content, internal, personal or customer. Store it next to the slot assignments ([slot-config.md](slot-config.md)), not in call sites.
2. When falling back to another provider after a failure, re-check `require parameters`: a fallback that ignores tool-call parameters turns a tool loop into plain prose.
3. Retention and training guarantees are the provider's own statements, and they differ by provider and plan. Verify them from the provider's current terms for the exact endpoint, and record the date; do not infer them from a flag name alone.
4. A gateway is a third party that sees the prompts. Anything that must not leave the machine stays on a local model, whatever the gateway's flags say. State the data egress to the user before enabling a gateway for sensitive traffic.
5. Do not install third-party helper skills or plugins offered in a gateway's documentation as part of this work; evaluate them separately.
6. Pin the gateway SDK version and read the installed version's docs ([llm-api-integration](../../llm-api-integration/SKILL.md)).

## 3. Verification

A dry request per data class that asserts: the chosen provider is on the allowlist, the response metadata names it, and a deliberately unsatisfiable preference returns an error instead of a response.
