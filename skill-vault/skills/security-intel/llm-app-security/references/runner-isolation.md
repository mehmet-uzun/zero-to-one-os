# Isolating an agent runner that works on untrusted code

Use when your platform runs an AI agent over repositories, pull requests, documents or tickets that someone outside your team can influence. The agent can be steered by the content it reads, so design the runner as if every job were hostile. Defensive design notes: configure and test them on infrastructure you own.

## Data flow to map first

1. Operator or UI creates a job.
2. A queue hands the job to a worker (the privileged component: it controls the container runtime).
3. The worker checks out the target and starts the agent inside a per-job container.
4. The agent sends repository content to a model provider endpoint (data egress).
5. Results are written back and shown to the operator.

Every arrow is a trust boundary. List what crosses it and who controls it.

## Per-job isolation checklist

| Control | Why |
|---|---|
| One disposable container per job, removed on exit, plus a sweep that removes stale labelled containers and networks left by crashes | A job cannot see another job's files or state |
| Dedicated per-job network (create before, remove after) | Jobs cannot reach each other or internal services by name |
| Never mount the container-runtime socket, the database, the project `.env` or other jobs' directories into the job | The usual escalation path from a hijacked agent to the host |
| Writable per-job checkout; the shared cache is read-only or rebuilt, never reused after a format change (a stale cache is a poisoning channel) | One job cannot leave a payload for the next |
| Copied job home directory, mode `0700`; copy only the identity files the chosen provider needs | A job never sees another provider's token or the operator's settings, hooks or MCP config |
| Pass only the selected provider credential as environment; with an aggregator provider, copy none of the native provider login files | Least privilege per job |
| Run the agent process as a per-job unprivileged uid with no supplementary groups and no-new-privileges, even when the supervisor runs as root | Contains a compromised agent inside its own uid |
| Resolve moving refs (`HEAD`, branch names) to a commit hash once per job, before cache keys are built | The cache key matches what was scanned; no stale `@HEAD` cache |
| Pin the agent CLI and package manager to exact versions (and checksums for downloaded binaries); no `@latest`, no self-update at startup | The runner itself is a supply chain target |
| Keep secret mounts for the supervisor under a root-only parent directory | A worker child cannot walk into them |

## Capabilities you may grant on purpose (and the safer default)

Some tools give agents root inside the job container, a package manager, a compiler and direct internet. Treat each as a recorded decision, not a default:

| Capability | Risk | Safer default or compensating control |
|---|---|---|
| Root inside the job container | A container is not a boundary against a kernel or runtime exploit | Unprivileged uid; run the whole stack on a dedicated VM or host that holds nothing else of value |
| Direct outbound internet | Exfiltration of repository content or tokens | Egress allowlist at the host firewall or network policy (model endpoint, package registry mirror); no internet if the task allows it |
| Installing packages and running the target's tests | Executes attacker code | Only inside the job container, with no secrets in its environment other than the provider credential |
| Auto-update of the agent CLI | Trusts the registry for an executable | Off by default; update by reviewed version bump |

State plainly in the deployment notes that the container is not the only security boundary.

## Operator checklist (put it in the runbook)

- [ ] Stack runs on a dedicated VM or host, never beside unrelated sensitive workloads.
- [ ] API and UI sit behind authentication; an unauthenticated API lets anyone enqueue jobs and spend provider quota. Network isolation or an authenticating reverse proxy, plus rate limits.
- [ ] Repository tokens are read-only, short-lived and limited to the repositories being scanned; provider keys rotate on a schedule.
- [ ] The provider endpoint's data-retention terms match the sensitivity of the code sent to it.
- [ ] Secrets files are gitignored and a secret scanner runs as a pre-commit hook.
- [ ] Dependencies are updated by a bot and reviewed on pull requests; base images are pinned by digest.

## Model-generated drafts (workflows, scripts, configuration)

When the model drafts something the platform will later run, generate it in a tool-less, session-less harness (no tools, no repository access, no user settings, no persisted session). Store only a validated draft or a safe failure message, never raw invalid output, and validate again on the server side before an editor or resource table accepts it. Natural-language requests that drive generation are untrusted input too.

## Tests worth writing (run them in CI)

1. Job container command line contains no runtime socket, database or `.env` mounts.
2. Job home built for an aggregator provider contains none of the native provider login files or user hooks.
3. The agent process is launched with a per-job uid, cleared groups and no-new-privileges (assert the argument list; do not use a shell string).
4. A moving ref is resolved to a hash before the cache key is computed, and a stale cache from an older marker version is rebuilt, not reused.
5. Stale labelled containers and networks are removed on supervisor start.
6. Dockerfiles install the agent CLI at an exact version; `latest` fails the build check.

## Pitfalls

- Treating the container as the whole boundary and skipping the host-level controls.
- Giving the supervisor's socket to the job "temporarily".
- Sharing one login home across jobs because it is faster.
- Reusing a warmed checkout cache after the cache format changed.
- Leaving the API unauthenticated because it "only listens internally".
