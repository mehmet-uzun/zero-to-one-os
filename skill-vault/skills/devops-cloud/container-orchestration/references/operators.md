# Operators and CRDs

Referenced from `SKILL.md` step 9. Most operator bugs are reconcile-loop bugs (missing finalizers, blocking calls, no requeue, status drift, RBAC over-grants), not Kubernetes bugs. The scripts in `scripts/` catch the recurring ones before they reach a cluster.

## Do you need an operator?

```
Stateless app?                                   -> Deployment + Service (+ ConfigMap). Done.
Need packaging and upgrades?                      -> Chart. Done.
Need stable identity, peers, ordered rollout?     -> StatefulSet.
Scheduled operational task?                       -> CronJob.  One-time migration? -> Job.
Need application-aware operations (backup, restore,
  version migration, failover, repair)?           -> Operator.
Must other teams provision instances through the
  Kubernetes API?                                 -> Operator.
```

When in doubt start with a chart, and move to an operator only when the chart cannot express the operational logic.

## Core principle: a loop, not a script

```
observe(actual) -> desired = read(spec) -> diff -> act idempotently -> update(status) -> requeue or done
```

Reconcile runs on every change of the custom resource, of an owned child, on periodic resync and on explicit requeue. It must converge from any starting state; never depend on event order or on "this is the first time".

| spec | status |
|---|---|
| Written by the user | Written by the controller |
| Intent | Observed reality |
| Triggers reconcile | Does not trigger reconcile when the status subresource is enabled |

The two classic loops: mutating spec from the controller (overwrites the user) and updating status without the subresource (each status write triggers another reconcile).

## CRD design

```yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: databases.data.example.com       # <plural>.<group>
spec:
  group: data.example.com                # owned domain, never a bare TLD
  names: {kind: Database, plural: databases, singular: database, listKind: DatabaseList, shortNames: [adb]}
  scope: Namespaced                      # Cluster only for cluster-wide resources
  versions:
    - name: v1alpha1
      served: true
      storage: true
      schema:
        openAPIV3Schema:
          type: object
          properties:
            spec:
              type: object
              required: [version]
              properties:
                version: {type: string, pattern: '^[0-9]+\.[0-9]+\.[0-9]+$', description: Engine version}
                replicas: {type: integer, minimum: 1, maximum: 9, default: 3, description: Instances}
            status:
              type: object
              properties:
                phase: {type: string, enum: [Pending, Running, Failed]}
                observedGeneration: {type: integer}
                conditions:
                  type: array
                  items:
                    type: object
                    required: [type, status, lastTransitionTime]
                    properties:
                      type: {type: string}
                      status: {type: string, enum: ["True", "False", "Unknown"]}
                      reason: {type: string}
                      message: {type: string}
                      lastTransitionTime: {type: string, format: date-time}
                      observedGeneration: {type: integer}
      subresources:
        status: {}                        # required
        scale: {specReplicasPath: .spec.replicas, statusReplicasPath: .status.readyReplicas}
      additionalPrinterColumns:
        - {name: Phase, type: string, jsonPath: .status.phase}
        - {name: Ready, type: string, jsonPath: '.status.conditions[?(@.type=="Ready")].status'}
        - {name: Age, type: date, jsonPath: .metadata.creationTimestamp}
```

Rules:

1. Status subresource always; it also lets RBAC separate spec writers from status writers.
2. `metav1.Condition` shape (`Ready`, `Reconciling`, `Degraded`, `Progressing`) set through `meta.SetStatusCondition`, never by editing the slice, so `lastTransitionTime` stays correct.
3. `status.observedGeneration = metadata.generation` so users can tell whether status reflects the latest spec.
4. Validation in the schema (`minimum`, `maximum`, `pattern`, `enum`, `required`, `default`, `minLength`; CEL `x-kubernetes-validations` for cross-field rules where supported). The controller validates only what needs external state.
5. No `x-kubernetes-preserve-unknown-fields: true` at the spec root; use it only on a single subtree that is truly free-form.
6. `description` on every property; `kubectl explain` shows it.
7. Printer columns: at least a status column and `Age`.
8. Namespaced by default. Cluster-scoped CRDs cannot be restricted per namespace and cannot be owned by namespaced parents.
9. No operator state in annotations; no status fields that duplicate spec; split a 50-field CRD into several (`Database`, `DatabaseBackup`, `DatabaseRestore`).

Versioning: `v1alpha1` (anything may change, document breaks), `v1beta1` (additive, deprecate fields), `v1` (additive only, never remove). Serving several versions with different shapes needs a conversion webhook; exactly one version has `storage: true`. Plan storage-version migration before removing an old version.

## Reconcile loop

