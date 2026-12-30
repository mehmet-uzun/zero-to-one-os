# Flow and queueing reference

## Process mapping rules

- Stage types: `value-add` (changes the work product in a way the customer would pay for), `wait` (queued, idle, or waiting for someone), `rework` (exists to fix an upstream defect). Most stages are not value-add.
- Value-add ratio = value-add P50 / total P50. Healthy above 25% in the saas profile; manufacturing expects more (35%), services and healthcare accept less (20%).
- Detection thresholds by profile (`bottleneck_detector.py`):

| Profile | Stage multiplier vs value-add mean | Max wait share | Max rework share |
|---|---|---|---|
| saas | 2.0 | 40% | 15% |
| services | 2.5 | 50% | 15% |
| manufacturing | 1.8 | 30% | 10% |
| healthcare | 2.5 | 55% | 12% |

- Wait stages measured in days are almost always batched approvals ("I review everything on Friday"). Batching adds about half the batch interval to every item's wait with no quality benefit.
- Rework is an upstream quality problem. Add the check (error-proofing) at the earliest stage that can detect the defect; adding a final inspection stage raises cycle time without reducing defects.
- Local optimization: speeding a stage that is not the constraint only builds inventory in front of the constraint.
- Adding people to a wait-bound process raises WIP and lengthens cycle time (Little's Law). Check wait share before any staffing change.
- Documented process vs actual process can differ a lot (skipped stages, loops). Use ticket timestamps or event logs, not target durations.
- Lane notation: one swim-lane per owner; a handoff is a lane change. Gateways and message flows are not needed for this analysis.

## Little's Law

In steady state, average items in system L = arrival rate x time in system W. Consequences: demand, WIP and wait cannot be chosen independently; cutting handle time is equivalent to hiring up to the utilization ceiling; a WIP limit caps W for a given throughput.

## Erlang-C (used by `capacity_modeler.py`)

For N agents and offered load a = arrivals per time x AHT (a < N for stability):

```
P(wait) = [a^N/N! * N/(N-a)] / [ sum_{k=0..N-1} a^k/k! + a^N/N! * N/(N-a) ]
P(answered within T) = 1 - P(wait) * exp(-(N-a) * T / AHT)
```

The script converts daily volume to load using working hours per day, sizes raw agents to P90 demand at 70/80/90% utilization, then divides by (1 - shrinkage) to get loaded FTE. Headroom is the extra daily volume before P(breach) at the current productive FTE passes 10%.

## Variability and utilization

Queue delay grows with the factor U/(1-U): 4 at 80%, 9 at 90%, 19 at 95%, 99 at 99%. Variability multiplies it (VUT: variability x utilization factor x mean service time). Sustained utilization above 85% risks throughput collapse; keep the sizing point at or below 80%.

## People factors (used by `hiring_sequencer.py`)

- Ramp: linear from 50% to 100% productivity over `ramp_time_weeks`. Profile defaults: support 8 weeks, cx 10, bizops 12, finance-ops 14, it-ops 10.
- Annual attrition defaults: support 30%, cx 28%, bizops 18%, finance-ops 15%, it-ops 20%. The sequencer converts it to a quarterly rate and adds replacements to the gap. Replace defaults with your observed last-12-month figure.
- Shrinkage defaults: support 30%, cx 32%, bizops 25%, finance-ops 22%, it-ops 28%. Below 15% likely understates non-productive time; above 40% verify against time-on-task data.
- Span of control: manager trigger above 7 ICs per manager; 5 to 8 direct reports is the usual healthy range.
- Hire early: later hires miss the ramp window, hence the 35/30/20/15 split by quarter.
- Multi-channel blended work carries a 15-25% productivity premium over a naive sum of single-channel sizes.

## Strategy shows up in staffing

If the plan funds firefighting at 80% and improvement at 20%, the real strategy is firefighting. Reserve explicit capacity for process improvement or it will not happen.
