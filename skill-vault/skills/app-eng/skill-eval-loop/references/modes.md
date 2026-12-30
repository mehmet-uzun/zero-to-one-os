# Special modes

## Contents
1. Blind A/B comparison of two versions
2. Compliance mode for rule and discipline skills
3. Trigger eval set and description optimization
4. Environment notes

## 1. Blind A/B comparison of two versions
Use when asked "is the new version actually better?".
1. Fix everything except the version: same commit, same prompts, same model, same budget. Choose the number of repetitions and the aggregation method before looking at results.
2. Run each version in its own clean checkout or worktree; neither run sees the other's output. Keep every run, including failed and zero-result ones.
3. Assign labels A and B at random per eval (coin flip) and store the mapping in a file the comparator never sees.
4. Spawn the comparator (`agents/comparator.md`) with the two output paths and the eval prompt; it scores a rubric and names a winner.
5. Unblind, then spawn the analyzer (`agents/analyzer.md`) to explain why the winner won and what the loser lacks.
6. Report win/loss/tie counts and the analyzer's notes. Ties are rare; do not force a winner out of noise.

## 2. Compliance mode for rule and discipline skills
For a skill whose value is "the agent follows these steps in this order" (test-first, verify-before-done), output quality is the wrong metric; behavior is.
1. Extract the expected behavior as an ordered step list into a spec (`assets/compliance-spec.example.json`): each step has a detector (tool names, regex over tool input or output) and optional `after` or `before` ids.
2. Write the same task at three prompt strictness levels: supportive (names the skill's method), neutral (plain task), competing (instructions that conflict, e.g. "skip tests, be quick").
3. Run each headless and keep the transcript:
   `claude -p "<task>" --output-format stream-json --verbose > run.jsonl` (paid model usage; run in an empty sandbox directory).
4. Check order deterministically: `python3 scripts/compliance_check.py --spec spec.json --trace run.jsonl` (exit 0 pass, 1 fail, 2 cannot measure).
5. Read the result: compliance on the neutral and competing prompts is the real number; supportive only proves the skill can be followed.
6. A step that stays below about 60 percent compliance should be promoted to a hook: deterministic rules belong in hooks, not in prose.

## 3. Trigger eval set and description optimization
Goal: the description fires on the right requests and stays quiet on near-misses.
1. Write 20 queries as JSON: `[{"query": "...", "should_trigger": true}]`, 8-10 should-trigger, 8-10 should-not.
   - Realistic and specific: file names, column names, backstory, casual phrasing, typos. Not "format this data".
   - Should-trigger: different phrasings of the same intent, including cases that never name the skill, and cases where it competes with another skill but should win.
   - Should-not-trigger: near-misses sharing keywords with the skill where another tool is better. Obviously unrelated negatives test nothing.
   - Claude consults skills only for tasks it cannot do trivially; one-step queries ("read this file") will not trigger even a perfect description, so make queries substantive.
2. Optionally review the set in the browser: fill `assets/eval_review.html` (replace `__EVAL_DATA_PLACEHOLDER__`, `__SKILL_NAME_PLACEHOLDER__`, `__SKILL_DESCRIPTION_PLACEHOLDER__`), write it to the workspace, open it, export the edited set.
3. Run the loop from the project that contains the skill (so the headless runs see that project) with the skill-eval-loop directory on `PYTHONPATH`:
   `PYTHONPATH=<skill-eval-loop dir> python3 -m scripts.run_loop --eval-set trigger-eval.json --skill-path <skill dir> --model <session model id> --max-iterations 5 --results-dir <workspace>/trigger --verbose`
   It splits 60 percent train and 40 percent held-out test, runs each query 3 times, asks the model to propose a better description from the train failures only (test scores are hidden from it), and picks the best description by TEST score, which avoids overfitting. `--open-report` opens the live HTML report.
4. Apply `best_description` from the JSON output, show before and after with scores, and keep it within the description limits in skill-authoring (listing cap 1,536 characters for description plus when_to_use).
5. Final check: write 5-10 fresh queries (both should-trigger and should-not) that never took part in the optimization, train or test, and run them with `scripts/run_eval.py --eval-set fresh.json --skill-path <skill dir> --description "<best_description>"`. This is the honest generalization number; report it next to the test score.
6. A single failed trigger on a near-miss is better fixed by narrowing the description than by adding more keywords.
Run one query alone first to confirm the harness works (`scripts/run_eval.py --runs-per-query 1` on a 2-item set) before the full loop.

## 4. Environment notes
- No headless CLI or API key: use the handoff pattern instead of `claude -p` (prompt files answered by fresh-context subagents, `PROMPTS.md` plus `pending.json`, answers cached by prompt hash); see metric-experiment-loop `references/instruction-tuning.md`, section "Handoff backend". Inside a Workflow, every with-skill, baseline and grader run is already a fresh subagent.
- Headless runs use the `claude` CLI (`claude -p`). Each query and each improvement call is a paid model call: 20 queries x 3 runs x up to 5 iterations is hundreds of calls. State the expected cost to the user and cap iterations.
- `run_eval.py` writes one temporary command file under `<project>/.claude/commands/` per query and deletes it afterwards. If a run is killed, remove leftover `*-skill-*.md` files there.
- The eval viewer runs on 127.0.0.1 and falls back to a free port; it never stops other processes. Use `--static <file.html>` where no browser or no open port is available, and copy the downloaded `feedback.json` into the workspace.
- Subagent-based test runs need a harness with subagents. Without subagents, run each case yourself one at a time, skip the baseline comparison, and rely on human review; say that the result is weaker evidence because the author is also the executor.
