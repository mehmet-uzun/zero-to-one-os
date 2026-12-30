# Handoff template and section guide

`handoff.py new` writes this structure. Fill each section for a reader who has never seen the conversation and knows only the repository and this file. Target 50-100 lines; a longer handoff usually duplicates an artifact.

## Sections

| Section | Required | What goes in | Bad | Good |
|---|---|---|---|---|
| Goal | yes | End state of the next session in 1-3 sentences and when to stop | "Continue working on auth." | "Login submits within 2 s on staging; stop when `e2e/login.spec.ts` passes in CI." |
| State | yes | Done / In flight / Blocked / Not verified, every line tied to an artifact | "Implemented the endpoint." | "Done: `/api/session` refresh - commit `a1b2c3d` - `npm test -- session` 14/14" |
| Tried and failed | yes | Each approach with the exact error and why it failed | "Next-Auth didn't work." | "Next-Auth adapter - failed: `Cannot use adapter with credentials provider`, conflicts with the custom ORM adapter" |
| Current best theory | recommended | The path you believe is right and the evidence; "None" if there is none | | "Proxy idle timeout closes the socket; resets always land at 1.5 s" |
| Open decisions | yes | Question, options considered, lean with reason, forcing constraint; "- None." if none | "TODO: figure out caching" | "Q: Redis or in-process cache? options: Redis, LRU / lean: LRU, no new infra / forcing: release Friday" |
| Constraints | recommended | What the user required or ruled out, preferences stated only in the conversation | | "Do not change the public API; no new dependencies." |
| Next steps | yes | Ordered, concrete; step 1 needs no further thought | "Fix the auth." | "1. In `src/auth/middleware.ts:47` compare against `req.timestamp`, then run `npm test -- auth`." |
| Skills to use | recommended | 3-5 skills, each with a one-line why | a list of 12 skills | "debug-root-cause - the socket reset cause is unproven" |
| Artifacts | yes | Branch, PR, issue, file paths, URLs; one per line, no content | the PR description pasted | "PR: #123", "Plan: `docs/plans/session-refresh.md`" |
| Focus: X | when `--focus` | Prompts tailored to the next session's focus (table below) | | |
| Memory pointers | only if a memory or search tool is available | The few entry ids that matter (a decision, the root cause, a failed approach) and 1-2 queries worth re-running; add the section by hand, omit it otherwise | a dump of every memory hit | "obs #812 - root cause of the reset; query: `proxy idle timeout`" |

Write "None" rather than deleting a required section; an explicit "None" tells the reader the question was considered.

## What only the handoff can hold

Everything that exists elsewhere is referenced. What stays inline is what the conversation produced and no artifact records: the synthesis in State, open decisions and leans, forcing constraints ("deadline Friday"), failed approaches and their errors, and sub-text that shapes the work ("the reviewer rejects long tests"). Test: if replacing a passage with a link loses no information, replace it.

## Focus emphasis

`--focus` matches these words and adds a `## Focus` section with prompts that must be answered:

| Focus words | Emphasis | Prompts |
|---|---|---|
| ship, deploy, release, publish, pr, merge | Ship | exact command or pipeline, checks that must be green, approvers, rollback plan |
| review, audit | Review | checklist, sensitive files, similar patterns elsewhere |
| debug, fix, bug, investigate, regression | Debug | exact symptom, smallest reproduction, most informative logs or traces |
| design, plan, scope, architecture, spec | Design | outcome and non-negotiable constraint, rejected alternatives, what is hard to reverse |
| test, qa, coverage | Test | test plan, existing coverage, edge cases, how success is measured |

## Handoff to another agent

When the reader is a named agent rather than the next session, pass `--to <agent or role>`; it lands in the `audience` field. Keep the same sections and make sure they answer three questions for the recipient: what is complete, what is pending, what it must know before touching anything. If a quality gate failed, name the last good commit to return to (`git log` hash) under State. Tag the slug with the topic so `list` stays readable, for example `api-auth-to-reviewer`.

When the recipient is outside this machine (a person, a customer, another vendor's model or service), print one line before the file is shared: `WARNING (external data): <what the handoff contains> -> <recipient>` (the prefix is `approval_gates.notices.external_data` in the profile when set; an empty value prints no line). If the repository or any artifact in the handoff lies under an isolated directory (`python3 <z2o-os>/scripts/profile.py --check-path <path>` exits 3), do not write the file for that recipient: stop and ask the user. Mask secrets and private identifiers as [redaction-and-dedup.md](redaction-and-dedup.md) says, whatever the recipient.

## Chaining

`--continues-from latest` or `--continues-from <file>` records the predecessor in the frontmatter and adds a line pointing at it. The resuming agent reads the newest file first, then the predecessor's Goal and Tried and failed. A handoff that only summarises its predecessor without new work is a sign that no session did real work.

## Worked example (Acme)

```markdown
---
kind: handoff
created: 2026-05-21T17:42:00+00:00
branch: fix/login-timeout
head: 87fb428
continues_from: none
audience: "next session"
goal: "Login submits within 2 s on staging"
focus: "debug the socket reset"
---

# Handoff: Acme login timeout

## Goal
Login submits within 2 s on staging; stop when `e2e/login.spec.ts` passes in CI.

## State
- Done: retry wrapper around the session call - commit `a1b2c3d` - `npm test -- session` 14/14
- In flight: keepalive option in `src/auth/client.ts`, uncommitted
- Blocked: staging proxy settings - needs the platform team
- Not verified: the timeout reproduces on Safari

## Tried and failed
- Raising the client timeout to 10 s - failed: `ECONNRESET` still at 1.5 s, the proxy closes idle sockets

## Current best theory
The proxy idle timeout closes the socket; every reset lands at 1.5 s in `logs/staging-proxy.txt`.

## Open decisions
- Q: Keepalive in the client or a proxy change? options: client keepalive, proxy config / lean: client, no infra ticket / forcing: release Friday

## Constraints
- Do not change the public login API.

## Next steps
1. Finish keepalive in `src/auth/client.ts`, run `npm test -- session`, commit.
2. Run `npx playwright test e2e/login.spec.ts` against staging.

## Skills to use
- debug-root-cause - the reset cause is still a theory
- change-review - review before merge
- web-search - proxy idle-timeout defaults

## Artifacts
- Branch: `fix/login-timeout`
- Issue: #456
- Logs: `logs/staging-proxy.txt`

## Focus: Debug
- Symptom: `ECONNRESET` after 1.5 s idle; reproduce with `npm run repro:login`
- Most informative: proxy access log lines with `upstream_idle`
```
