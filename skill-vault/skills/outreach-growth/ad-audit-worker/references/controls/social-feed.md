# Slice: social feed ads platform

Platform slice `social` (audience-based feed, story and reel ads with automated placements and delivery). Categories: `measurement`, `creative`, `structure`, `audience`, `placement_budget`, `policy`.
Apply the cold-start contract (account, event source, conversion signal assessed separately) before judging maturity. Do not touch or judge units that are in a learning state except to help them exit it.

| ID | Category | Sev | Check | Pass when | Evidence |
|---|---|---|---|---|---|
| SOC-01 | measurement | critical | Browser event source installed and healthy | valid recent events; standard events used where they fit | event diagnostics |
| SOC-02 | measurement | critical | Server-side events and deduplication | server events on, shared event ID, no double counting. Diagnosis matrix: server events off with weak match is critical; on without dedup is high; on with dedup and weak match is a match-quality task | diagnostics |
| SOC-03 | measurement | high | Event match quality adequate | platform score in the healthy range per registry claim `server-side-event-quality`; low score starves optimization regardless of creative | diagnostics |
| SOC-04 | measurement | high | Domain verification and event prioritization applicable settings | verified where required; event limits and priority understood | settings |
| SOC-05 | measurement | high | Attribution setting stated with every ROAS or CPA | window cited next to each figure; platform-reported ROAS footnoted with its modeled-conversion premium and compared to a second source | report text, source comparison |
| SOC-06 | creative | high | Frequency and CPM trend read together | prospecting frequency high with rising CPM is a creative problem, not a budget cut; retargeting frequency judged separately | trend export |
| SOC-07 | creative | high | Concept diversity and volume | distinct concepts per audience; enough fresh variants for automated delivery; native-style and proof formats tested | inventory |
| SOC-08 | creative | medium | Hook strength measured for video | early-view retention reviewed per hook; weak hook replaced before body copy edits | video metrics |
| SOC-09 | structure | high | Fragmentation and consolidation | few well-funded units; learning-limited units over a week consolidated or moved to a higher-volume event | unit status, spend |
| SOC-10 | structure | medium | One unit does not carry most of a campaign | share check; fragility flagged | share table |
| SOC-11 | structure | medium | Objective matches the business goal; budget level (campaign vs set) chosen deliberately | objective and optimization event aligned with the outcome | structure export |
| SOC-12 | audience | medium | Audience overlap between sibling units | high overlap fragments signal; consolidate rather than patch with bid caps | overlap report |
| SOC-13 | audience | medium | Seed and exclusion quality | lookalike or similar seeds built from best customers by value; customers and recent converters excluded; custom audience freshness within the retention window | audience list |
| SOC-14 | audience | medium | Broad vs narrow tested | broad targeting with strong creative tested against narrow stacks | experiment record |
| SOC-15 | placement_budget | medium | Automated placements are the default; manual exclusions have evidence | placement breakdown reviewed; manual limits justified | placement report |
| SOC-16 | placement_budget | medium | Budget adequacy and utilization | budget supports the event volume the optimization needs | spend and event data |
| SOC-17 | policy | critical | Special ad category declared correctly | misclassification is a takedown risk; critical regardless of performance | category settings |

Cold-start rule: if any dimension is confirmed cold, plan measurement validation and staged tests; mark creative judgments `unknown`, not `fail`.
