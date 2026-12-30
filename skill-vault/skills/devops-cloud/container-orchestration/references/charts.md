# Charts

Referenced from `SKILL.md` step 6. Build charts that install with zero overrides, keep cluster-specific values out of defaults, and render secure pods by default.

## When a chart is worth it

Package as a chart when the app ships to several environments or clusters, is installed by other teams, or has optional components (ingress, autoscaling, a bundled database for dev). A single internal service with three environments is often simpler with kustomize overlays.

## Layout

```
acme-app/
├── Chart.yaml
├── values.yaml              # working defaults for development
├── values.schema.json       # optional: JSON Schema, makes bad overrides fail at install
├── .helmignore
├── templates/
│   ├── _helpers.tpl
│   ├── deployment.yaml
│   ├── service.yaml
│   ├── ingress.yaml          # if .Values.ingress.enabled
│   ├── serviceaccount.yaml
│   ├── hpa.yaml              # if .Values.autoscaling.enabled
│   ├── pdb.yaml              # if .Values.pdb.enabled
│   ├── networkpolicy.yaml    # if .Values.networkPolicy.enabled
│   ├── configmap.yaml
│   ├── NOTES.txt
│   └── tests/test-connection.yaml
└── charts/                   # managed by `helm dependency update`
```

Workload variants: web service (Deployment, Service, Ingress), worker (Deployment only), scheduled (CronJob plus ServiceAccount), stateful (StatefulSet, PVC, headless Service), library chart (`type: library`, helpers only, no rendered resources).

## Chart.yaml

```yaml
apiVersion: v2                 # charts for current Helm; v1 is the legacy format
name: acme-app                 # equals the directory name
description: Acme API service
type: application              # or library
version: 1.3.0                 # chart version (SemVer), bumped on every chart change
appVersion: "1.4.2"            # application version, default image tag
dependencies:
  - name: postgresql
    version: ~15.5.0           # patch-level float
    repository: https://charts.example.com/stable
    condition: postgresql.enabled
```

Run `helm dependency update` after changing dependencies and commit `Chart.lock`. Use `alias` for two instances of the same subchart. Subchart values go under the dependency name in the parent `values.yaml`.

## _helpers.tpl

```yaml
{{- define "acme-app.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{- define "acme-app.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{- define "acme-app.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{- define "acme-app.labels" -}}
helm.sh/chart: {{ include "acme-app.chart" . }}
{{ include "acme-app.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{- define "acme-app.selectorLabels" -}}
app.kubernetes.io/name: {{ include "acme-app.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{- define "acme-app.serviceAccountName" -}}
{{- if .Values.serviceAccount.create }}
{{- default (include "acme-app.fullname" .) .Values.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.serviceAccount.name }}
{{- end }}
{{- end }}
```

- Names are truncated to 63 characters (Kubernetes name limit).
- Selector labels are a subset of common labels and never include version or chart: selectors are immutable, and a changing selector breaks every upgrade.
- `nameOverride` replaces the chart-name part; `fullnameOverride` replaces the whole name.

## Deployment template

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "acme-app.fullname" . }}
  labels:
    {{- include "acme-app.labels" . | nindent 4 }}
spec:
  {{- if not .Values.autoscaling.enabled }}
  replicas: {{ .Values.replicaCount }}
  {{- end }}
  selector:
    matchLabels:
      {{- include "acme-app.selectorLabels" . | nindent 6 }}
  template:
    metadata:
      annotations:
        checksum/config: {{ include (print $.Template.BasePath "/configmap.yaml") . | sha256sum }}   # roll pods on config change
        {{- with .Values.podAnnotations }}
        {{- toYaml . | nindent 8 }}
        {{- end }}
      labels:
        {{- include "acme-app.labels" . | nindent 8 }}
    spec:
      serviceAccountName: {{ include "acme-app.serviceAccountName" . }}
      automountServiceAccountToken: {{ .Values.serviceAccount.automount }}
      securityContext:
        {{- toYaml .Values.podSecurityContext | nindent 8 }}
      containers:
        - name: {{ .Chart.Name }}
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}"
          imagePullPolicy: {{ .Values.image.pullPolicy }}
          securityContext:
            {{- toYaml .Values.securityContext | nindent 12 }}
          ports:
            - name: http
              containerPort: {{ .Values.containerPort }}
          livenessProbe:
            {{- toYaml .Values.livenessProbe | nindent 12 }}
          readinessProbe:
            {{- toYaml .Values.readinessProbe | nindent 12 }}
          resources:
            {{- toYaml .Values.resources | nindent 12 }}
          volumeMounts:
            - {name: tmp, mountPath: /tmp}
      volumes:
        - name: tmp
          emptyDir: {}
      {{- with .Values.nodeSelector }}
      nodeSelector:
        {{- toYaml . | nindent 8 }}
      {{- end }}
      {{- with .Values.affinity }}
      affinity:
        {{- toYaml . | nindent 8 }}
      {{- end }}
      {{- with .Values.tolerations }}
      tolerations:
        {{- toYaml . | nindent 8 }}
      {{- end }}
