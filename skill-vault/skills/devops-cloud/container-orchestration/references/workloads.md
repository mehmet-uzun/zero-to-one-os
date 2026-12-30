# Workload manifests

Copy-ready templates referenced from `SKILL.md`. Replace `acme-app`, `acme` and the placeholders; keep the comments that explain non-obvious values.

## Deployment (production template)

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: acme-app
  namespace: acme
  labels:
    app.kubernetes.io/name: acme-app
    app.kubernetes.io/instance: acme-app
    app.kubernetes.io/version: "1.4.2"
    app.kubernetes.io/component: api
    app.kubernetes.io/part-of: acme
spec:
  replicas: 2                      # >= 2 for availability; omit when an HPA owns the count
  revisionHistoryLimit: 5
  selector:
    matchLabels:                   # immutable: name + instance only
      app.kubernetes.io/name: acme-app
      app.kubernetes.io/instance: acme-app
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0            # never drop below the desired count during a rollout
  template:
    metadata:
      labels:
        app.kubernetes.io/name: acme-app
        app.kubernetes.io/instance: acme-app
        app.kubernetes.io/version: "1.4.2"
    spec:
      serviceAccountName: acme-app
      automountServiceAccountToken: false     # the app does not call the Kubernetes API
      terminationGracePeriodSeconds: 30       # longer than the app's drain time
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
        runAsGroup: 10001
        fsGroup: 10001
        seccompProfile:
          type: RuntimeDefault
      topologySpreadConstraints:
        - maxSkew: 1
          topologyKey: topology.kubernetes.io/zone
          whenUnsatisfiable: ScheduleAnyway
          labelSelector:
            matchLabels:
              app.kubernetes.io/name: acme-app
      containers:
        - name: app
          image: registry.example.com/acme/app:1.4.2   # pinned; a digest is stronger
          imagePullPolicy: IfNotPresent
          ports:
            - name: http
              containerPort: 8080
              protocol: TCP
          resources:
            requests: {cpu: 200m, memory: 256Mi}
            limits: {cpu: "1", memory: 512Mi}
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: [ALL]
          startupProbe:                # 30 x 5 s = 150 s budget to start
            httpGet: {path: /health, port: http}
            periodSeconds: 5
            failureThreshold: 30
          livenessProbe:               # process health only, no dependency checks
            httpGet: {path: /health, port: http}
            periodSeconds: 30
            failureThreshold: 3        # 90 s of failure before a restart
          readinessProbe:              # may check dependencies
            httpGet: {path: /ready, port: http}
            periodSeconds: 10
            failureThreshold: 2
          lifecycle:
            preStop:                   # give endpoints and load balancers time to deregister
              exec: {command: ["sleep", "5"]}   # needs a sleep binary; newer clusters support preStop: {sleep: {seconds: 5}}
          envFrom:
            - configMapRef: {name: acme-app-config}
          env:
            - name: DB_PASSWORD
              valueFrom:
                secretKeyRef: {name: acme-app-secrets, key: db-password}
          volumeMounts:
            - {name: tmp, mountPath: /tmp}
      volumes:
        - name: tmp
          emptyDir: {}
```

Probe anti-pattern: a liveness probe with `initialDelaySeconds: 60` instead of a `startupProbe` is an arbitrary race.

## Service and Ingress

```yaml
apiVersion: v1
kind: Service
metadata:
  name: acme-app
  namespace: acme
spec:
  type: ClusterIP                # LoadBalancer only for direct external L4 traffic
  selector:
    app.kubernetes.io/name: acme-app
    app.kubernetes.io/instance: acme-app
  ports:
    - name: http
      port: 80
      targetPort: http
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: acme-app
  namespace: acme
  annotations:
    cert-manager.io/cluster-issuer: "<issuer-name>"     # placeholder: your certificate issuer
