# Gantt charts and git graphs

## Gantt

Project schedules with phases, dependencies and milestones.

```mermaid
gantt
    title Release 2.0 plan
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    excludes weekends

    section Design
        API contract          :done,    design, 2026-03-02, 5d
        UI prototype          :active,  proto,  after design, 8d
    section Build
        Backend endpoints     :         be,     after design, 10d
        Frontend screens      :         fe,     after proto, 10d
        Integration tests     :crit,    it,     after be fe, 4d
    section Launch
        Beta release          :milestone, beta, after it, 0d
        General availability  :milestone, ga,   2026-04-20, 0d
```

- Task line: `Name :[tags,] [id,] start, duration-or-end`. Tags: `done`, `active`, `crit`, `milestone`.
- Start is a date in `dateFormat`, or `after id` (several ids allowed: `after be fe`). Duration uses `d`, `w`, `h`.
- `axisFormat` uses strftime codes; `excludes weekends` (or specific dates) skips non-working days.
- `todayMarker off` hides the "today" line in documents that outlive the schedule.
- Keep it under about 12 tasks; a longer plan belongs in a planning tool, with the diagram showing phases only.
- Some renderers strip styling directives from Gantt charts; do not encode meaning in color alone. Use the `crit` tag and task names.

## Git graph

Branching strategies and release flows.

```mermaid
gitGraph
    commit id: "init"
    branch develop
    checkout develop
    commit id: "feature A"
    branch feature-search
    checkout feature-search
    commit id: "search index"
    commit id: "search UI"
    checkout develop
    merge feature-search
    checkout main
    merge develop tag: "v1.0.0"
    checkout develop
    commit id: "feature B"
    checkout main
    branch hotfix-login
    checkout hotfix-login
    commit id: "fix login"
    checkout main
    merge hotfix-login tag: "v1.0.1"
    checkout develop
    cherry-pick id: "fix login"
```

- The default branch is `main`; `branch` creates and moves to a new branch, `checkout` switches.
- `commit id: "…"` gives a readable label; `tag: "…"` on a commit or merge marks a release; `type: HIGHLIGHT` or `type: REVERSE` changes the commit marker.
- `cherry-pick id: "…"` needs an existing commit id from another branch.
- A branch must exist before `checkout`; a merge needs the source branch to have at least one commit. Keep branch names to letters, digits, `-` and `_`; quote names that contain other characters.
- Show the strategy, not the history: 10–20 commits are enough to explain a branching model.
