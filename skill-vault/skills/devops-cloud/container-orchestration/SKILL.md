---
name: container-orchestration
description: "Write or fix Kubernetes manifests, Helm charts or env overlays: probes, resources, RBAC, HPA/PDB, NetworkPolicy; diagnose CrashLoopBackOff, OOMKilled, Pending pods; build operators and CRDs. Türkçe: k8s manifest yazma, Helm chart, pod arıza teşhisi, operatör geliştirme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Container orchestration

Write production-grade Kubernetes manifests, charts and environment overlays with the right probe, resource, RBAC, scaling and network decisions; diagnose failing pods from evidence; and build operators whose reconcile loops are checked by deterministic linters. Changes reach a cluster only after dry-run and diff evidence and explicit human approval.

## When to use

- Writing manifests for a service: Deployment, StatefulSet, Job or CronJob, Service, Ingress, ConfigMap and Secret references, ServiceAccount and RBAC, HPA, PDB, NetworkPolicy.
- Turning manifests into a chart, designing `values.yaml`, or adding base plus dev/staging/prod overlays.
- Reviewing or fixing probes, requests and limits, security context, RBAC or autoscaling.
- Diagnosing a pod that is Pending, CrashLoopBackOff, ImagePullBackOff, OOMKilled, or Running but not Ready.
- Designing a CRD, writing a reconcile loop, or auditing an operator's maturity.

## When not to use

- The image itself (Dockerfile, size, image CVEs): use `container-images`.
- An independent pre-apply review of someone's manifest or chart diff: use `infra-change-reviewer`.
- Choosing and running the rollout (canary, blue-green, rollback during a release): use `safe-deploy`.
- A live production outage: use `incident-response`; a read-only "is prod healthy now" check: use `prod-health-check`.
- Provisioning the cluster, node pools or cloud networks as code: use `infra-as-code`; choosing cloud services: use `cloud-platform`.
- SLOs and alert rules: use `reliability-slo`; the CI workflow that deploys: use `ci-pipelines`.

## Steps

1. **Gather inputs from the repo, not from memory.**
   - Image reference with a pinned tag or digest (Dockerfile, build config, CI), container port, health endpoints (a cheap liveness path and a readiness path that may check dependencies).
   - Environment variables from `.env.example` or app config, split into non-secret (ConfigMap) and secret (Secret reference).
   - Workload type: web, API, worker, scheduled job, stateful service. Dependencies from a compose file become Service DNS names.
   - Existing manifests (`k8s/`, `deploy/`, `manifests/`, `charts/`) and tooling (plain YAML, kustomize, chart). Follow what exists; do not introduce a second style.
   - Cluster facts: version, ingress class, certificate issuer, Pod Security admission level, whether a NetworkPolicy-enforcing CNI is installed.
2. **Pick the resource set.**

   | Workload | Resources |
   |---|---|
   | Web or API | Deployment, Service (ClusterIP), Ingress if external, HPA, PDB, NetworkPolicy, ServiceAccount, ConfigMap |
   | Worker / consumer | Deployment (no Service), HPA on CPU or queue depth, PDB, NetworkPolicy, ServiceAccount |
   | Scheduled task | CronJob (`concurrencyPolicy: Forbid`, history limits), ServiceAccount |
   | One-off task (migration) | Job (`backoffLimit`, `ttlSecondsAfterFinished`, `restartPolicy: OnFailure` or `Never`) |
   | Stateful | StatefulSet, headless Service (`clusterIP: None`), PVC templates, PDB |

   Write one file per resource (`deployment.yaml`, `service.yaml`, ...) or one `app.yaml` separated by `---`; match the repo. Templates: [references/workloads.md](references/workloads.md).
