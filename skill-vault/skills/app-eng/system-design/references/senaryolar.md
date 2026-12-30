# Scenario matrix

Use to compare two to four architecture options against concrete futures instead of opinions. Keep it light: a table per option beats an essay.

## 1. Option sheet

For each option record:

- Structure: components, communication (sync or async, protocols), data management and consistency, deployment model.
- Quality attributes: scalability profile and bottlenecks, failure modes and recovery, latency and throughput expectations, security model and attack surface.
- Fit: technology stack, team skills (Conway), build, test, deploy and monitor workflow, evolution path.

Candidate families: layered or modular monolith, plugin architecture, microservices, event-driven, CQRS and event sourcing, strangler migration, API gateway with backends, serverless, container-native.

## 2. Scenario matrix

Score each option under each scenario (use pass, strain, fail with one line of reason, or numbers when you have them).

| Dimension | Scenarios |
|---|---|
| Load | Normal day, peak, stress beyond capacity, sudden spike |
| Growth | Linear, exponential, new region, new feature families |
| Failure | Single component down, infrastructure outage, cascade, disaster recovery |
| Evolution | Technology migration, business-model change, new regulation, new competitor feature |

For each cell note the impact on performance, cost, delivery speed and risk.

## 3. Trade-off axes to state explicitly

Latency vs throughput, consistency vs availability, caching vs freshness, horizontal vs vertical scaling, stateless vs stateful, synchronous vs asynchronous, coupling vs autonomy, development speed vs runtime performance, managed services vs control, observability vs privacy, cost vs performance.

## 4. Weighted decision (optional)

Assign weights from business priorities, score options, then run a sensitivity check: change each weight by plus or minus one step and see whether the winner flips. If it flips, the choice is fragile; gather evidence on that weight before deciding. Prefer non-dominated options (a Pareto view). Heavy weighted analysis belongs to a separate technology-evaluation method.

## 5. Risks and future-proofing

Implementation (technology maturity, integration, untested scaling), operational (deployment, monitoring gaps, auto-scaling, recovery), strategic (lock-in, skill dependency, evolution limits). Check adaptability: how costly is it to change the requirement, migrate the technology, or hand the system to a new team. For each high risk write a mitigation, an early-warning metric and a fallback option.

## 6. Output

A recommendation, the accepted trade-offs, a phased plan, validation criteria (metrics and gates), a review date or adaptation trigger, and ADR entries for the irreversible choices.

## Quality signal

Green: multiple options and scenarios, validated assumptions. Yellow: some options, estimated trade-offs. Red: single option, no scenarios, unvalidated assumptions.

Pitfalls: architecture astronautics (designing for imaginary scale), cargo-cult patterns, technology bias, premature optimization, scale obsession, ignoring evolution.
