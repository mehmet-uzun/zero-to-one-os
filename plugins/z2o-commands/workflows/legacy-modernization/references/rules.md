# Phases: rules and review

Mine the business rules out of the code into testable Given/When/Then cards with `file:line` citations, then let a person judge the ones that depend on judgement. Arguments: `<system> [module-pattern]`. Prioritize calculation, validation, eligibility and state-transition logic over plumbing. Print where `legacy/<system>` points first; stop if it does not exist.

## Method A: workflow (preferred when the Workflow tool is available)

Extraction is sharded per module so each extractor reads a small slice (whole-estate passes miss the tail and balloon contexts). Each rule's citation is verified by a referee agent, duplicates of one behavior are folded together, and every P0 rule is confirmed by a two-judge panel before it can anchor the behavior contract.

1. **Build the shard list**: `python3 <kit>/scripts/make_shards.py <system> "<module-pattern>"`. It reads `analysis/<system>/topology.json` when map has run (one shard per module, small ones merged) and otherwise the directory tree, and writes `analysis/<system>/extract-rules.modules.json`. Zero shards: stop and tell the user (pattern matched nothing or no source). "Tiny estate": omit `modules` (lens mode: three whole-estate extractors in rounds until a round adds little; `modulePattern` narrows them). Source that is not a module (SQL, shared includes, config-held tables) is read only when a shard references it; if the assessment says logic lives there, add shards for those files by hand.
2. **Estimate, ask if large, launch.** Estimate 10 to 15 agents per shard, about 16k tokens per agent, about 8 agents finishing per minute (4 shards of five programs and 1,600 lines used 58 agents in under 10 minutes; a 44-program, 30,000-line estate used 466 to 647 agents, about 8.8M tokens, 50 to 80 minutes; a tiny system in lens mode 15 to 40 agents). With more than 12 shards ask before launching (interactive question with the shard count, lines and estimate; options: run all N, only a slice given as a module pattern, cancel). A run is capped at 1000 agents: above about 70 shards launch parts of at most 70, one call after another, and merge (concatenate rules, de-duplicate by `source` + name) before rendering once.

```
Workflow({ name: "legacy-modernization", args: {
  phase: "rules", system: "<system>",
  modules: <contents of analysis/<system>/extract-rules.modules.json>,   // omit in lens mode
  modulePattern: "<module-pattern>"                                      // lens mode only
} })
```

Optional `batchSize` (default 8, max 16). Record the run ID and transcript directory (one per part) so you can resume.

3. **If the run stops or reports failures.**
   - Stopped or failed with no result: if the error names the args, fix and relaunch; otherwise resume, never restart: re-invoke with the identical `name` and `args` plus `resumeFromRunId`; finished agents replay from the journal (read `journal.jsonl` in the transcript directory before saying work was lost).
   - Completed with failures: do not resume (a failed agent makes the journal replay everything after it). `rerunModules` holds every shard with a gap, re-passable; render what was confirmed, then offer one follow-up call (same args, `modules` = `rerunModules`, no `resumeFromRunId`) and fold its result in.
4. **Render.** Extraction agents are read-only; you write the artifacts. Save the returned object as `analysis/<system>/rules_result.json` (for a follow-up, first merge its `confirmedRules`, `dataObjects` and stats, de-duplicating by `source` + name), then `python3 <kit>/scripts/render_rules.py <system>`. It writes `BUSINESS_RULES.md` (summary table, rule cards `RULE-001`... by category, the SME-confirmation section, instruction-shaped-content warnings, coverage gaps) and `DATA_OBJECTS.md`. Report `rejectedRules` as a count with 2 to 3 examples (usually hallucinated or comment-only rules) and offer the follow-up if there are gaps.

## Method B: direct subagents (fallback without the Workflow tool)

Spawn three business-rules-extractor subagents in parallel, one lens each (add "focusing on files matching <pattern>" if given): (1) calculations: every formula, rate, threshold, computed value, exact formula, inputs, edge cases, where; (2) validations and eligibility: every check and guard, what happens on pass and fail; (3) state and lifecycle: every status field, state machine, transition, trigger and side effect. Merge and de-duplicate, then verify before writing: read each cited line and confirm the code implements the rule; drop (and note) any rule supported only by a comment or string. Write `BUSINESS_RULES.md` and `DATA_OBJECTS.md` (core records: name, typed fields, which rules use them, location) in this card format:

