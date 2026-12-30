# Lens: security surface

What new attack surface does this diff touch, and is each piece protected? This is a diff-level pass. A repository-wide audit with verified exploitability is `security-scan`; threat modeling is `threat-model`.

Priority of what you report: security vulnerabilities, then bugs that weaken security. Skip style.

## 1. Complete input

- Read the full diff. If output is truncated, read each changed file until you have seen every changed line.
- List every changed file before going further.

## 2. Map the attack surface, per changed file

For each file, list:

- user inputs: request params, headers, body, URL parts, file uploads, webhook payloads, messages from queues;
- database queries;
- authentication and authorization checks;
- session and state operations;
- external calls (HTTP, SDKs, subprocesses);
- cryptographic operations (hashing, signing, encryption, random values);
- data that crosses a trust boundary as authority: persisted, resumed, provider-supplied or model-generated data that decides identity, permissions, file paths or cleanup.

## 3. Checklist: mark every item for every file

- [ ] **Injection:** SQL, NoSQL, command, template, header, LDAP. Parameterized APIs only. Prompt injection: untrusted content reaching a model prompt is treated as data and cannot trigger privileged tool calls.
- [ ] **XSS:** every output to HTML or templates escaped, model output included; raw-HTML sinks sanitized at the call site; URLs bound to `href`/`src` restricted to safe schemes (no `javascript:` or `data:`).
- [ ] **Authentication:** every protected operation checks it.
- [ ] **Authorization / IDOR:** access to the specific object is verified (ownership, tenant), not just "logged in".
- [ ] **CSRF:** state-changing operations protected, or the exemption is justified (pure token API, signed webhook).
- [ ] **Race conditions:** time-of-check to time-of-use in read-then-write, especially balances, quotas and permissions.
- [ ] **Session:** fixation, expiry, `Secure`/`HttpOnly`/`SameSite` flags; no session tokens in `localStorage`.
- [ ] **Cryptography:** secure random source, current algorithms, no home-made crypto, no weak hashes (MD5, SHA-1) for security, signatures verified (for example JWTs), no secrets in logs.
- [ ] **Secrets:** none in code, committed config or client bundles (public env-var prefixes ship to the browser).
- [ ] **Path traversal and file handling:** user-controlled paths normalized and prefix-checked; uploads checked for type, size and extension.
- [ ] **Outbound requests and redirects:** user-controlled URLs restricted (SSRF, open redirect).
- [ ] **Unsafe deserialization:** no `pickle`, `unserialize`, Java object streams, YAML full loaders or polymorphic JSON type handling on untrusted data.
- [ ] **Information disclosure:** error messages, stack traces, debug mode, logs with personal data or tokens, timing differences on secret comparisons.
- [ ] **Denial of service:** unbounded loops, payload sizes, regexes with catastrophic backtracking, missing rate limits on expensive or auth endpoints.
- [ ] **Attacker-sized allocations:** any allocation, buffer or collection whose size an untrusted input can influence is checked against a budget before it is allocated, on the size actually allocated. A combined allocation (concatenation, merge, growth) checks the combined size, not just each input. A time or CPU check does not replace this: it only sees memory that already exists. Do not flag small bounded results or sizes a correct outer check already covers.
- [ ] **Hostile frames:** messages, frames, snapshots or dumps arriving from another process, a plugin or a sandboxed child are hostile: decoding and conversion validate everything and never panic or abort. One loaded through the host's own verified, trusted path is trusted by contract; absent validation there is not a finding.
- [ ] **Business logic:** edge cases, state-machine violations, numeric overflow, negative quantities, replay of one-time actions.

## 3b. Calibrate severity by blast radius

Rate a defect by where it lands, not by the bug in isolation. The same panic or crash is contained in a disposable worker (the process dies and the parent replaces it), so rank it lower; in host or parent code, a long-lived service or a library embedded in-process it takes the application down, so rank it higher. A confirmed sandbox or mount escape, or a memory-safety defect (use-after-free, out-of-bounds, aliasing violation), is CRITICAL. Name the blast radius in the finding. Hold changes to the repo's declared safety-critical files (sandbox boundary, path validation, allocator or ownership core) to the CRITICAL bar and demand justification in the diff.

## 4. Verify each candidate

- Is it already handled elsewhere in the changed code or by a framework default (middleware, ORM parameterization, template auto-escaping)?
- Is there an existing test covering the scenario?
- Read the surrounding context; trace from attacker-controlled input through the actual trust boundary to the protected outcome. A security label without that trace is not a finding.

## 5. Pre-conclusion audit (required before the report)

1. List every file reviewed and confirm it was read completely.
2. List every checklist item and mark it "issue found" or "clean".
3. List the areas you could not fully verify, and why.

Only then write findings.

## Output per finding

`<path>:<line>`, severity (CRITICAL / HIGH / MEDIUM / LOW), the problem, the evidence that it is real (not handled elsewhere, no test, reachable from input), the fix, and a reference (OWASP category, RFC or standard) when it helps. If nothing significant is found, say so; do not invent issues. Report only; the author decides what to change.
