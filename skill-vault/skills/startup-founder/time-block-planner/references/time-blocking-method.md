# Time-blocking method: plan every minute, revise without guilt

Mechanics behind `time_block_planner.py`.

## 1. Plan every minute

Give every minute of the workday a job, including lunch, buffers and an explicit flex block. An unassigned minute defaults to the path of least resistance, which is usually shallow: inbox, feeds, "quick checks". Deciding what to do next once, in batch, beats deciding continuously under depletion; practitioners report a time-blocked hour is worth noticeably more than an unstructured one (claims of 1.5 to 2 times are common; treat as anecdotal).

The planner enforces this literally: its timeline is gap-free from `--start` to `--end`. Anything not claimed by a deep block, shallow batch, buffer or lunch becomes a named **flex block**, which is scheduled slack rather than accidental drift.

## 2. Block sizes

- **Deep blocks: 90 minutes minimum.** The planner widens shorter deep tasks to the floor and notes it.
- **Shallow batches: consolidated, not sprinkled.** The cost of shallow tasks is the switch, not the task. One window right after the deep blocks and one at the end of the day. A single shallow task goes to the end-of-day window so the morning stays protected.
- **Buffers: 10 minutes** between work blocks, also used for small physical resets.

## 3. Written plans beat willpower

Plans of the form "at time X in situation Y I will do Z" (implementation intentions) outperform bare goals like "I will write the spec this week"; meta-analyses show medium to large effects. A time block is exactly such a plan: the when is pre-decided, so the tired afternoon self follows it instead of renegotiating. You also cannot call something a distraction unless you know what it distracted you from, which is why the shallow audit runs before the plan decides what deserves time at all.

## 4. Revising without guilt

Every day breaks by mid-morning. The plan's value survives its own destruction:

1. **Revision is normal.** Re-run the planner with the surviving tasks and the current time as `--start`. Same rules, shorter day.
2. **Overflow is a decision.** If the redrawn day no longer fits, something is deferred by name. The planner's exit-2 refusal forces that choice to be explicit.

The goal is not to win against a changing schedule but to keep a deliberate say in what happens with the time that remains.

## 5. Fixed end time

Fix the end of the workday first and work backward. The hard stop makes the shallow budget real, forces triage of commitments, and turns "I'll just stay late" from a safety valve into a visible failure. Work expands to fill the time available, and bounded time compresses it back toward its true size. That is why `--end` is immovable and shallow overflow past it is a refusal (exit 2, naming what to defer) rather than a silent extension of the evening.
