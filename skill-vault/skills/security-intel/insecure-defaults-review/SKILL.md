---
name: insecure-defaults-review
description: "Find fail-open defaults: missing secret, key or auth setting lets the app run insecurely in production. Türkçe: güvensiz varsayılan, eksik env ile açık çalışıyor, varsayılan şifre, fail-open, debug açık."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Insecure defaults review

Find places where a missing or empty secret, key, URL, toggle or policy makes the application keep running in an insecure state, and report only the ones reachable in a production deployment.

## When to use

- Reviewing app config, environment-variable handling, Dockerfile, Compose, Helm, Terraform, Kubernetes manifests or CI variables before a release or audit.
- A service "just works" without its secret configured, and someone should check what it does instead.
- Checking a new framework or template for shipped defaults (debug mode, sample credentials, permissive CORS).

## When not to use

| The user wants | Use instead |
|---|---|
| Leaked secrets in files or git history, rotation | `secrets-management` |
| Release go/no-go with project gates (tests, build, rollout) | `production-readiness-audit` |
| Auth design and implementation | `backend-access-control` |
| Whole-repo vulnerability scan | `security-scan` workflow |
| Dependency and CI supply chain | `supply-chain-audit` |
| Sibling search after a known bug | `variant-analysis` |

This skill asks one question: what happens when configuration is absent or empty? Hardcoded real secrets and rotation belong to `secrets-management`; overall release readiness belongs to `production-readiness-audit`.

## Steps

1. **Map deployment truth first.** Find how production is configured: env var names read in code, Compose/Helm values, Terraform variables, CI secrets, `.env.example`. Note which environment names mean production (`NODE_ENV`, `APP_ENV`, `DEBUG`, profile).
2. **Enumerate config reads.** `rg -n "(getenv|environ|process\.env|config\.get|os\.Getenv|Env\.|@Value|viper)"` and framework settings files. List each security-relevant one: secret/key/salt, token, password, DB and service URLs, TLS verify, auth enable, allowed origins/hosts, admin bootstrap, rate limits, signature verification, policy modes.
3. **Classify each read by what the code does when it is missing or empty.**

   | Behavior | Verdict |
   |---|---|
   | Crashes or refuses to start with a clear error | Fail-secure, fine |
   | Falls back to a literal (`"changeme"`, `"secret"`, empty string, fixed key, `admin/admin`) | Fail-open: report if reachable in production |
   | Falls back to a disabled check (`verify=False`, `auth=none`, `allow_all`, skip signature) | Fail-open |
   | Empty string treated as valid (HMAC with empty key, JWT `none`, empty password match) | Fail-open |
   | Different default per environment name, and unknown or unset name selects the permissive one | Fail-open |
   | Default only inside tests, fixtures, examples, docs or a clearly dev-only compose file not used for deploy | Not a finding; note it |

4. **Also check shipped infrastructure defaults.** Debug or dev server in the production image; services bound to `0.0.0.0` without auth (databases, queues, admin panels); containers as root or privileged; wildcard CORS with credentials; public buckets or open security groups; default admin accounts created at first boot; Kubernetes secrets with sample values; CI jobs exposing secrets to forked PRs.
5. **Prove production reachability.** Show that the deploy path leaves the variable unset or empty (manifest lacks it, template has a default, Helm value is empty, orchestrator does not require it), or that nothing validates it at startup. A default that every deploy overrides is not exploitable.
6. **State the exploit consequence in one sentence,** not a payload: for example "tokens signed with the fallback key can be forged by anyone who reads the repository". Rate by exposure and impact.
7. **Recommend fail-secure fixes.** Required-variable validation at startup that exits with a clear message; no literal fallback; reject empty values; production profile as the default and development opt-in; remove sample credentials from deploy manifests; add a startup self-check test that boots with an empty environment and expects failure.

## Output

```
| # | Setting | Location | Behavior when missing | Production path | Impact | Fix |
Not findings (dev-only/test/docs): <short list with reason>
```

## Verification

- For each finding, the missing-or-empty case is shown from code (file:line of the fallback) and the deploy manifest or template that leaves it unset.
- Run or reason through a boot with an empty environment for each fixed item; the app must refuse to start.
- Items in "not findings" cite why they are not deployed (file purpose, compose file name, test directory).

## Pitfalls

- Flagging `.env.example` values or test fixtures as production risks.
- Missing the empty-string case: `if (!key)` guards are bypassed by `""` handling elsewhere, and `||` fallbacks treat empty as missing.
- Assuming a safe default because the code comment says "set this in production".
- Reporting a fail-secure crash as a bug; refusing to start is the desired behavior.
- Reading real values from deployed secret stores. Review names and structure only; do not read or print secret values, and mask any you meet.
