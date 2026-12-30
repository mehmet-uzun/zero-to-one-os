# Capacity forcing questions

Walk these one at a time, in order. Write each answer down. An unanswered question is the next investigation. Give the recommended answer with each question.

1. **What is your bottleneck, and have you confirmed it empirically?**
   Recommended: a named, measured stage with queue-time data showing where work waits. "Escalations take too long" is not a measurement. Every system has one binding constraint at a time; sizing around the wrong one wastes the hires. If unknown, run the process-mapping steps first.

2. **What service trade-off are you accepting?**
   Recommended: a written choice such as fast vs empathetic, broad vs deep, low cost vs high quality. AHT, SLA and shrinkage inputs are the operational form of that choice; if they disagree (AHT set for empathy, SLA set for speed) the plan is internally inconsistent.

3. **What is demand at P90, and what is the gap to P99?**
   Recommended: two numbers from the last 90 days with the calendar context of each (for example a normal Tuesday vs the day after a release). Sized to P50 you miss SLA about half the days; sized to P99 you overstaff by 30-50%. P90 is the operating point.

4. **At the planned utilization, what is P(SLA breach) at P90 and at P99?**
   Recommended: two computed probabilities from Erlang-C with your N, AHT and SLA target. Above 10% at P90 means understaffed at the sizing point. Above 50% at P99 means no surge plan.

5. **Have you budgeted replacement hires for this year's attrition?**
   Recommended: yes, with a number. At 30% annual attrition a 20-person team loses about 6; "add 5 net" is then "hire 11".

6. **When does span of control trigger a manager hire, and who is the candidate?**
   Recommended: a specific quarter from `hiring_sequencer.py` and at least one identified candidate. Past 7 ICs per manager 1:1s degrade and attrition climbs; past 10 is a coverage crisis. Hire before crossing 10.

7. **What is the surge plan for the P99 day?**
   Recommended: a documented overflow tier, contracted capacity, on-call rotation and escalation tree, or a written degradation contract ("on P99 days SLA extends to X minutes and customers are told proactively"). "We will figure it out" makes the peak day a visible failure.

## Process-mapping questions (before step 3 of SKILL.md)

1. Measured cycle time for the top three longest stages, or estimates? Measured.
2. As-is or to-be? As-is first.
3. Where are the handoffs and how long does each wait? Log the median per handoff.
4. Batch size per stage? Drive toward one item at a time where possible.
5. Rework rate per stage? Surface it; hidden rework commonly drives a large share of service-process cycle time.

Walk depth-first: do not open question 4 before 1 to 3 are answered.