```
### RULE-NNN: <plain-English name>
**Category:** Calculation | Validation | Lifecycle | Policy
**Priority:** P0 | P1 | P2
**Source:** `path/to/file.ext:line-line`   (ONE range, path relative to legacy/<system>)
**Plain English:** One sentence a business analyst would recognize.
**Specification:**
  Given <precondition>
  When  <trigger>
  Then  <outcome>
**Parameters:** <constants, rates, thresholds with values; credentials masked>
**Edge cases handled:** <list>
**Suspected defect:** <optional: legacy behavior that looks wrong>
**Confidence:** High | Medium | Low: <why; if below High, the exact question for an SME>
```

Headings are exactly `### RULE-NNN: <name>`, numbered in sequence (later phases find rules by that pattern). P0 means the system's core purpose depends on the rule or a wrong result is costly or irreversible (moves money, enforces a legal or regulatory requirement, guards data integrity, security or safety, or is the central calculation or decision); P0 below High confidence needs an SME. P2 is display and convenience, the rest P1. Cut one rule per business decision, not one per branch; roughly one rule per 40 to 80 lines of real logic; if more than one in four rules is P0 re-rate. Start the file with a summary table (ID, name, category, priority, source, confidence) and end it with "Rules requiring SME confirmation" listing each Medium and Low rule with its question.

## Finish

Report total rules, breakdown by category, how many need SME review, how many candidates the referees rejected (the quality the verification bought) and how many rules were folded together (`stats.consolidated`). Refresh the report (`python3 <kit>/scripts/build_report.py <system>`). Next step: phase `review` when rules are flagged for a person (P0 rules with a suspected defect, an SME question or confidence below High; give the count), then `brief`; with none flagged go straight to `brief`.

## Phase: review

A person decides the rules that depend on judgement; record each answer so the plan and build honor it. Agents mined the rules and a second agent checked every citation, but only someone who knows the business can say whether a rule is right (is a truncation intended, is a threshold still policy). This phase never edits `BUSINESS_RULES.md`. Arguments: `<system> [flagged|p0|all]`.

1. **Choose.** Read `BUSINESS_RULES.md` and, if present, `analysis/<system>/RULE_REVIEWS.json`; already-decided rules are skipped (say how many). `flagged` (default): P0 rules with a suspected defect, an SME question or confidence below High, plus any rule the brief's open questions name. `p0`: every P0. `all`: every rule. Say how many will be asked (about a minute per ten); if none, say so and give the next step.
2. **Ask** with the interactive question tool, up to four rules per call, one question per rule: id as header; title, plain-English statement, Given/When/Then in one line, cited lines, and the suspected defect or SME question; options **Right**, **Wrong, or not wanted**, **Not sure**; free-text notes are kept in their words. Verdicts typed in the request (`RULE-004 wrong: it truncates on purpose`) are recorded as given. Without the tool and without typed verdicts (headless) do not guess: leave every rule unreviewed and say so.
3. **Record** into `analysis/<system>/RULE_REVIEWS.json`:

```json
{ "system": "<name>", "version": 1, "reviews": {
    "RULE-004": { "verdict": "confirmed", "at": "<ISO time>", "title": "<rule title>", "note": "<their words>" } } }
```

`verdict` is `confirmed` (Right), `wrong` (Wrong, or not wanted) or `discuss` (Not sure). Change an earlier entry only when a new answer replaces it. Write `RULE_REVIEWS.md` from it: a short paragraph and a table `Rule | Verdict | When | Title | Note` sorted by rule number. Refresh the report.
4. **What happens next** (tell the person in three lines): rules marked wrong or discuss are not settled; the brief lists them as open questions and never builds the behavior contract on them; transform and reimagine never pin a wrong rule as the oracle and stop on a P0 rule still under discussion. Next: `brief` (run it again if the brief exists and any rule changed).
