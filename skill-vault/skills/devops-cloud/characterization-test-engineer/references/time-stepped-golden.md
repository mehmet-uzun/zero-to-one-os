# Time-stepped golden master (animation and transitions)

Use when the behavior to pin is how a value changes between two states (a bar growing, a slice sweeping, a transition easing), not only the final value. A single before and after assertion cannot catch a regression that mis-paints only the intermediate frames.

## Technique

1. **Make time a parameter.** Drive the animation with a fixed or manually advanced clock (a debug elapsed-milliseconds setter, a fake timer, an injected scheduler). Never use wall time.
2. **Make the curve deterministic.** Use linear easing and fixed bounds (min and max limits, fixed viewport) so every sample is reproducible and a human can predict it.
3. **Sample at fixed timestamps.** Step the clock to a list of times (for example 0, 25, 50, 75 and 100 percent of the duration, plus one past the end) and capture the geometry or state at each: position, size, angle, opacity, whatever the visual exposes.
4. **Serialize the trajectory** as stable JSON: sorted keys, fixed float precision, no timestamps, ids or machine paths.
5. **Compare against a committed baseline file** per scenario.

## Baseline life cycle

- First run: no baseline exists. Write the new trajectory to a separate directory (for example `baselines-new/`) and fail with a message telling the reviewer to inspect the file and move it into the committed baseline directory. Passing on first run would record whatever the code does without review.
- Mismatch: fail and write the expected and actual trajectories side by side (for example `*.expected.json` and `*.actual.json` in a diff directory) so they can be diffed directly.
- Intentional change: delete the baseline, rerun, review the new file, move it into place in a separate commit with the reason.
- The diff and new-baseline directories are git-ignored; only the reviewed baselines are committed.

## Rules

- A missing baseline or a harness that cannot step the clock is a failure, never a skip (same rule as a missing oracle).
- Record the equivalence count: scenarios times samples actually compared.
- Prove it can fail: change the easing, duration or an offset slightly, confirm the golden test goes red, restore.
- Keep scenarios small and named by behavior (`bar-grows-from-zero`, `slice-sweeps-clockwise`), one baseline file each.
