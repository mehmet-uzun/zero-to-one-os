---
name: agent-context-engineering
description: "Build the context layer of an agent runtime: oversized tool-result preview and spill file, per-turn budget, compaction tiers and handoff prompts, typed compaction state, spill store location, honest A/B of caps. Ajan bağlam yönetimi, tool çıktısı kesme, compaction, bağlam taşması."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Agent context engineering

Design how an agent runtime keeps its context window useful: what happens to an oversized tool result, how much a turn may add, how old history is compacted, where the full record lives, and how to tell whether any of it helped.

## When to use

- Writing or changing an agent loop, tool executor or memory layer that decides what enters the model context.
- A long run degrades, loops, re-runs commands it already ran, or loses facts after history is summarised.
- Choosing truncation caps, preview shapes, spill storage or a compaction prompt, and wanting evidence rather than folklore.
- Reviewing a runtime for dead budget code, prose that is parsed back with regexes, or a spill store the agent can overwrite.

## When not to use

- Auditing your own Claude Code setup for token leaks (instruction files, skill descriptions, MCP tool count): `context-bloat-auditor`.
- Sending long command output to a log file during your own session: the `long-output-to-logfile` rule.
- Handing a session over to a person or another agent: `session-handoff`.
- Breaking an agent out of a retry loop right now: `agent-stuck-recovery`.
- Retrieval pipelines and chunking: `rag-pipeline`.
- Building the eval itself: `llm-eval-harness` (this skill only tells you which context changes deserve one).

## Steps

1. **Measure before tuning.** Log per turn: prompt tokens by part (system, tool schemas, tool results, history), count and size of truncated results, compaction events, tool calls that read a spill file, and identical calls repeated after a compaction. If truncation and compaction fire rarely at production window size, stop tuning them; the effort belongs elsewhere (see step 9).
2. **Separate the record from the projection.** Keep the full, untruncated transcript on disk as the durable record. What goes to the model is a projection of it, and truncation is a property of the projection only. Resume, fork and audit read the record. Mark internal fields (such as spill references) so a single `for_wire()` step strips them at the provider boundary.
3. **Cap oversized tool results with a preview plus a recovery pointer.** Use `scripts/truncate_preview.py` as the reference implementation and follow `references/overflow-and-spill.md`:
   - Shape by output kind: relevance-ordered results (search hits, ranked lists) keep the head; sequential output (test runs, builds, logs, command output) keeps head and tail with a marker `... N chars elided ...`, because the verdict usually sits in the last lines.
   - Build the recovery footer first and charge it to the cap, so the whole result never exceeds the cap it advertises.
   - Name the spill file by content hash (`sha256(tool + body)[:16]`) and skip the write when it exists, so the same body spills to one file.
   - The footer names a reader tool the running profile actually binds; verify at runtime.
   - A structured single-line payload (JSON) cut in the middle is invalid either way: make that tool page its own output instead of relying on the cut.
4. **Enforce a per-turn aggregate budget** after parallel tool calls return: sum the results, spill the largest first, and only then cut. Write a test that fails if the enforcing function has no caller; this exact function sat unused in a real runtime.
5. **Put the spill store outside every agent-writable root.** Give it one root, reachable through a path that is a sibling of workspace and outputs, mounted read-only where the sandbox can mount, and otherwise protected by file ownership (the model's commands run as a user who cannot write it). Scope per conversation, authorize only that conversation's directory plus stores this process created, and clean up only directories this process created. Details and per-backend table: `references/overflow-and-spill.md`.
6. **Compact in tiers, with typed state.**
   - Tier 1: replace old tool bodies with a short placeholder that keeps the spill reference. No model call.
   - Tier 2: summarise old turns with the model; keep the most recent user messages verbatim.
   - Last resort: install a fresh window with initial context re-injected, rather than blanking every tool body to a few hundred characters.
   - Trigger at roughly 80% of the window and aim to relieve to roughly 60%; record whether relief was met.
   - Carry compaction state as data (a field of spill paths, the tier, the summary), never as prose you later re-parse with heuristics; put the recovery index in its own message so a summary is never edited in place.
7. **Pick the compaction prompt by task shape** (`references/compaction-prompts.md`). For coding and tool-heavy runs use a first-person handoff note that keeps exact commands, paths, outcomes, returned values, error text, settled versus open decisions, a forward plan, spill paths and a list of claims never verified. For web research keep candidates, ruled-out options, sources and queries. Choose by the conversation's tool mix; ties and empty histories go to the research shape, because losing candidate and query memory costs more than keeping a summary shape that merely worked before.
8. **Make compaction auditable.** Write a compaction event to the record: tier chosen, tokens before and after, relief met, spill-ref count, the summary text, and `rollback_reason` (`llm_error`, `empty_summary`) when the summariser failed and a slice won. Otherwise summary quality cannot be reviewed after the run, only behaviour can.
9. **Recover what a late cut removes.** Any truncation applied after the result was recorded (a post-processor, a per-agent cap) discards content that exists only in the record. Give it a handle `(turn, tool_call_id)` and an in-process recovery tool that reads the record; refuse empty ids (an absent id matched as `""` returned the wrong body while reporting success).
10. **Test changes with a disciplined A/B** (`references/evidence-and-ab.md`): one variable per arm, same seed and questions, a window and cap scaled together, an instrument check that both arms really exercised the changed path, paired tests, enough items, and a result recorded as null when it is null.

## Verification

- `python3 scripts/truncate_preview.py --selftest` passes: tail visible in the middle shape, pointer inside the cap, same body maps to one file, aggregate budget enforced, head shape unchanged for ranked output.
- No result passes the cap it advertises (assert over a corpus of real tool outputs at several caps).
- The spill store path is not writable from any model-reachable tool (try a write and a delete from a sandboxed command).
- A forced compaction produces a record event with tier, token pair and summary; replaying the record reproduces the same projection.
- For any A/B: both arms report similar counts of truncated results (otherwise they did not see comparable work).

## Pitfalls

- Tuning caps and preview shapes on a search workload: three runs, six hours of budget, no measurable effect. Raising an exec cap about 6x removed 94% of truncations and changed nothing; the agent narrows its own commands instead.
- A cap means something only relative to the window: 50K characters on a 32K-token window is about 38% of it. Do not transplant a cap from a larger window.
- Naming the gap (`N chars elided`) can invite the model to fetch it; recovery reads may rise, not fall. Do not claim a token win without the measurement.
- Config traps that silently disable what you test: a default profile with compaction off makes a compaction A/B measure nothing; a reader tool the profile does not bind makes the footer point at nothing.
- Editing a shell script while it runs makes bash execute a fragment from a stale offset; copy it first.
- One conversation per process is an assumption behind process-level cleanup; a server multiplexing sessions needs per-scope cleanup.
- The record may hold secrets and user data; it is not safe to ship to an external logger by default.

## References

- `references/overflow-and-spill.md`: preview algorithm, aggregate budget, spill store protection by backend, scoping.
- `references/compaction-prompts.md`: tiers, triggers, prompt shapes, dispatch rule, typed manifest, event record.
- `references/evidence-and-ab.md`: what three truncation runs and a compaction run showed, how to run and read the next one.
- `scripts/truncate_preview.py`: stdlib reference implementation with self-test.
