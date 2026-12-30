# Evaluators

The evaluator is the ground truth of the loop. It must be a command that exits 0 and prints one line `<metric>: <number>`. Everything else on stdout is ignored; the last matching line wins.

## Bundled (python3 standard library)

| Script | Prints | Example |
|---|---|---|
| `scripts/eval_speed.py` | `p50_ms`, `p95_ms` | `--cmd "python3 bench.py" --runs 5 --warmup 1` |
| `scripts/eval_size.py` | `size_bytes` | `--path dist/main.js --build "npm run build"` |
| `scripts/eval_pass_rate.py` | `pass_rate` (0-1) | `--cmd "pytest tests/ -q --tb=no"` |

Memory: wrap the command in `/usr/bin/time -l` (macOS) or `/usr/bin/time -v` (Linux) inside your own evaluator and print `peak_mb`. Build time: time the build command as eval_speed does. They run the user's own command through the shell: the loop's owner chooses it, the agent never does.

Test it: `python3 scripts/eval_speed.py --cmd "true" --runs 3`.

## Contract for a custom evaluator

1. Deterministic enough: report the median of several runs, not one.
2. Fails loudly: non-zero exit on any failure; never print a score when something broke.
3. Fast: bounded by the time budget; the loop kills it at the timeout and counts a crash.
4. Not editable by the agent: lock the script, its data and the tests it uses (`experiment.py init --lock`).
5. Resistant to the obvious shortcuts: tests cannot be deleted, benchmark input cannot be cached away. Write the loophole you worry about into `program.md`.

## LLM-judge evaluators (optional, can cost money)

For text quality (headlines, copy, prompts) the evaluator can ask a model to score outputs. Rules: the judging prompt lives inside the locked script; the judge sees the artifact and a fixed test set, not the loop's history; use a free or already-paid local agent CLI if available, else state the per-call cost and the cap before starting; score several cases and average; print `quality_score` on a fixed scale; keep a deterministic check (length, banned phrases, required sections) next to the model score so that a pure model drift is visible. Never let the model that generates also be the one that judges inside the same context.