```

Optional resources wrap the whole file: `{{- if .Values.ingress.enabled -}} ... {{- end }}`; same for HPA (`autoscaling.enabled`), PDB (`pdb.enabled`) and NetworkPolicy.

## values.yaml design

Rules: every key documented (comment above it), working defaults (`helm install` with no overrides succeeds), camelCase keys, `enabled: true|false` for optional parts, at most three nesting levels, no cluster-specific defaults (registry, domain, storage class), no secrets, `{}` or `[]` rather than `""` for empty maps and lists, upstream naming (`image.repository`, `image.tag`, `image.pullPolicy`).

```yaml
# -- Pod replicas; ignored when autoscaling.enabled is true
replicaCount: 1
# -- Override the chart name part of resource names
nameOverride: ""
# -- Override the full resource name
fullnameOverride: ""

# -- Container image
image:
  # -- Image repository; override for a private registry
  repository: registry.example.com/acme/app
  # -- Image tag; empty means .Chart.AppVersion
  tag: ""
  # -- Pull policy; IfNotPresent with immutable tags
  pullPolicy: IfNotPresent

# -- Port the container listens on
containerPort: 8080

# -- ServiceAccount settings
serviceAccount:
  # -- Create a dedicated ServiceAccount
  create: true
  # -- Name; generated from fullname when empty
  name: ""
  # -- Mount the API token; true only if the app calls the Kubernetes API
  automount: false

# -- Extra pod annotations
podAnnotations: {}

# -- Pod security context (restricted profile)
podSecurityContext:
  runAsNonRoot: true
  runAsUser: 10001
  fsGroup: 10001
  seccompProfile:
    type: RuntimeDefault

# -- Container security context
securityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities:
    drop: [ALL]

# -- Service settings
service:
  # -- Service type
  type: ClusterIP
  # -- Service port
  port: 80

# -- Ingress settings
ingress:
  # -- Create an Ingress
  enabled: false
  # -- Ingress class name
  className: ""
  # -- Extra annotations (certificate issuer and so on)
  annotations: {}
  # -- Hosts and paths
  hosts:
    - host: chart-example.local
      paths:
        - path: /
          pathType: Prefix
  # -- TLS secrets and hosts
  tls: []

# -- Requests and limits
resources:
  requests: {cpu: 100m, memory: 128Mi}
  limits: {cpu: 500m, memory: 256Mi}

# -- Liveness probe (process health only)
livenessProbe:
  httpGet: {path: /health, port: http}
  periodSeconds: 20
# -- Readiness probe
readinessProbe:
  httpGet: {path: /ready, port: http}
  periodSeconds: 10

# -- Horizontal pod autoscaling
autoscaling:
  # -- Create an HPA
  enabled: false
  # -- Minimum replicas
  minReplicas: 2
  # -- Maximum replicas
  maxReplicas: 10
  # -- Target average CPU utilization (percent of request)
  targetCPUUtilizationPercentage: 70

# -- PodDisruptionBudget
pdb:
  # -- Create a PodDisruptionBudget
  enabled: false
  # -- Pods that may be unavailable during voluntary disruption
  maxUnavailable: 1

# -- NetworkPolicy
networkPolicy:
  # -- Create a NetworkPolicy that only admits the ingress controller
  enabled: false

# -- Node selector
nodeSelector: {}
# -- Tolerations
tolerations: []
# -- Affinity rules
affinity: {}
```

Secrets: leave values empty and reference an existing Secret (`existingSecret: ""`), or integrate an external secret operator. Never ship a default password.

Override order, lowest to highest: chart `values.yaml`, parent chart values (for subcharts), `-f` files left to right, `--set`. Production overrides go in `values-prod.yaml` and contain only differences.

Type safety with `values.schema.json`:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["image"],
  "properties": {
    "replicaCount": {"type": "integer", "minimum": 1},
    "image": {
      "type": "object",
      "required": ["repository"],
      "properties": {
        "repository": {"type": "string", "minLength": 1},
        "tag": {"type": "string"},
        "pullPolicy": {"enum": ["Always", "IfNotPresent", "Never"]}
      }
    },
    "service": {"type": "object", "properties": {"port": {"type": "integer", "minimum": 1, "maximum": 65535}}}
  }
}
```