3. **Write the workload with these decisions.**
   - **Labels:** `app.kubernetes.io/name`, `instance`, `version`, `component`, `part-of`, `managed-by`. Selectors use only `name` and `instance`; selectors are immutable and must never contain the version.
   - **Rollout:** at least 2 replicas in production, `RollingUpdate` with `maxSurge: 1` and `maxUnavailable: 0`, `terminationGracePeriodSeconds` longer than the app's drain time.
   - **Image:** pinned tag or digest, `imagePullPolicy: IfNotPresent`; never `latest`.
   - **Probes:**

     | Probe | On failure | Use for |
     |---|---|---|
     | `startupProbe` | Kills the container if it never starts | Slow starters (JVM, large Python apps); budget = `failureThreshold x periodSeconds` (30 x 5 s = 150 s) |
     | `livenessProbe` | Restarts the container | Deadlock or hung process only; never check dependencies here |
     | `readinessProbe` | Removes the pod from Service endpoints | Temporary unavailability (warming cache, lost DB connection) |

     Use a `startupProbe` instead of a long `initialDelaySeconds` on liveness. TCP probes for non-HTTP services.
   - **Resources:** requests and limits on every container. Starting profiles, then tune: request close to P50 observed usage, limits 2-3x requests for CPU, memory limit at or above observed peak (equal to the request for workers, for predictable scheduling).

     | Type | CPU request / limit | Memory request / limit |
     |---|---|---|
     | Web | 100m / 500m | 128Mi / 256Mi |
     | API | 200m / 1000m | 256Mi / 512Mi |
     | Worker | 250m / 1000m | 512Mi / 512Mi-1Gi |
     | JVM | 500m-1 / 2x request | 512Mi-2Gi, with headroom above `-Xmx` |
     | Sidecar | 10-50m / 100m | 32-64Mi / 128Mi |

   - **Security context** (Pod Security `restricted`): `runAsNonRoot: true`, numeric `runAsUser`/`fsGroup`, `seccompProfile: RuntimeDefault`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true` with `emptyDir` for `/tmp` and caches, `capabilities.drop: [ALL]`. No `privileged`, `hostNetwork`, `hostPID`, `hostIPC`, `hostPath` in application workloads.
   - **Config and secrets:** non-secret config via `envFrom: configMapRef` or mounted files; secrets via `secretKeyRef` or mounted Secret volumes. Secret manifests contain placeholders only; real values come from an external secret store, sealed or encrypted secrets, or the platform. Secret data is base64, not encryption.
   - **Identity:** a dedicated ServiceAccount per app. If the app does not call the Kubernetes API, set `automountServiceAccountToken: false` on the ServiceAccount and the pod. If it does, grant a namespaced Role with exact resources, verbs and `resourceNames`; never wildcards, never `cluster-admin`.
4. **Add availability and network controls.**
   - Service `ClusterIP` for internal traffic; Ingress or Gateway with TLS, `ingressClassName`, a certificate issuer annotation placeholder and a placeholder host the user fills in. `pathType: Prefix` for sites, `Exact` for fixed API paths.
   - HPA (`autoscaling/v2`): start at 70% CPU, `minReplicas: 2`, `maxReplicas: 10`; it needs CPU requests to compute utilization. Custom or queue metrics need a metrics adapter.
   - PDB: `maxUnavailable: 1` or `minAvailable` below the replica count; `minAvailable` equal to replicas blocks node drains, `0` protects nothing.
   - NetworkPolicy: default-deny ingress for the namespace, then explicit allows (from the ingress controller to the app port, from the app to its database). If egress is restricted, allow DNS (UDP and TCP 53).
   - Namespace guardrails: ResourceQuota and LimitRange; spread replicas with `topologySpreadConstraints` or preferred pod anti-affinity across nodes and zones.
5. **Handle environments without forking manifests.** Kustomize base plus `overlays/{dev,staging,prod}` patching replicas, resources, image tag and config, or one chart with per-environment values files. Examples: [references/workloads.md](references/workloads.md#environment-overlays).
6. **Package as a chart** when the app is installed in many environments, by other teams, or with optional components. Structure, helpers, values design and the review and security tables: [references/charts.md](references/charts.md). Run `scripts/chart_analyzer.py` and `scripts/values_validator.py` with `helm lint` and `helm template`.
7. **Validate, then stop for approval.** Run the Verification commands. Before any `kubectl apply`, `kubectl delete`, `helm install/upgrade/uninstall` or `kubectl scale` against a non-local cluster, show the current context, the server-side dry-run result and the `kubectl diff` (or `helm diff`) output, and wait for an explicit yes. Production applies normally go through the deployment pipeline, not a workstation.
8. **Diagnose failing pods from evidence.** Events first, then `--previous` logs, then branch by state. Every diagnosis states the root cause, the evidence line (event or log) and a verification command. Branch table and commands: [references/debugging.md](references/debugging.md).
9. **Operators only when a chart cannot express the operations.** Use one when the app needs lifecycle automation (backup, restore, version migration, failover) or must be exposed to other teams as an API; otherwise a Deployment plus chart is enough. Reconcile is a loop, not a script: idempotent, status via the status subresource, finalizers for external resources, requeue on transient errors, no blocking calls. Pattern, CRD design, framework choice and maturity levels: [references/operators.md](references/operators.md); templates in `assets/`.

## Verification

```bash
SKILL_DIR=<directory containing this SKILL.md>
kubectl config current-context                                   # confirm the target before anything else
kubectl apply --dry-run=client -f k8s/                           # schema and syntax, offline
kubectl kustomize overlays/prod | kubectl apply --dry-run=server -f -   # admission, webhooks, quotas
kubectl diff -k overlays/prod                                    # exact change set (exit 1 = differences)