Five-step shape (full Go skeleton: `assets/reconcile_skeleton.go`):

1. Fetch the resource; `NotFound` means it was deleted, return without error.
2. If `deletionTimestamp` is set: clean up external resources, remove the finalizer, return. Otherwise add the finalizer if missing.
3. Set a `Reconciling` condition.
4. Converge idempotently: `controllerutil.CreateOrUpdate` with `SetControllerReference` on every child, compare desired with actual, act only on differences.
5. Write status through `r.Status().Update` (or patch), even on error; partial progress is signal.

Error handling:

| Situation | Return |
|---|---|
| Permanent error (invalid spec) | `ctrl.Result{}, nil` plus a condition with reason and message |
| Transient error (API timeout, throttling) | `ctrl.Result{}, err` (requeued with exponential backoff by the work queue) |
| Retry after a known delay | `ctrl.Result{RequeueAfter: 30 * time.Second}, nil` |
| Done | `ctrl.Result{}, nil` |

Rules:

- Never block: no `time.Sleep`, no long HTTP calls without the reconcile `ctx`; use `RequeueAfter`. Keep a pass under about 30 s (2 min for heavy work); split longer work into phases or a Job.
- Read once, decide, act; read through the cached client and escape the cache only for a specific reason.
- Update status, not spec. The one legitimate object update is persisting a finalizer change.
- Watch owned resources (`Owns(...)`) so child changes re-reconcile the parent; set owner references so deletion cascades. External resources (cloud databases, buckets, DNS records) have no owner references: they need finalizers.
- Filter noise with predicates on the primary resource (`builder.WithPredicates(predicate.GenerationChangedPredicate{})`), not on every watch, or owned-child status changes stop triggering reconciles.
- Leader election when running more than one replica; otherwise two controllers fight over the same objects.
- No `os.Exit`, `log.Fatal` or `panic` in reconcile; return errors.
- Body over about 80 lines: extract `reconcileXxx` functions per phase.
- Structured logging from `log.FromContext(ctx)` with key-value fields.
- Webhooks: validating webhooks reject bad objects at admission; mutating webhooks only for defaults that the schema cannot express. Rotate webhook certificates automatically.

## Frameworks

```
Go   -> scaffolding and conventions: kubebuilder
     -> OLM / catalog distribution:  operator-sdk (Go)
     -> library only, full control:   controller-runtime
Python -> kopf
Java   -> java-operator-sdk
Other languages, simple parent -> children logic -> metacontroller (webhook hooks)
Existing chart or playbooks, fast start, less power -> operator-sdk Helm or Ansible operator
```

Selection checklist: team language, target distribution (plain clusters or OLM catalogs), number of CRDs, webhooks needed, then a one-week proof of concept measuring reconcile latency, status flow and dev loop before committing.

```bash
kubebuilder init --domain example.com --repo example.com/acme/database-operator
kubebuilder create api --group data --version v1alpha1 --kind Database
make manifests generate
make run                      # against a local kind cluster
```

## Capability levels

| Level | Name | Evidence |
|---|---|---|
| L1 | Basic install | CRD, controller, Deployment manifest |
| L2 | Seamless upgrades | Conversion strategy, PDB, leader election |
| L3 | Full lifecycle | Backup and restore, finalizers, status conditions |
| L4 | Deep insights | Metrics endpoint, alert rules |
| L5 | Auto pilot | Autoscaling, auto-tuning, anomaly handling |

Aim for L3 before others depend on the operator; advance one level at a time.

## Workflows

Bootstrap:

1. Pick group, version, kind; scaffold.
2. `python3 scripts/crd_validator.py --crd config/crd/bases --strict`; fix every finding before writing controller code.
3. Implement the simplest correct reconcile; `python3 scripts/reconcile_lint.py --controller internal/controller`.
4. Controller tests with envtest or a kind cluster: create, update, delete, external failure, controller restart mid-reconcile, and 100 reconciles of an unchanged object that cause no writes (idempotence).
5. `python3 scripts/operator_capability_audit.py --operator-dir . --min-level L1`; add conditions and aim for L2 in the same change set.

Audit an existing operator:

1. Run the three scripts.
2. FAIL blocks the release; WARN becomes a tracked issue.
3. Record the current capability level in the README.

## Anti-patterns

- `time.Sleep` in reconcile; use `RequeueAfter`.
- `r.Update` to set status; use `r.Status().Update` or a status patch.
- No leader election with two or more replicas.
- No finalizer for external resources (orphans on delete).
- CRD without the status subresource (infinite loop).
- Imperative reconcile ("if create do A, if update do B"); reconcile makes actual equal desired regardless of history.
- Wildcard RBAC for the controller; generate RBAC markers per resource and verb and review them.