## Tests and NOTES

```yaml
# templates/tests/test-connection.yaml
apiVersion: v1
kind: Pod
metadata:
  name: "{{ include "acme-app.fullname" . }}-test-connection"
  labels:
    {{- include "acme-app.labels" . | nindent 4 }}
  annotations:
    "helm.sh/hook": test
spec:
  restartPolicy: Never
  containers:
    - name: wget
      image: busybox:1.36
      command: ["wget", "-qO-"]
      args: ['{{ include "acme-app.fullname" . }}:{{ .Values.service.port }}/health']
```

`templates/NOTES.txt` prints how to reach the app for each service type (ingress host, NodePort lookup, LoadBalancer IP, or a `kubectl port-forward` command for ClusterIP).

## Validate

```bash
helm lint acme-app/ -f acme-app/values-prod.yaml
helm template rel acme-app/ --debug -f acme-app/values-prod.yaml > /tmp/rendered.yaml
kubectl apply --dry-run=server -f /tmp/rendered.yaml      # needs cluster access
python3 scripts/chart_analyzer.py acme-app --fail-on high
python3 scripts/values_validator.py acme-app/values.yaml --fail-on critical
helm test rel -n acme                                      # after an approved install
```

## Review tables

Structure:

| Check | Severity | Fix |
|---|---|---|
| Missing `_helpers.tpl` | High | Name and label helpers |
| Hardcoded values in templates | High | Move to `values.yaml` |
| Missing Chart.yaml fields | Medium | `description`, `appVersion`, `type` |
| No `NOTES.txt` | Medium | Post-install instructions |
| No `.helmignore` | Low | Exclude VCS and CI files |

Templates:

| Check | Severity | Fix |
|---|---|---|
| No resource requests or limits | Critical | `resources` from values |
| Missing standard labels | High | `app.kubernetes.io/*` via helpers |
| Hardcoded image tag | High | `repository` + `tag \| default .Chart.AppVersion` |
| Missing probes | High | Configurable liveness and readiness |
| No `imagePullPolicy` | Medium | Default `IfNotPresent` |
| No anti-affinity or topology spread | Medium | Preferred spread across nodes |
| Duplicated template code | Medium | Named templates |

Security:

| Check | Severity | Fix |
|---|---|---|
| No securityContext / running as root | Critical | `runAsNonRoot`, numeric `runAsUser` |
| Privileged container | Critical | Remove; add single capabilities |
| `hostPID` or `hostIPC` | Critical | Never in application charts |
| Wildcard RBAC | Critical | Exact resources and verbs |
| Secrets in `values.yaml` | Critical | Existing Secret or external store |
| Writable root filesystem | High | `readOnlyRootFilesystem` plus emptyDir |
| Capabilities retained | High | `drop: [ALL]` |
| `allowPrivilegeEscalation: true` | High | `false` |
| `hostNetwork: true` | High | Only for node agents |
| No seccomp profile | Medium | `RuntimeDefault` |
| Default ServiceAccount, token automounted | Medium | Dedicated SA, `automount: false` |
| ClusterRole where Role suffices | Medium | Namespaced Role |
| No NetworkPolicy | Medium | Default-deny plus allows |
| No PDB for HA workloads | Medium | `pdb.enabled` |

Report format:

```
CHART REVIEW: <chart> <version>
CRITICAL: <n>  HIGH: <n>  MEDIUM: <n>  LOW: <n>
<finding>: <file>:<line> -> <fix>
Gates: helm lint pass|fail, server dry-run pass|fail|not run, chart_analyzer --fail-on high pass|fail
```

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Template renders empty | Wrong value path or missing `if` | `helm template --debug` |
| Upgrade fails on selector change | Selector labels changed | Keep selectors stable; recreate only with a migration plan |
| Override ignored | Wrong nesting | Compare with `helm get values <rel> --all` |
| Subchart missing | Dependency not updated or condition false | `helm dependency update`, check `condition` |
| Name too long | Over 63 characters | `trunc 63` in helpers |
| RBAC denied | ServiceAccount or binding missing | `kubectl auth can-i --as=system:serviceaccount:<ns>:<sa>` |
