# Sprint data schema

All three analysis scripts read one JSON file. A complete six-sprint example is `assets/sample_sprint_data.json` (names are placeholders).

```json
{
  "team_info": {"name": "Example Team", "size": 5},
  "sprints": [{
    "sprint_number": 1, "start_date": "2024-01-08", "end_date": "2024-01-19",
    "planned_points": 23, "completed_points": 18,
    "added_points": 3, "removed_points": 2, "carry_over_points": 5,
    "team_capacity": 40, "working_days": 10, "team_size": 5,
    "stories": [{"id": "US-101", "points": 8, "status": "completed",
                 "created_date": "2024-01-08", "completed_date": "2024-01-16",
                 "blocked_days": 0, "priority": "high"}],
    "blockers": [{"id": "B-001", "created_date": "2024-01-10", "resolved_date": "2024-01-12",
                  "resolution_days": 2, "category": "external"}],
    "ceremonies": {"daily_standup": {"attendance_rate": 0.92, "engagement_score": 0.85}}
  }],
  "retrospectives": [{
    "sprint_number": 1, "went_well": ["..."], "to_improve": ["..."],
    "action_items": [{"owner": "Member A", "priority": "high", "status": "completed"}]
  }]
}
```

Minimums: velocity analysis needs 3+ sprints (6+ for a meaningful Monte Carlo); health scoring needs 2+ sprints with ceremony and story data; retro analysis needs 3+ retrospectives with action items. Missing fields suppress the affected dimension; report the gap instead of filling it.

Tracker export mapping: story points to `completed_points` and `planned_points`, issues resolved in the sprint to `stories`, flagged or blocked issues to `blockers`, scope changes during the sprint to `added_points` and `removed_points`.
