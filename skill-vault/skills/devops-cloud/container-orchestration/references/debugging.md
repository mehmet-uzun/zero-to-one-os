# Pod diagnosis

Referenced from `SKILL.md` step 8. Read-only commands first; anything that changes the cluster (restart, scale, delete, edit, rollback) needs explicit approval.

## Order

1. `kubectl get pod <pod> -n <ns> -o wide`: state, restarts, node.
2. `kubectl describe pod <pod> -n <ns>`: **events first**; they name the cause most of the time (scheduling, pulls, probes, OOM).
3. `kubectl logs <pod> -n <ns> --previous` for a crashed container (current logs of a restarted container are often empty); `-c <container>` for multi-container pods, including init containers.
4. Branch by state (table below).
5. Check configuration: ConfigMaps and Secrets exist and are mounted, env vars set, ServiceAccount permissions.
6. If several pods on the same node fail, inspect the node: `kubectl describe node <node>` (pressure conditions, taints, allocatable).

## Branches

| State | Typical causes | Look at | Typical fix |
|---|---|---|---|
| Pending | Insufficient CPU or memory, no node matches selector, affinity or taint, PVC not bound, quota exceeded | Events (`FailedScheduling` text), `kubectl describe node`, `kubectl get pvc`, `kubectl describe resourcequota` | Lower requests, add capacity, fix selector or toleration, fix storage class |
| ContainerCreating (stuck) | Volume mount failure, Secret or ConfigMap missing, CNI problem | Events (`FailedMount`) | Create the referenced object, fix the volume |
| ImagePullBackOff / ErrImagePull | Wrong name or tag, private registry without pull secret, rate limit, architecture mismatch | Events (exact pull error) | Fix the reference, add `imagePullSecrets`, multi-arch image |
| CrashLoopBackOff | App exits at start: missing env, bad config, failed migration, wrong command, permission on read-only FS | `logs --previous`, exit code in `describe` (`Last State`) | Fix config or command; add emptyDir for writable paths |
| OOMKilled (exit 137) | Memory limit below real usage, or a leak | `describe` Last State, `kubectl top pod`, usage trend | Raise the limit from measured peak, fix the leak, tune runtime heap |
| Running, not Ready | Readiness probe failing: wrong path or port, dependency down, slow warm-up | Events (`Readiness probe failed`), `kubectl exec ... wget -qO- localhost:<port>/ready` | Fix probe, add startupProbe, fix dependency |
| Restarts while Running | Liveness probe too strict, or checking dependencies | Events (`Liveness probe failed`, `Killing`) | Relax thresholds; liveness checks only the process |
| Evicted | Node pressure (memory, disk, PIDs) | `describe pod` reason, node conditions | Requests closer to usage, ephemeral storage limits, log rotation |
| Terminating forever | Finalizer not removed, node unreachable | `kubectl get pod -o jsonpath='{.metadata.finalizers}'` | Fix the controller owning the finalizer; force deletion only with approval |

Exit codes: 0 normal exit (wrong for a long-running server: check the command), 1 app error, 126/127 command not executable or not found, 137 SIGKILL (OOM or failed liveness), 143 SIGTERM.

## Cheatsheet

```bash
kubectl get pods -n <ns> -o wide
kubectl get events -n <ns> --sort-by=.lastTimestamp | tail -30
kubectl describe pod <pod> -n <ns> | sed -n '/Last State/,/Ready/p'
kubectl logs <pod> -n <ns> --previous --tail=100
kubectl logs deploy/<name> -n <ns> --all-containers --since=15m
kubectl top pod -n <ns> --containers ; kubectl top node
kubectl exec -it <pod> -n <ns> -- sh                                   # if the image has a shell
kubectl debug -it <pod> -n <ns> --image=busybox:1.36 --target=<container>  # ephemeral debug container for shell-less images
kubectl exec <pod> -n <ns> -- nslookup <service>                       # DNS
kubectl port-forward svc/<name> 8080:80 -n <ns>                        # local access for testing
kubectl auth can-i get configmaps --as=system:serviceaccount:<ns>:<sa> -n <ns>
kubectl rollout history deployment/<name> -n <ns>
kubectl get endpointslices -n <ns> -l kubernetes.io/service-name=<svc>  # are Ready pods behind the Service?
```

Cluster-changing commands, only with approval: `kubectl rollout undo`, `kubectl rollout restart`, `kubectl scale`, `kubectl delete pod`, `kubectl edit`.

## Report

```
Pod: <name> in <namespace>    Node: <node>
Status: <phase/reason>    Restarts: <n>    Last exit: <code> (<reason>)

Diagnosis
  Root cause: <one sentence>
  Evidence: <exact event or log line>

Fix
  1. <change, as a manifest diff when possible>
  2. Verify: <command and the expected result>
```

Never report a root cause without an evidence line. If the evidence is ambiguous, list the two most likely causes and the command that distinguishes them.
