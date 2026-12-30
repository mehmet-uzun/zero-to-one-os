---
name: agent-usage-guide
description: "Write a usage guide a coding agent can build against: every behaviour verified on a running instance, differences from the familiar system flagged, smoke test first, silent-failure catalog, pre-ship checklist. TR: ajan için kullanım kılavuzu, doğrulanmış tuzak kataloğu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Agent usage guide

Write a single self-contained guide that lets a coding agent connect to, model data against and use a service, library or API it has never seen, without further explanation. The reader is an agent that will act on every sentence, so each claim is verified by running it, and each place the system differs from the one the agent already knows is called out.

## When to use

- A service, database, API, CLI or internal library is unusual enough that an agent trained on its look-alike will write plausible but wrong code (a dialect subset, a different identity model, a different error envelope).
- You are about to hand a file to a coding agent or put it in a repository's agent entry point ("how to use X", not "how to build X").
- A team keeps rediscovering the same silent failures (a typo'd field ignored, an empty result that means a hit limit) and wants them written down once.

## When not to use

- Human-facing API reference, tutorial or onboarding for the project's own code: docs-from-code. Refreshing docs after a code change: doc-sync.
- Deciding which document owns which fact across a repository, or auditing the doc set: docs-governance. Writing `CLAUDE.md` or `AGENTS.md` for the project's own contributors: context-file-architect.
- A guide to building or contributing to the system itself; this guide assumes only a running instance and no source tree.
- Runbooks and incident write-ups: runbook-postmortem. A codemap of a codebase: code-wiki.
- Behaviour you cannot run: do not write it as fact (see step 2).

## Requirements

- A running instance of the system (local development defaults are fine) and the means to call it (`curl`, a client library, or the CLI). If the service needs a paid account, use a local or free tier first and say what was not covered.
- Write only against a disposable instance or throwaway ids. Never put real credentials or tokens in the guide: use obvious placeholders (`$TOKEN`, a documented local-development literal) and say where a deployed value comes from.
- Nothing else; no scripts are bundled. Template: [references/guide-template.md](references/guide-template.md).

## Steps

1. **Fix the reader and the baseline.** Name the reader (a coding agent with no source tree) and the baseline system it will assume (the familiar look-alike: "treat it as X-shaped"). Everything that follows is organised around where the system differs from that baseline.

2. **Verify, do not recall.** For every behaviour you intend to write, run it against the instance and record the exact request and response. Anything you could not run is left out or marked "not verified"; never fill a gap from memory or from the vendor's marketing. Keep a scratch log of request, response, and what you expected, because the surprises are the content.

3. **Parameterise once.** State the few values that vary per deployment (address, credential, partition or tenant id) and the local-development defaults used in every example. Say what cannot be discovered through the API and who supplies it. Note which wrong value fails opaquely (for example an unknown tenant id returning a generic server error), so the agent checks it first.

4. **Write the connection section with a smoke test first.** Per access path (driver, HTTP, CLI): install line, a minimal call, and the health and readiness endpoints (which port, which status code means ready, whether the body is empty). Then a smoke test that writes, reads and deletes throwaway ids, with the one expected response, so "the port is open" is never mistaken for "it works". Clean up after it.

5. **Lead with what differs from the baseline.** Order sections by how much time they cost a newcomer, not by feature list: identity and idempotency first, then response shape, then the rejected dialect, then limits. For each difference give: the baseline behaviour, the actual behaviour, a runnable example with real output, and the safe alternative. Use tables for "you wrote / rejected with / write instead" so the agent can match on an error substring.

6. **Catalog silent failures.** Collect every case where the system succeeds but returns something other than what the agent will assume, and give each its symptom, cause and defence. Look for these classes: an existence check that always passes; a count inflated by duplicates or deflated by an unlabelled record; an unknown request field ignored with a success status; a paging parameter forgotten on page two; a retry that skips data; a result cap that looks like missing data; a null with no value key; two error envelopes; a different type tag per endpoint. Mark each with how to detect it (compare contents, reconcile a count against what you wrote).

7. **Document the errors.** One table: status, code, meaning, and the substring to match on. Include the envelope that has neither the success nor the error shape, and give the guard to write (`if "error" in payload ... if "rows" not in payload ...`). Say that messages arrive wrapped and must be matched by substring, never whole.

8. **Record limits that look like bugs.** Admission caps (batch size, page size, request bytes), enforced budgets and deadlines, and the explicit statement that fewer rows than expected may mean a budget was hit. Give the numbers the server states and the safe chunk size below them.

9. **Show worked examples.** Seed with an idempotent form so re-running is safe. Cover the common reads, one aggregate, one empty-result case with the surprising count, mutations, and one bulk write with its ordering rule (the safer order, and why the other leaves an undetectable window). Every example is something you ran.

10. **End with a pre-ship checklist.** One line per trap found, phrased as an instruction the agent can verify in its own code ("read cells with `.get("value")`", "resend the page size on every page"). A checklist item with no matching section is a missing section; a section with no checklist item is probably not important.

11. **Keep a dialect note when needed.** If the system implements a subset of a larger language, add a short compatibility page: a clause-by-clause supported/rejected table, what is rejected at parse time, how to check a query without running it. Keep it separate from the guide so the guide stays task-ordered.

12. **Replay it as the reader.** Give the finished guide to a fresh agent (or a clean session) with only the guide and an instance, and a small task. Every place it asks a question or fails is a missing or wrong sentence; fix the guide, not the agent.

## Verification

- Every request and response in the guide was run on the instance; list any exception as "not verified".
- The smoke test passes from a clean state and leaves no data behind (a second run gives the same result).
- Each checklist item points to a section, and each silent failure has a symptom, a cause and a defence.
- A fresh agent with only the guide completes the sample task without a clarifying question.
- `rg -n -i 'password|secret|token|api[_-]?key' <guide>` shows only placeholders and documented local-development literals; no real values.

## Pitfalls

- **Recalling instead of running.** The guide's value is that it was verified; one unrun claim undermines the rest.
- **Reference ordering.** An alphabetical feature list buries the two sections that cost the most time; order by cost.
- **Describing the baseline.** Explain only the differences; the agent already knows the look-alike.
- **Softening a surprise.** State the bad behaviour plainly with the number or output that proves it.
- **Retry advice that skips data.** If a fetch consumes state, say it is not retryable and give the restart rule.
- **Whole-string error matching.** Messages get wrapped or reworded; match on a stable substring.
- **Credentials in the guide.** Placeholders only.
- **Drift.** Record the system version and the date verified at the top; re-verify the smoke test when the version changes.

## References

- [references/guide-template.md](references/guide-template.md): section skeleton, smoke test template, error table, silent-failure entry format, checklist phrasing, replay prompt.
