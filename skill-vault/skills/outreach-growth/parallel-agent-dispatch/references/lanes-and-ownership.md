# Lanes and ownership

## Ownership strategies

| Strategy | Example | Best for |
|---|---|---|
| By directory | worker 1: `src/components/auth/`, worker 2: `src/api/auth/`, worker 3: `tests/auth/` | clear directory boundaries |
| By module | worker 1: login, register, logout; worker 2: roles, permissions, guards | feature-oriented or domain-driven code |
| By layer | UI; business logic; data layer and migrations | traditional layered code |

The cardinal rule: one owner per file. When a file genuinely needs edits from several lanes: (1) name one owner; (2) the others send that owner specific change requests; (3) the owner applies them in sequence; or (4) extract an interface file that non-owners import without modifying.

## Interface contracts

A contract file (types, signatures, API shapes) is owned by the lead and read-only for workers. Both sides implement against it. Changing it requires telling every dependent lane before the change lands.

```ts
// src/types/auth-contract.ts (lead-owned, workers read only)
export interface AuthResponse { token: string; user: UserProfile; expiresAt: number }
export interface AuthService { login(email: string, password: string): Promise<AuthResponse> }
```

## Integration shapes

| Shape | How | Pros | Cons |
|---|---|---|---|
| Vertical slice | each worker builds a whole slice (UI, API, tests) | independently testable, little integration | may duplicate utilities |
| Horizontal layer | each worker builds one layer across features | consistent patterns per layer | more integration points, the test layer depends on the others |
| Hybrid | slices plus one worker for shared infrastructure | fits most real features | needs a clear contract for the shared part |

## Branches

- Single branch: simple, needs strict file ownership; fine for 2-3 workers.
- One branch or worktree per worker: more isolation and explicit merge points; for 4 or more workers or overlapping areas. Confirm each worktree starts from the integration branch; reset it if not.
- Merge queue: never merge a lane with unresolved dependency failures; rebase each lane branch on the latest integration branch; re-run integration tests after every merge; merge sequentially.
- A stalled lane: evict it from the active set, snapshot what it found, regenerate a narrower scope, retry once with updated constraints.

## Lane risk tiers

| Tier | Example | Handling |
|---|---|---|
| 1 | isolated file edits, deterministic tests | cheap model, parallel |
| 2 | multi-file behavior change, moderate integration risk | standard model, contract required |
| 3 | schema, auth, performance, security | deep tier, own worktree, reviewer before merge, never parallel with a lane touching the same data |

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Workers block each other waiting for shared code | extract the shared piece into a lead-owned contract file; both implement against it |
| Merge conflicts despite ownership rules | a file was assigned twice, or a barrel or index file was edited by two lanes: one owner for those, or the lead merges them last |
| A lane finishes early but integration is blocked | the finished lane writes a stub of its downstream dependency so the other can continue; replace it at integration |
| Decomposition was wrong | stop new work, redistribute files, announce the change |
| Tests from one lane fail against another's code | the contract drifted; enforce an announcement before changing a contract file |
| Two lanes wait on each other | deadlock: give one a stub or partial result |
| Lanes finish at very different times | rebalance: reassign pending work from the overloaded lane |
