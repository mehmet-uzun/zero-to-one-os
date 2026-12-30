# Root cause analysis methods

Pick the method from the problem's shape, verify every causal step with data, and
stop only at a cause the organization controls whose removal would prevent
recurrence.

## Selection

```
Proactive assessment, no failure yet?                  → FMEA
Safety-critical or system reliability event?           → Fault tree analysis
Human performance suspected as the main contributor?   → Human factors analysis
Recurring, process-related or customer-mandated?       → 8D (with fishbone and 5 Whys inside D4)
Several plausible cause categories (3 or more)?        → Fishbone, then 5 Whys on the likely branches
Single event, linear chain (1-2 factors)?              → 5 Whys
Unsure?                                                → Start with 5 Whys, escalate to fishbone
```

| Method | Problem type | Team | Typical effort |
|---|---|---|---|
| 5 Whys | Linear causation, clear failure point | 1-3 | Under 2 hours |
| Fishbone | Multi-factor, systemic | 3-8 | 2-8 hours |
| Fault tree | Safety-critical, multiple failure paths | 2-5 | Several days |
| Human factors | Procedure, training, workload, design-for-use issues | 3-6 | 2-4 hours |
| 8D | Recurring or customer-visible issues | Cross-functional | Spread over weeks |
| FMEA | Prospective, design or process review | 4-10 | 1-2 days |

Combine methods for complex events: 5 Whys to screen, fishbone to cover all
categories, fault tree to validate critical paths, human factors for people-related
causes, FMEA to prevent the next failure.

## 5 Whys

```
PROBLEM: <what, where, when, how much; facts only>
WHY 1: Why did <problem> occur?          BECAUSE: <cause>   EVIDENCE: <data, record>
WHY 2: Why did <cause 1> occur?          BECAUSE: <cause>   EVIDENCE: <data, record>
WHY 3 ... WHY 5
ROOT CAUSE: <usually a process, design or management-system cause>
```

Each "because" needs evidence, not opinion: "the tool wore" counts only if wear was
measured. Worked example (shape only): an instrument found overdue for calibration →
it was not on the schedule → the schedule was not updated at purchase → no procedure
step required it → the procedure predates the central equipment system → periodic
procedure review never checked compatibility with new systems. Root cause: the
procedure review process, not the person who missed the date.

Limits: assumes one chain; fails on interacting causes. Do not use alone for
safety-critical events.

## Fishbone (6M)

| Category | Look at |
|---|---|
| People | Training, competence, workload, communication |
| Machine (equipment, systems) | Calibration, maintenance, age, capacity, configuration |
| Method (process) | Procedures, instructions, missing controls, handoffs |
| Material (inputs, data) | Specifications, supplier lots, storage, data quality |
| Measurement | Instrument error, method, interpretation, sampling |
| Environment | Temperature, humidity, cleanliness, network, physical setting |

Software and information-security investigations often add **Software/Data** and
**Management (policy)** branches. Brainstorm without judgment, then prioritize causes
by likelihood and evidence, then verify the top causes with data. A fishbone
generates hypotheses; it is not proof.

## Fault tree analysis

Top-down from the undesired event using AND and OR gates. Basic events need no
further decomposition; undeveloped events are marked as data limitations. Derive
minimal cut sets: single-element sets are single points of failure and get priority;
AND gates show where redundancy protects. Quantify only when failure-rate data
exists.

## Human factors

Classify the unsafe act: **slip** (execution error in a routine task, mitigate with
error-proofing and forcing functions), **lapse** (memory failure, mitigate with
checklists and reminders built into the workflow), **mistake** (wrong plan or
decision, mitigate with decision aids and training), **violation** (intentional
deviation, mitigate with supervision, culture and removing the incentive). Then work
upward: preconditions (time pressure, fatigue, distraction, ergonomics,
communication), supervision (staffing, known problems left uncorrected), and
organizational influences (resources, process, climate).

## 8D

| Step | Content |
|---|---|
| D0 | Symptom recognition and emergency response |
| D1 | Team with the needed knowledge and authority |
| D2 | Problem definition, including is / is-not analysis |
| D3 | Interim containment, verified |
| D4 | Root cause and escape point (why detection missed it), verified |
| D5 | Permanent corrective actions chosen and verified to work |
| D6 | Implementation and validation |
| D7 | Prevention: systems, procedures and similar products or processes |
| D8 | Closure and team recognition |

## Red flags that the analysis stopped at a symptom

- The root cause contains "error", "mistake" or "did not follow": ask why the system
  allowed it.
- The only action is retraining or a reminder: training alone is the weakest action.
- The root cause is the problem statement reworded.
- No evidence is attached to the causal steps.
- One cause was fixed where several interacted (use fishbone or fault tree).
- "Cannot reproduce" was treated as "does not exist": widen sampling, check
  environmental correlations and the measurement system.

`scripts/check_capa.py` flags the first three as `review` findings.

## Root cause validation

- [ ] Verified with objective evidence
- [ ] Removing it would prevent recurrence
- [ ] Within the organization's control
- [ ] Explains all observed symptoms
- [ ] No other significant cause left unaddressed