spec:
  ingressClassName: <ingress-class>
  tls:
    - hosts: [app.example.com]
      secretName: acme-app-tls
  rules:
    - host: app.example.com      # placeholder host
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: acme-app
                port: {name: http}
```

Headless Service for a StatefulSet: `clusterIP: None`, giving each pod a stable DNS name.

## ConfigMap and Secret

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: acme-app-config
  namespace: acme
data:
  LOG_LEVEL: "info"
  APP_ENV: "production"
  app.yaml: |
    server:
      port: 8080
      timeout: 30s
---
apiVersion: v1
kind: Secret
metadata:
  name: acme-app-secrets
  namespace: acme
type: Opaque
stringData:
  db-password: "<set from your secret store; never commit a real value>"
```

Mount a ConfigMap key as a file:

```yaml
volumes:
  - name: config
    configMap:
      name: acme-app-config
      items: [{key: app.yaml, path: app.yaml}]
volumeMounts:
  - {name: config, mountPath: /etc/app, readOnly: true}
```

Production secrets come from an external secret operator, sealed or SOPS-encrypted manifests, or the platform's secret store. Enable encryption at rest for Secrets in the cluster; plain Secret objects are only base64-encoded.

## RBAC

Pattern A, the app does not call the Kubernetes API (most apps):

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: acme-app
  namespace: acme
automountServiceAccountToken: false
```

Pattern B, the app watches or reads cluster objects (controllers, config watchers):

```yaml
apiVersion: v1
kind: ServiceAccount
metadata: {name: acme-app, namespace: acme}
automountServiceAccountToken: true
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata: {name: acme-app, namespace: acme}
rules:
  - apiGroups: [""]
    resources: ["configmaps"]
    verbs: ["get", "list", "watch"]
  - apiGroups: [""]
    resources: ["secrets"]
    resourceNames: ["acme-app-secrets"]     # one named secret, read-only
    verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata: {name: acme-app, namespace: acme}
subjects:
  - kind: ServiceAccount
    name: acme-app
    namespace: acme
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: acme-app
```

Check effective permissions: `kubectl auth can-i --list --as=system:serviceaccount:acme:acme-app -n acme`.

## HPA and PDB

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata: {name: acme-app, namespace: acme}
spec:
  scaleTargetRef: {apiVersion: apps/v1, kind: Deployment, name: acme-app}
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource: {name: cpu, target: {type: Utilization, averageUtilization: 70}}
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300      # avoid flapping
---
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata: {name: acme-app, namespace: acme}
spec:
  maxUnavailable: 1
  selector:
    matchLabels:
      app.kubernetes.io/name: acme-app
      app.kubernetes.io/instance: acme-app
```

Utilization is computed as usage divided by the container request; without requests the HPA reports `<unknown>`.

## NetworkPolicy

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: default-deny-ingress, namespace: acme}
spec:
  podSelector: {}
  policyTypes: [Ingress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: acme-app-allow, namespace: acme}
spec:
  podSelector:
    matchLabels: {app.kubernetes.io/name: acme-app}
  policyTypes: [Ingress, Egress]
  ingress:
    - from:
        - namespaceSelector:
            matchLabels: {kubernetes.io/metadata.name: <ingress-controller-namespace>}
      ports: [{port: 8080, protocol: TCP}]
  egress:
    - to:
        - podSelector:
            matchLabels: {app.kubernetes.io/name: postgres}
      ports: [{port: 5432, protocol: TCP}]
    - to:                                      # DNS
        - namespaceSelector: {}
          podSelector:
            matchLabels: {k8s-app: kube-dns}
      ports: [{port: 53, protocol: UDP}, {port: 53, protocol: TCP}]
