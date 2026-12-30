# Redaction and reference-not-copy

A handoff may be read by another person, another agent or a later session with different permissions. Write it so you would be willing to share it with any of them.

## What `handoff.py check` catches

| Finding | Examples of what it matches | Severity |
|---|---|---|
| Cloud and SaaS keys | AWS access key ids and secret assignments, GitHub classic and fine-grained tokens, Anthropic and OpenAI style keys, Slack tokens, Google API keys, Stripe keys | high |
| Key material | PEM private key blocks (BEGIN ... PRIVATE KEY) | high |
| Tokens | JWTs, `Authorization: Bearer ...`, URLs with `token=`, `api_key=`, `key=`, `sig=` | high |
| Assignments | `password=`, `secret:`, `token=`, `api_key=`, `client_secret=`, `database_url=` with a value of 6+ characters | high |
| Connection strings | `postgres://user:pass@host`, also mysql, mongodb, redis, amqp | high |
| Email addresses | any address | medium |
| Private IPs | 10.x, 192.168.x, 172.16-31.x | low |

High findings fail the check. Medium and low findings lower the score and must be reviewed.

Whitelisting: append `<!-- handoff:allow secret -->` to the one line that is a true false positive (a documented example value, a public test key) and put the reason on the line above. Never whitelist a real secret; move it out and refer to where it is configured by name. `grep -rn "handoff:allow secret"` lists every exemption.

## Manual review (regex cannot see these)

- Customer, partner or third-party names, deal sizes, unreleased codenames: remove or replace with a role ("the payments vendor").
- Internal hostnames, VPC or account ids, private channel names: refer to the system by role.
- Home-directory paths in stack traces reveal user names: shorten to repo-relative paths.
- Narrative leaks such as "the password is in the .env on my laptop": they disclose where a secret lives.
- Ids that join across systems (an external customer id next to an internal tenant id) can re-identify people.
- Environment variables: names only, never values.

## Reference, do not copy

| Don't | Do |
|---|---|
| Paste the diff or list every touched file | "14 files under `src/auth/`, see branch `fix/auth`" |
| Quote a 40-line code block | `src/auth/login.ts:42-87` at commit `a1b2c3d` |
| Retype the PRD or the acceptance criteria | path of the PRD, issue `#456` |
| Narrate the commits | "5 commits on `fix/auth`, see `git log fix/auth`" |
| Restate the bug report | "Repro and expected behaviour in #456" |
| Paste a CI log | link to the run plus one line: "type-check fails at `foo.ts:42`" |
| Recap the conversation in order | State plus Open decisions |
| List 20 skills | 3-5 with a reason each |

The checker counts pasted-artifact signals: PRD or plan headings (problem statement, success metrics, out of scope, user stories, acceptance criteria), ADR fields (status: accepted or proposed, consequences, alternatives considered), issue fields (steps to reproduce, expected or actual behavior), conventional-commit lines (`feat:`, `fix:` ...) and code blocks over 20 lines. More than three signals is a high finding.

Defensive duplication ("in case the link breaks") is the failure this rule prevents: if a link can break, fix access to the artifact.