helm lint charts/app -f charts/app/values-prod.yaml
helm template app charts/app -f charts/app/values-prod.yaml | kubectl apply --dry-run=server -f -
python3 "$SKILL_DIR/scripts/chart_analyzer.py" charts/app --fail-on high
python3 "$SKILL_DIR/scripts/values_validator.py" charts/app/values.yaml --fail-on critical

python3 "$SKILL_DIR/scripts/crd_validator.py" --crd config/crd/bases --strict
python3 "$SKILL_DIR/scripts/reconcile_lint.py" --controller internal/controller
python3 "$SKILL_DIR/scripts/operator_capability_audit.py" --operator-dir . --min-level L1

# after an approved apply
kubectl rollout status deployment/app -n <ns> --timeout=5m
kubectl get pods -n <ns> -l app.kubernetes.io/name=app -o wide   # Ready, restarts 0
kubectl get events -n <ns> --sort-by=.lastTimestamp | tail -20
```

The work is done when the server-side dry-run passes, the diff contains only intended changes, the analyzer gates pass, and (after an approved apply) the rollout completes with all pods Ready and no restarts for several minutes. Without cluster access, report the offline checks that passed and mark server-side validation as not verified. Optional offline schema check: `kubeconform -strict -summary`.

## Pitfalls

- Liveness probes that check databases or downstream APIs restart healthy pods during a dependency outage and turn it into a cascade.
- `initialDelaySeconds` on liveness instead of a `startupProbe` either restarts slow starters or delays detection of real hangs.
- Limits without requests make requests default to the limits and over-reserve the node; HPA needs requests to work at all.
- Changing selector labels on an existing Deployment fails: selectors are immutable and the object must be recreated.
- `readOnlyRootFilesystem: true` without an `emptyDir` for `/tmp` and app caches crashes at runtime.
- NetworkPolicies do nothing without an enforcing CNI; a default-deny egress policy without a DNS allow breaks every lookup.
- `latest` tags with `IfNotPresent` leave nodes running different code under the same tag.
- A Job with `restartPolicy: Always` is rejected; a CronJob without `concurrencyPolicy: Forbid` can overlap runs.
- Raw Secret manifests committed to Git leak credentials; base64 is encoding, not encryption.
- Applying to the wrong context. Always print `kubectl config current-context` in the same command sequence as the apply.
- Exit code 137 means SIGKILL (usually OOMKilled); 143 means SIGTERM. CrashLoopBackOff backs off to 5 minutes between restarts, so watch events instead of waiting for logs.

## Requirements

- `kubectl` within one minor version of the cluster. Cluster access is needed only for server-side dry-run, diff, apply and live diagnosis; everything else works offline.
- Optional: `helm` 3 for charts, `kustomize` (also built into `kubectl -k`), `kubeconform` for offline schema validation, an operator framework CLI for scaffolding.
- `python3` 3.8+ (standard library only) for every script in `scripts/`. No paid service.

## References

- [references/workloads.md](references/workloads.md): Deployment, Service, Ingress, ConfigMap and Secret, RBAC (both patterns), HPA, PDB, NetworkPolicy, Jobs and CronJobs, quotas, environment overlays, anti-patterns and checklist.
- [references/charts.md](references/charts.md): chart layout, Chart.yaml, `_helpers.tpl`, values design, conditional templates, dependencies, tests, review and security tables.
- [references/debugging.md](references/debugging.md): pod state branches, kubectl cheatsheet, diagnosis report format.
- [references/operators.md](references/operators.md): operator pattern, CRD design, reconcile loop rules, framework choice, capability levels.
- `scripts/chart_analyzer.py`, `scripts/values_validator.py`: chart structure, templates, labels, security baseline and values hygiene; `--fail-on`, `--demo`.
- `scripts/crd_validator.py`, `scripts/reconcile_lint.py`, `scripts/operator_capability_audit.py`: CRD rules, reconcile anti-patterns, maturity level L1-L5.
- `assets/crd_template.yaml`, `assets/reconcile_skeleton.go`: starting points that pass the linters.
