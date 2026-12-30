---
name: feasibility-spike
description: "Answer a feasibility or design question with throwaway code and evidence, outside production code: spike this, quick prototype, is this possible, will it work, compare approach A vs B. Spike at, hızlı prototip, çalışır mı dene, fizibilite testi, A ile B'yi karşılaştır."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Feasibility Spike

Answer a feasibility or design question with disposable code and hard evidence. Split the idea into 2-5 risk-ordered Given/When/Then questions, test each in a throwaway directory outside the repository with the smallest runnable artifact, force at least one edge case, and end each with a **VALIDATED / PARTIAL / INVALIDATED** verdict. For design questions, choose the logic or the interface prototype branch.

## When to use

- "Spike this", "quick prototype", "is this possible", "will it work", "compare approach A and B", "before we commit to X".
- A unknown that reading docs or code cannot settle: library behavior under load, an API's real limits, whether two components fit together, whether a state model survives awkward cases.
- A design question: does this state model feel right, or what should this screen look like.

## When not to use

- The answer is knowable from docs or by reading code: do research, do not build.
- The user asked for the production implementation, or the idea is already validated: implement it (and plan it) normally.
- Broad questions with no observable output ("learn about X"): narrow them first.
- A failing test or bug in existing code: debug it, do not spike it.

## Steps

1. **Decompose.** Turn the idea into 2-5 independent feasibility questions and present them as a table:

   | # | Spike | Validates (Given / When / Then) | Risk |
   |---|---|---|---|
   | 001 | streaming-latency | Given a streaming connection, when the model emits tokens, then the client receives chunks in under 100 ms | High |
   | 002a | parse-lib-a | Given a multi-page PDF, when parsed with library A, then structured text is extractable | Medium |
   | 002b | parse-lib-b | same question, library B | Medium |

   Types: *standard* (one approach, one question) and *comparison* (same question, different approaches, shared number with letter suffixes). A good question is specific with observable output; a bad one is too broad or only "read the docs". **Order by risk: the spike most likely to kill the idea runs first.** Skip decomposition only when the user already knows exactly what to spike; then take the idea as one spike.
2. **Align.** For more than one spike, show the table and ask once: build all in this order, or adjust? Ask before building every variant when the work exceeds a small prototype. Decide whether it is a feasibility question (steps 3-6) or a design question (go to "Design questions" below).
3. **Research just enough** to pick a credible approach (skip for pure logic with no outside dependency). Brief it in 2-3 sentences: what, why it matters, key risk. If there is real choice, list candidates with pros, cons and status (maintained, abandoned, beta), pick one and say why; if two are credible, build quick variants inside the spike. For any dependency under evaluation run a health check: recent release or commit, documentation, license, installation friction.
4. **Build the smallest runnable artifact** in a throwaway location. Default workspace: a temporary directory outside the repository, for example `${TMPDIR:-/tmp}/spikes/<NNN-slug>/` (use `scripts/new_spike.sh` to scaffold it). Use a repository-local `spikes/<NNN-slug>/` only if the user asks for a tracked path, and name it so it reads as throwaway. Prefer something you can interact with, in this order: a runnable command-line tool that prints observable output; a minimal HTML page; a small server with one endpoint; a focused test with recognizable assertions. Avoid package sprawl, build tools, containers, env files, configuration systems and application frameworks; hardcode everything unless the question is about exactly that.
5. **Stress.** Never declare "it works" after one happy-path run. Exercise at least one edge case or failure mode (bad input, large input, concurrency, timeout, missing permission) and follow surprising findings.
6. **Verdict with evidence.** Close each spike's README with:

   ```markdown
   ## Verdict: VALIDATED | PARTIAL | INVALIDATED
   Question: ...
   Evidence: exact command, output or measurement
   What worked: ...
   What failed or surprised us: ...
   Recommendation: ship / adjust / avoid, and the next production step
   ```

   VALIDATED: the core question is answered yes with evidence. PARTIAL: it works under named constraints, which are documented. INVALIDATED: it does not work, and why; this is a successful spike because it rules out a path with evidence. No verdict without the command, output or measurement that supports it.
7. **Compare** when two spikes answer the same question: keep inputs equal, measure the same dimensions, then write a head-to-head table (quality, setup effort, performance on the same input, supported cases) and name the winner for this use case and when the loser would win.
8. **Hand off.** Report the verdicts and the recommendation. Spike code does not enter production without a normal rewrite with tests and review; a spike that takes two days to "clean up for production" was a bad spike.

### Parallel comparison

When two approaches can run in parallel and each needs real engineering (not a ten-line prototype), give each to a separate subagent with one task, the shared question and the same measurement list; each returns its own verdict, and you write the head-to-head.

### Frontier mode (what to spike next)

When spikes already exist and the user asks what to spike next, read the existing spike directories and look for: integration risks (two validated spikes touching the same resource but tested independently), data handoffs (one spike's output assumed compatible with another's input, never proven), gaps in the vision (capabilities assumed but unproven), and alternative angles for PARTIAL or INVALIDATED spikes. Propose 2-4 candidates in Given/When/Then form and let the user pick.

## Design questions (prototype branches)

Identify which question is being answered, from the prompt, the surrounding code, or by asking. If it is ambiguous and the user is away, choose by the code nearby (a backend module means logic; a page or component means interface) and state the assumption at the top of the prototype.

- **"Does this logic or state model feel right?"** Read [references/logic-prototype.md](references/logic-prototype.md): a pure reducer or state machine plus one self-contained HTML file with free-play buttons and guided scenario tabs that a non-developer can drive. A starter is in `assets/logic-prototype-template.html`.
- **"What should this look like?"** Read [references/ui-prototype.md](references/ui-prototype.md): about three structurally different variants on one route, switched by a `?variant=` parameter and a floating switcher bar.

Rules for both: throwaway from day one and clearly marked; trivial to run (one command or a double-click); no persistence by default (in-memory state; if persistence is the question, use a scratch file clearly named "PROTOTYPE, wipe me"); skip polish (no tests, minimal error handling, no abstractions); surface the full relevant state after every action or variant switch; when finished, fold only the validated decision into real code, keep the prototype as the primary source on a throwaway branch or in the scratch directory, and record the question it settled.

## Verification

- Each question is stated as Given/When/Then with an observable outcome, and the order is by risk.
- Every verdict cites the exact command, output or measurement, and at least one edge case was tried.
- The spike lives outside production code (temporary directory, or a clearly named throwaway path), imports nothing from it into the real build, and the README records the verdict.
- Run `bash scripts/new_spike.sh --help` to check the scaffold helper, and open `assets/logic-prototype-template.html` in a browser to see the logic prototype shape.

## Pitfalls

- A single happy-path run reported as "it works".
- Building the easy parts first and finding out about the hard part last.
- Researching forever: research enough to choose an approach, then build.
- Output that is only a log line saying success; make it interactive or measurable.
- Cleaning a spike up for production instead of rewriting it normally.
- Treating INVALIDATED as failure.
- Wiring a prototype to the real database or real mutations; use in-memory state or a stub.
- Variants that differ only in color or copy; real variants disagree about structure.
- Letting the logic module touch the page; the logic must stay pure so it can be lifted out.

## Requirements

None beyond what the question itself needs. The scaffold helper needs bash. Web or documentation search and git are optional.

## References

- [Logic prototype branch](references/logic-prototype.md)
- [Interface prototype branch](references/ui-prototype.md)
- [Verdict and comparison templates](references/verdict-templates.md)
