# Shallow-work budget: the 30-50% band, saying no, the shutdown ritual

Reference for `shallow_work_auditor.py` and the shutdown step.

## 1. The 30-50% band

Decide, ideally with whoever you answer to, what fraction of your time may go to shallow work, and hold the line. For almost any non-entry-level knowledge role the honest answer lands in 30 to 50 percent. Below 30 is usually fantasy (every organization has coordination overhead); consistently above 50 means the role is consumed by easily replicated work and the deep output that justifies it starves.

The auditor's `--budget` default of 50 is the top of the band, the most permissive defensible line. `OVER-BUDGET` (exit 2) is not a style warning: the day as listed cannot contain the deep work that matters, so cut, batch or delegate before building a schedule. Budgeting after scheduling is how shallow work wins.

## 2. Forcing question

Everything feels important to the person doing it. For every shallow item ask: how long would it take, in months, to train a smart recent graduate with no specialized training to do this? Months means it leans on hard-won expertise (probably deep). Days or weeks means shallow regardless of urgency, social pressure or visibility.

## 3. Why declared minutes, not feelings

Self-estimates of deep time are systematically inflated, so the auditor computes the share from declared minutes. Workplace studies of knowledge workers consistently find a few hours of productive device time per day, communication checks every few minutes, and hour-long uninterrupted stretches that are rare. Unbudgeted shallow work does not stay small; it fills whatever attention is left unclaimed. Budget first, then schedule.

## 4. Enforcing the budget

In order of leverage:

1. **Refuse.** The budget gives the refusal a number: "that puts me over my shallow budget this week" is a policy, not a mood. A hard stop makes every yes visibly displace something.
2. **Batch.** Surviving shallow work goes into at most two windows (the planner enforces this). Field experiments with always-on teams show that scheduled, collectively respected quiet periods improve collaboration, satisfaction and work quality. Protection works when it is scheduled, not heroic.
3. **Delegate or automate** anything a recent graduate could learn in days.

## 5. The shutdown ritual

End each workday by reviewing every open loop, capturing it into a trusted plan (today's incompletes get a home on tomorrow's list or the calendar), glancing at the next day, and marking completion with a fixed phrase ("Shutdown complete."). No work thoughts after the phrase.

Mechanism: unfinished tasks intrude on memory far more than finished ones, and unfulfilled goals stop intruding not only when completed but as soon as a specific plan for them exists. The ritual is that plan-making done in batch. It buys a recovered evening, and recovery refills the capacity the 4-hour ceiling spends. Skipping it leaks rumination into the evening and taxes tomorrow's best deep block.

`assets/shutdown_checklist.md` operationalizes the sequence; `focus_session_logger.py status` provides its review step (hours this week vs target, streak).
