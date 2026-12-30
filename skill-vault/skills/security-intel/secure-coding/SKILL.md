---
name: secure-coding
description: "Secure-by-default rules while writing code or judging one snippet: per-stack references, input validation, auth checks, crypto. Not a repo scan. Güvenli kodla, girdi doğrulama, güvenli varsayılan."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# Secure coding

Load the security rules for the language and framework in front of you on demand, write secure code by default, and flag only high-impact problems in the code you touch, with a concrete fix.

## When to use

- Writing or changing code that handles input, authentication or sessions, authorization, secrets, crypto, files, outbound requests, templates or HTML, deserialization, or a Dockerfile or Kubernetes manifest.
- The user asks one security question about a snippet ("is this safe?", "how should I validate this?", "is this auth check right?").
- Starting a new project or feature and the secure defaults for its stack are needed.

## When not to use

| The user wants | Use instead |
|---|---|
| A whole repository, branch, PR or commit scanned for vulnerabilities with verified findings | `security-scan` workflow (the bundled `/security-review` is a quick single pass over pending changes) |
| A threat model of a system or design | `threat-model` |
| Server-side authentication or authorization designed (sessions, JWT, OAuth, RBAC, tenant isolation) | `backend-access-control` (this skill gives the snippet-level rules) |
| Dependencies, lockfiles, CI workflows or image supply chain | `supply-chain-audit` |
| A leaked secret, rotation, `.env` handling | `secrets-management` |
| Controls for an LLM, RAG or agent application | `llm-app-security` |
| A proxy or gateway that attaches a stored or user-supplied API key to forwarded requests (key to endpoint binding, spend limits) | `credentialed-proxy-hardening` |
| Building or publishing container images, cluster operations | `container-images`, `container-orchestration` |
| Testing a running application | `authorized-dynamic-testing` |

## Steps

1. **Identify every language and framework in scope.** Read the manifests (`package.json`, `requirements.txt`, `pyproject.toml`, `go.mod`, ...) and the files you are editing. For a web app, identify both the frontend and the backend stack. Note the evidence in one line.
2. **Load the matching references, only those.** File names follow `<language>-<framework>-<stack>-security.md`; also load the `general` file for the language when one exists. For a web app with an unspecified frontend, add `javascript-general-web-frontend-security.md`.

   | Stack | Reference |
   |---|---|
   | Python Django | [references/python-django-web-server-security.md](references/python-django-web-server-security.md) |
   | Python Flask | [references/python-flask-web-server-security.md](references/python-flask-web-server-security.md) |
   | Python FastAPI | [references/python-fastapi-web-server-security.md](references/python-fastapi-web-server-security.md) |
   | Node Express | [references/javascript-express-web-server-security.md](references/javascript-express-web-server-security.md) |
   | Next.js | [references/javascript-typescript-nextjs-web-server-security.md](references/javascript-typescript-nextjs-web-server-security.md) |
   | React | [references/javascript-typescript-react-web-frontend-security.md](references/javascript-typescript-react-web-frontend-security.md) |
   | Vue | [references/javascript-typescript-vue-web-frontend-security.md](references/javascript-typescript-vue-web-frontend-security.md) |
   | jQuery | [references/javascript-jquery-web-frontend-security.md](references/javascript-jquery-web-frontend-security.md) |
   | Browser JS or TS, any framework | [references/javascript-general-web-frontend-security.md](references/javascript-general-web-frontend-security.md) |
   | Go backend | [references/golang-general-backend-security.md](references/golang-general-backend-security.md) |
   | Any web app or API, stack-neutral | [references/owasp-web-and-api.md](references/owasp-web-and-api.md) |
   | Dockerfile, Kubernetes manifest | [references/containers-and-kubernetes.md](references/containers-and-kubernetes.md) |
   | Code that calls a model or runs model-chosen tools | [references/agent-and-llm-apps.md](references/agent-and-llm-apps.md) |

   Each stack file holds MUST, SHOULD and MAY rules with rule IDs, insecure patterns, detection hints and fixes. When no file matches, apply the universal rules below and what you know of the stack's documented security guidance, and say that no stack-specific reference was available.
3. **Pick the mode.**
   - Generate (default): write new or changed code that follows every MUST rule and, unless the user says otherwise, every SHOULD rule. Prefer safe framework APIs and proven libraries over custom security code.
   - Passive: while editing, notice violations in the code you touch or read nearby. Mention only high-impact issues (the threshold below), each with the rule ID, `file:line`, a one-sentence impact and a minimal fix. Do not derail the task; offer to fix.
   - Snippet question: answer with the verdict, the rule it hinges on, the attacker and the result if it is unsafe, and the corrected snippet.
4. **Fix one finding at a time.** Before changing code, check its callers and whether anything relies on the insecure behaviour; a fix that breaks the project makes owners stop applying fixes. Add a short comment naming the rule where it helps future readers. Follow the project's usual test and commit flow; keep unrelated findings in separate commits.
5. **Respect documented overrides.** Project docs or the user may override a practice for a reason. Comply, say once what the trade-off is, and suggest documenting the exception so the next reader knows it is deliberate. Never "fix" security by disabling a protection (adding `unsafe-inline`, removing an origin check, making CORS permissive, turning off TLS verification or validation).

## Universal rules

