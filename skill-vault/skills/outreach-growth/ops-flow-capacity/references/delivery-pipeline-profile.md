# Optional profile: software delivery pipeline

Apply the same constraint logic to a code delivery flow. Treat this as stage data for `process_documenter.py` and `bottleneck_detector.py`, not as a separate method.

## Stage split

Cycle time = open to first review + review to approval + approval to merge + merge to deploy. Enter each segment as a stage (type `wait` unless someone is actively working). The longest waiting segment is the candidate constraint; confirm with measured P50 and P90 per segment.

## Fix per bottleneck

| Longest wait | Typical fix |
|---|---|
| Review queue (waiting for reviewers) | Reviewer rotation with an SLA; smaller changes |
| Flaky tests (reruns) | Flaky-test budget and quarantine |
| Deploy gates (manual approval, change board) | Progressive delivery with feature flags |
| Database migrations (locks, scheduled windows) | Zero-downtime migration patterns |

## Reference metrics

| Metric | Elite | High | Medium | Low |
|---|---|---|---|---|
| Deployment frequency | multiple per day | daily to weekly | weekly to monthly | less than monthly |
| Lead time for changes | under 1 hour | 1 day to 1 week | 1 week to 1 month | over 1 month |
| Time to recovery | under 1 hour | under 1 day | 1 to 7 days | over 7 days |
| Change failure rate | 0-15% | 16-30% | 16-45% | 46-60% |

Bands overlap in the source data; treat them as orientation, not grades.

## Engineering manager trigger

Five to seven ICs without a manager: first manager hire. Three or more managers without a director: director hire. This matches the span-of-control logic in `hiring_sequencer.py`.

Quality signal: an escape rate above 15% (bugs found in production vs caught earlier) means quality discipline is broken; rework share in the process map will show it.