```

Test the allowed and the denied path after applying, for example `kubectl exec` into a pod and connect to an allowed and a non-allowed port.

## Jobs and CronJobs

```yaml
apiVersion: batch/v1
kind: Job
metadata: {name: acme-migrate, namespace: acme}
spec:
  backoffLimit: 3
  activeDeadlineSeconds: 900
  ttlSecondsAfterFinished: 3600
  template:
    spec:
      restartPolicy: OnFailure           # never Always for Jobs
      containers:
        - name: migrate
          image: registry.example.com/acme/app:1.4.2
          command: ["./app", "migrate"]
          resources:
            requests: {cpu: 100m, memory: 256Mi}
            limits: {memory: 256Mi}
---
apiVersion: batch/v1
kind: CronJob
metadata: {name: acme-cleanup, namespace: acme}
spec:
  schedule: "0 2 * * *"
  timeZone: "Etc/UTC"
  concurrencyPolicy: Forbid
  startingDeadlineSeconds: 600
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 1
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
            - name: cleanup
              image: registry.example.com/acme/cleanup:1.0.0
              resources:
                requests: {cpu: 50m, memory: 64Mi}
                limits: {memory: 128Mi}
```

## Namespace guardrails

```yaml
apiVersion: v1
kind: ResourceQuota
metadata: {name: acme-quota, namespace: acme}
spec:
  hard:
    requests.cpu: "4"
    requests.memory: 4Gi
    limits.cpu: "8"
    limits.memory: 8Gi
    pods: "20"
---
apiVersion: v1
kind: LimitRange
metadata: {name: acme-defaults, namespace: acme}
spec:
  limits:
    - type: Container
      defaultRequest: {cpu: 100m, memory: 128Mi}
      default: {cpu: 500m, memory: 256Mi}
```

Pod Security admission per namespace: label `pod-security.kubernetes.io/enforce: restricted` for production, `baseline` where restricted is not yet possible.

## Environment overlays

```
k8s/
├── base/
│   ├── kustomization.yaml      # resources: deployment.yaml, service.yaml, ...
│   ├── deployment.yaml
│   └── service.yaml
└── overlays/
    ├── dev/kustomization.yaml
    ├── staging/kustomization.yaml
    └── prod/
        ├── kustomization.yaml
        └── resources-patch.yaml
```

```yaml
# overlays/prod/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: acme
resources: [../../base]
images:
  - name: registry.example.com/acme/app
    newTag: "1.4.2"
replicas:
  - name: acme-app
    count: 3
patches:
  - path: resources-patch.yaml
configMapGenerator:
  - name: acme-app-config
    behavior: merge
    literals: [LOG_LEVEL=info, APP_ENV=production]
```

```bash
kubectl kustomize overlays/prod            # render
kubectl diff -k overlays/prod              # compare with the cluster
```

Dev overlays usually lower replicas and resources and disable HPA and PDB; production overlays pin the image and raise limits. Never copy whole manifests per environment.

## Anti-patterns

| Anti-pattern | Why | Instead |
|---|---|---|
| `image: app:latest` | Non-deterministic rollouts | Semver tag or digest |
| `securityContext: {}` | Runs as root by default in many images | Restricted context above |
| No `resources` | Noisy neighbors, OOM evictions, HPA blind | Requests and limits |
| Plaintext password in a ConfigMap | ConfigMaps are not secret | Secret from an external store |
| App bound to `cluster-admin` | Full cluster takeover on compromise | Namespaced Role |
| PDB `minAvailable: 0` | Protects nothing | `maxUnavailable: 1` |
| Job `restartPolicy: Always` | Rejected or loops | `OnFailure` or `Never` |

## Checklist

Security: non-root with numeric UID; read-only root filesystem with emptyDir; no privilege escalation; all capabilities dropped; dedicated ServiceAccount; token automount off unless needed; least-privilege Role; secrets from an external store.

Reliability: startup, liveness and readiness probes; requests and limits on every container; at least 2 replicas in production; PDB for critical services; `maxUnavailable: 0` rolling update; HPA for variable load; topology spread.

Observability: `/health` and `/ready` endpoints; structured JSON logs without personal data; `app.kubernetes.io/*` labels plus environment.