| Area | Rule |
|---|---|
| Input | Validate every external input on the server with a schema: type, length, range, format; allowlist over denylist. TypeScript types are not validation. |
| Output | Encode for the output context (HTML, attribute, URL, JS, SQL, shell); keep framework auto-escaping on; sanitize user HTML with a maintained sanitizer. |
| Injection | Parameterized queries; argument-list process APIs, no shell strings; never render templates or evaluate code built from input. |
| Authentication | Adaptive password hashing (Argon2id, scrypt, bcrypt); random session IDs of at least 128 bits; rotate the session on login and privilege change; rate limit credential endpoints; verify token signature, algorithm, issuer, audience and expiry. |
| Authorization | Check on the server for every sensitive action and object, including ownership and tenant; default deny; never trust client-side route guards. |
| Sessions and CSRF | HttpOnly cookies, `Secure` in production over TLS, `SameSite=Lax` or `Strict`; CSRF protection for cookie-authenticated state changes; no state change over GET. |
| Crypto | Vetted libraries only; authenticated encryption; a CSPRNG for tokens and IDs; constant-time comparison for secrets; no home-made crypto. |
| Secrets | Never in source, logs, URLs or client bundles; load from the environment or a secret store and fail closed when missing. |
| Outbound requests | Destination allowlist, `http` and `https` only, block private and metadata addresses after resolution (all records, connection pinned to the vetted address), manual bounded redirects, timeouts, streamed size cap, no forwarding of caller credentials ([checklist](references/review-checklist.md#outbound-requests), [layers](references/outbound-ssrf-layers.md)). |
| Files and paths | Confine to a fixed root: resolve and reject anything outside, or, when others can write inside the root, operate relative to an opened directory handle ([structural confinement](references/path-confinement.md)); server-generated upload names; size and content-type checks; serve uploads as attachments; never execute files that untrusted code wrote. |
| Local services without login | A cookieless localhost service that spends money or holds keys refuses cross-site browser requests (proxy headers, `Sec-Fetch-Site`, exact `Origin`); this is not authentication ([gate](references/local-service-cross-site-gate.md)). |
| Deserialization and XML | JSON with schema validation instead of native serialization; disable external entities and DTDs in XML parsers. |
| Errors and logging | Generic errors to users; details in server logs without secrets, tokens or full personal records. |
| Resources | Limits on body size, page size, query cost and concurrency; timeouts everywhere. |
| Public identifiers | Random UUIDv4 or long random strings for IDs exposed to users, not auto-increment integers. |

## Passive flag threshold

Flag immediately: injection (SQL, command, template, code), authentication or authorization missing on a reachable route, hard-coded secrets, XSS through raw HTML sinks with untrusted data, SSRF with a user-controlled URL, path traversal, unsafe deserialization of untrusted data, debug mode or diagnostic endpoints in a production entrypoint.

Do not flag, or flag as informational only, the known false positives in [references/review-checklist.md](references/review-checklist.md#known-false-positives): placeholders in `.env.example`, test-only credentials, public client keys, non-password hashing, missing TLS or `Secure` cookies in local development (do not recommend HSTS casually), redirects whose target the attacker does not fully control, CSRF on header-token APIs.

## Verification

- The code you wrote passes the MUST rules of every loaded reference; name the references you used.
- For each fix: the insecure input is now rejected or neutralised (show the test or the reasoning with `file:line`), callers still work, and the project's tests pass.
- Before a release, walk the pre-release gate in [references/review-checklist.md](references/review-checklist.md#pre-release-gate); every line is PASS or a documented exception.
- Security tests exist for the behaviour you changed: unauthenticated request rejected, another user's object rejected, invalid input rejected, rate limit hit ([examples](references/review-checklist.md#security-tests-worth-adding)).

## Pitfalls

- Treating a type annotation, a client-side check or a CORS setting as a security control.
- Reporting every best-practice gap with the same urgency; passive mode is for high-impact issues only.
- A "fix" that weakens another control (wider allowlist, disabled check) or silently changes which inputs legitimate callers can send.
- Marking local-development configuration (HTTP, debug server, test keys) as production vulnerabilities.
- Copying a secret value into a report, a comment or a test; name its location and recommend rotation.
- Sanitizing on input instead of encoding on output for the actual output context.
- Loading every reference file "just in case": load only the stacks in scope.

## References

- Per-stack rules: the `*-security.md` files listed in step 2 (Apache-2.0, see [references/NOTICE.md](references/NOTICE.md)).
- [references/owasp-web-and-api.md](references/owasp-web-and-api.md): insecure and secure pairs for the OWASP Top 10 and API Top 10, ASVS level table.
- [references/containers-and-kubernetes.md](references/containers-and-kubernetes.md): Dockerfile checklist, verification tests, Kubernetes security context, RBAC, secrets, admission and network policy.
- [references/path-confinement.md](references/path-confinement.md): handle-relative confinement per stack, rules, mount modes and overlap, planted-file risk.
- [references/outbound-ssrf-layers.md](references/outbound-ssrf-layers.md): URL, IP-literal, address policy, pinned connect, manual redirects, bounded download.
- [references/local-service-cross-site-gate.md](references/local-service-cross-site-gate.md): decision order for cookieless local services and its limits.
- [references/agent-and-llm-apps.md](references/agent-and-llm-apps.md): role separation, path confinement for tools, tool authorization, output handling, logging.
- [references/review-checklist.md](references/review-checklist.md): PASS or FAIL checklist by domain, security tests, pre-release gate, high-signal patterns, known false positives, outbound request rules.
