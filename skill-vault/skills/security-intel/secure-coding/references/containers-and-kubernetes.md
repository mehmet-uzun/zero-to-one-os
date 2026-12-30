# Containers and Kubernetes: secure defaults

Secure-by-default rules for Dockerfiles and Kubernetes manifests written while coding. For building, scanning and publishing images use the `container-images` skill; for cluster design and operations use `container-orchestration`; for reviewing an infrastructure change use the `infra-change-reviewer` agent.

## Container images

### Dockerfile checklist

- [ ] Multi-stage build: compilers, package managers and build tools stay in the builder stage.
- [ ] Minimal runtime base: distroless or scratch for static binaries, slim variants otherwise.
- [ ] Base image pinned by digest (`FROM image:tag@sha256:<digest>`), not a moving tag.
- [ ] Non-root `USER` with a fixed UID; files owned by that user only where it must write.
- [ ] `COPY`, not `ADD` (no remote URLs or archive auto-extraction).
- [ ] No secrets in `ENV`, `ARG` or copied files; use build secrets (`RUN --mount=type=secret`) when a build needs one.
- [ ] Package caches cleaned in the same layer that installs; only the libraries the runtime needs.
- [ ] No shell, package manager or setuid binaries in the final stage when the app does not need them (prefer a base without them over deleting them).
- [ ] `HEALTHCHECK` defined (or a probe in the orchestrator).
- [ ] `.dockerignore` excludes `.git`, local env files, keys and build output.

### Base image choice

| Base | Use case | Contains |
|---|---|---|
| scratch | static Go or Rust binaries | nothing |
| distroless static | static binaries needing CA certificates | CA certificates, tzdata |
| distroless base | dynamically linked binaries | glibc, libssl |
| alpine | general minimal images | musl, busybox (musl can break some Python wheels) |
| debian or ubuntu slim | ecosystems that need glibc and apt | apt, glibc |

### Example (Python, multi-stage, non-root)

```dockerfile
FROM python:3.12-slim-bookworm AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim-bookworm AS runtime
RUN groupadd -r app && useradd -r -g app -d /app -s /usr/sbin/nologin app
COPY --from=builder /install /usr/local
COPY --chown=app:app src/ /app/src/
USER app
WORKDIR /app
EXPOSE 8080
ENTRYPOINT ["python", "-m", "src.main"]
```

### Verification tests

Run against the built image (offline, local):

```bash
docker run --rm --entrypoint id <image>                         # expect a non-zero uid
docker run --rm --read-only --entrypoint sh <image> -c 'touch /probe'   # expect "Read-only file system" (only if a shell exists)
docker inspect --format '{{.Config.User}}' <image>              # expect the app user
docker history --no-trunc <image> | grep -iE 'secret|password|token'    # expect no hits
```
Optional scanners when installed: `hadolint Dockerfile` (lint), `trivy image --severity HIGH,CRITICAL <image>` (known CVEs and misconfigurations).

Standards behind the checklist: CIS Docker Benchmark image controls (create a user, trusted base images, no unnecessary packages, rebuild for patches, HEALTHCHECK, COPY instead of ADD, no secrets in Dockerfiles, verified packages), NIST SP 800-190 image hardening, OWASP Docker Security Cheat Sheet.

## Kubernetes workloads

### Pod and container security context

```yaml
# INSECURE
securityContext:
  privileged: true          # can escape to the node
resources: {}               # no limits

# SECURE
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    fsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
    - name: app
      image: registry.acme.example/app@sha256:<digest>
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        capabilities:
          drop: ["ALL"]
      resources:
        requests: { cpu: "250m", memory: "128Mi" }
        limits: { cpu: "500m", memory: "256Mi" }
      volumeMounts:
        - { name: tmp, mountPath: /tmp }
  volumes:
    - name: tmp
      emptyDir: { sizeLimit: 100Mi }
```
Also: `automountServiceAccountToken: false` unless the pod calls the API; no `hostNetwork`, `hostPID`, `hostPath` without a written reason.

### RBAC: least privilege

```yaml
# INSECURE: wildcard everything
rules:
  - apiGroups: ["*"]
    resources: ["*"]
    verbs: ["*"]
# SECURE: only what the workload reads
rules:
  - apiGroups: [""]
    resources: ["pods", "services"]
    verbs: ["get", "list"]
```
Prefer namespaced `Role` over `ClusterRole`; never bind `cluster-admin` to a workload service account.

### Secrets

- Never put credentials in `env.value`; reference a Secret (`valueFrom.secretKeyRef`) or mount it, or use an external secret store integration.
- A Secret is only base64-encoded: enable encryption at rest for Secrets in the API server, preferably with a KMS provider, and restrict `get`/`list` on Secrets in RBAC.
- Rotation and leak response: see the `secrets-management` skill.

### Admission policy

Restrict where images come from with a validating admission policy (CEL expression on `object.spec.containers`, matching your registry prefix), bound with `validationActions: [Deny]`. A registry prefix check is not signature verification: verifying image signatures needs a policy engine or admission controller that checks signatures against your keys.

### Network segmentation

Default-deny ingress and egress per namespace, then allow specific flows:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: { name: default-deny-all }
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: { name: allow-frontend-to-backend }
spec:
  podSelector: { matchLabels: { tier: backend } }
  policyTypes: ["Ingress"]
  ingress:
    - from: [{ podSelector: { matchLabels: { tier: frontend } } }]
      ports: [{ protocol: TCP, port: 8080 }]
```
Remember DNS egress when you default-deny egress.
