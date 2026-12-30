#!/usr/bin/env python3
"""Static analyzer for a chart directory (Python 3.8+, standard library only).

Checks chart structure, Chart.yaml metadata, template anti-patterns (hardcoded
image, replicas, names, ports), standard labels, immutable selector labels,
probes, resources and a security baseline (pod/container securityContext,
privilege, host namespaces, RBAC wildcards, NetworkPolicy, secrets in values).
Values-driven settings count: a key present only in values.yaml is accepted.

Usage:
  python3 chart_analyzer.py path/to/chart
  python3 chart_analyzer.py path/to/chart --output json
  python3 chart_analyzer.py path/to/chart --security --fail-on high     # CI gate
  python3 chart_analyzer.py --demo

Run it next to `helm lint` and `helm template`, not instead of them: it reads
files as text and does not render templates.
Exit codes: 0 = ok, 1 = finding at or above --fail-on, 2 = usage error.
"""

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

SEVERITIES = ["critical", "high", "medium", "low"]
RANK = {s: i for i, s in enumerate(SEVERITIES)}
DEDUCT = {"critical": 25, "high": 15, "medium": 5, "low": 2}

REQUIRED_FILES = [
    ("ST001", "Chart.yaml", "critical", "Missing Chart.yaml: not a chart"),
    ("ST002", "values.yaml", "high", "Missing values.yaml: no configurable defaults"),
    ("ST003", "templates/_helpers.tpl", "high", "Missing templates/_helpers.tpl: no shared name and label helpers"),
    ("ST004", "templates/NOTES.txt", "medium", "Missing templates/NOTES.txt: no post-install instructions"),
    ("ST005", ".helmignore", "low", "Missing .helmignore: VCS and CI files may be packaged"),
]
CHART_FIELDS = [
    ("CY001", "apiVersion", "critical"), ("CY002", "name", "critical"), ("CY003", "version", "critical"),
    ("CY004", "description", "medium"), ("CY005", "appVersion", "medium"), ("CY006", "type", "low"),
]
TEMPLATE_RULES = [
    ("TP001", "high", r'^\s*image:\s*["\']?[a-z0-9][\w./-]*:[\w.-]+["\']?\s*$',
     "Hardcoded image reference in a template",
     'image: "{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}"'),
    ("TP002", "high", r'^\s*replicas:\s*\d+\s*$', "Hardcoded replica count", "replicas: {{ .Values.replicaCount }}"),
    ("TP003", "medium", r'^\s*(?:port|containerPort|targetPort):\s*\d+\s*$', "Hardcoded port number",
     "Use .Values.service.port or a named port"),
    ("TP004", "high", r'^  name:\s*[a-z][a-z0-9-]*\s*$', "Hardcoded metadata.name",
     'name: {{ include "<chart>.fullname" . }}'),
    ("TP005", "high", r'^\s*namespace:\s*[a-z][a-z0-9-]*\s*$', "Hardcoded namespace",
     "Omit it (Helm sets the release namespace) or use {{ .Release.Namespace }}"),
    ("TP006", "medium", r'^\s*nodePort:\s*\d+', "Hardcoded nodePort", "Make it optional in values or avoid NodePort"),
]
LABELS = ["app.kubernetes.io/name", "app.kubernetes.io/instance", "app.kubernetes.io/version",
          "app.kubernetes.io/managed-by", "helm.sh/chart"]

DEMO_FILES = {
    "Chart.yaml": "apiVersion: v2\nname: demo-app\nversion: 0.1.0\n",
    "values.yaml": "replicaCount: 1\nimage:\n  repository: nginx\n  tag: latest\n  pullPolicy: Always\n"
                   "database:\n  password: demo-not-a-real-password\n",
    "templates/deployment.yaml": "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: demo-app\nspec:\n"
                                 "  replicas: 3\n  template:\n    spec:\n      containers:\n        - name: demo-app\n"
                                 "          image: nginx:1.25\n          ports:\n            - containerPort: 80\n",
}


def simple_kv(text):
    out = {}
    for line in text.splitlines():
        if line and not line.startswith((" ", "\t", "#", "-")) and ":" in line:
            k, _, v = line.partition(":")
            v = v.split(" #")[0].strip().strip("'\"")
            if v:
                out[k.strip()] = v
    return out


def F(fid, sev, msg, fix, file="", line=""):
    return {"id": fid, "severity": sev, "message": msg, "fix": fix, "file": file, "line": line}


def analyze(chart):
    out = []
    for fid, rel, sev, msg in REQUIRED_FILES:
        if not (chart / rel).exists():
            out.append(F(fid, sev, msg, f"Create {rel}", rel))
    meta = {}
    cy = chart / "Chart.yaml"
    if cy.exists():
        meta = simple_kv(cy.read_text(encoding="utf-8", errors="replace"))
        for fid, field, sev in CHART_FIELDS:
            if field not in meta:
                out.append(F(fid, sev, f"Chart.yaml has no {field}", f"Add '{field}:'", "Chart.yaml"))
        if meta.get("apiVersion") == "v1":
            out.append(F("CY007", "medium", "apiVersion v1 is the legacy chart format", "Use apiVersion: v2", "Chart.yaml"))
        if meta.get("version") and not re.match(r"^\d+\.\d+\.\d+", meta["version"]):
            out.append(F("CY008", "high", f"Chart version '{meta['version']}' is not SemVer", "Use MAJOR.MINOR.PATCH", "Chart.yaml"))
        if meta.get("name") and meta["name"] != chart.resolve().name:
            out.append(F("CY009", "low", f"Chart name '{meta['name']}' differs from directory '{chart.resolve().name}'",
                         "Keep the directory name equal to the chart name", "Chart.yaml"))

    tdir = chart / "templates"
    files = sorted(p for p in tdir.rglob("*") if p.suffix in (".yaml", ".yml", ".tpl")) if tdir.exists() else []
    texts = {p: p.read_text(encoding="utf-8", errors="replace") for p in files}
    alltpl = "\n".join(texts.values())
    values_path = chart / "values.yaml"
    values = values_path.read_text(encoding="utf-8", errors="replace") if values_path.exists() else ""
    both = alltpl + "\n" + values

    for p, text in texts.items():
        rel = str(p.relative_to(chart))
        for fid, sev, pat, msg, fix in TEMPLATE_RULES:
            if fid == "TP001" and "/tests/" in "/" + rel.replace("\\", "/"):
                continue  # test hooks conventionally pin a tiny client image
            for m in re.finditer(pat, text, re.MULTILINE):
                line = m.group(0).strip()
                if "{{" not in line:
                    out.append(F(fid, sev, msg, fix, rel, line[:80]))

    helpers = texts.get(tdir / "_helpers.tpl", "")
    if files:
        for label in LABELS:
            if label not in alltpl:
                out.append(F("LB001", "high", f"Standard label '{label}' not found", "Add it to the labels helper", "templates/_helpers.tpl"))
        sel = re.search(r'define\s+"[^"]*selectorLabels"\s*-?}}(.*?){{-?\s*end', helpers, re.DOTALL)
        if sel and re.search(r"app\.kubernetes\.io/version|helm\.sh/chart", sel.group(1)):
            out.append(F("LB002", "high", "Selector labels include version or chart label; selectors are immutable and upgrades will fail",
                         "Keep only name and instance in selectorLabels", "templates/_helpers.tpl"))
    workloads = re.search(r"kind:\s*(Deployment|StatefulSet|DaemonSet)\b", alltpl)
    if files and "resources" not in alltpl:
        out.append(F("TP007", "critical", "No resources block in any template", "Render .Values.resources into every container", "templates/"))
    if workloads and "livenessProbe" not in both and "readinessProbe" not in both:
        out.append(F("TP008", "high", "No liveness or readiness probes", "Add probes configurable from values", "templates/"))
    if workloads and "PodDisruptionBudget" not in alltpl:
        out.append(F("TP009", "low", "No PodDisruptionBudget template", "Add an optional pdb.yaml (pdb.enabled)", "templates/"))

    # security baseline (templates + values, since many charts render securityContext from values)
    if files:
        if "securityContext" not in alltpl:
            out.append(F("SC001", "critical", "No securityContext in templates: pods run with runtime defaults (often root)",
                         "Render podSecurityContext and securityContext from values", "templates/"))
        if re.search(r"privileged:\s*true", both):
            out.append(F("SC002", "critical", "privileged: true", "Remove; add single capabilities only if required", "templates/"))
        if "runAsNonRoot" not in both:
            out.append(F("SC003", "high", "runAsNonRoot not set", "Set runAsNonRoot: true and a numeric runAsUser", "values.yaml"))
        if "readOnlyRootFilesystem" not in both:
            out.append(F("SC004", "high", "readOnlyRootFilesystem not set", "Set it true and mount emptyDir for writable paths", "values.yaml"))
        if re.search(r"allowPrivilegeEscalation:\s*true", both):
            out.append(F("SC005", "high", "allowPrivilegeEscalation: true", "Set allowPrivilegeEscalation: false", "values.yaml"))
        elif "allowPrivilegeEscalation" not in both:
            out.append(F("SC005", "medium", "allowPrivilegeEscalation not set", "Set allowPrivilegeEscalation: false", "values.yaml"))
        if not re.search(r"drop:\s*(\[\s*\"?ALL|\n\s*-\s*\"?ALL)", both):
            out.append(F("SC006", "high", "Capabilities not dropped", "capabilities: {drop: [ALL]}", "values.yaml"))
        if "seccompProfile" not in both:
            out.append(F("SC007", "medium", "No seccompProfile", "seccompProfile: {type: RuntimeDefault}", "values.yaml"))
        if "automountServiceAccountToken" not in both and "automount:" not in values:
            out.append(F("SC008", "medium", "Service account token automount not disabled",
                         "Set automountServiceAccountToken: false unless the pod calls the API", "templates/"))
        if "NetworkPolicy" not in alltpl:
            out.append(F("SC009", "medium", "No NetworkPolicy template", "Add default-deny ingress plus explicit allows", "templates/"))
        if re.search(r"hostNetwork:\s*true", both):
            out.append(F("SC010", "high", "hostNetwork: true", "Remove unless this is a node agent", "templates/"))
        if re.search(r"host(PID|IPC):\s*true", both):
            out.append(F("SC011", "critical", "hostPID or hostIPC enabled", "Remove; never needed by application charts", "templates/"))
        if re.search(r"(verbs|resources|apiGroups):\s*\[\s*[\"']\*[\"']\s*\]|^\s*-\s*[\"']\*[\"']\s*$", alltpl, re.MULTILINE):
            out.append(F("SC012", "critical", "Wildcard in RBAC rules", "List exact apiGroups, resources and verbs", "templates/"))
        if re.search(r"kind:\s*ClusterRole(Binding)?\b", alltpl):
            out.append(F("SC013", "medium", "ClusterRole or ClusterRoleBinding in chart", "Prefer namespaced Role unless cluster scope is required", "templates/"))
        if re.search(r"name:\s*cluster-admin\b", alltpl):
            out.append(F("SC014", "critical", "Binding to cluster-admin", "Grant a dedicated least-privilege Role", "templates/"))
    for m in re.finditer(r"^(\s*[\w.-]*(?:password|secret|token|apiKey|api_key|privateKey)\w*\s*:\s*)(\S.*)$",
                         values, re.MULTILINE | re.IGNORECASE):
        val = m.group(2).split(" #")[0].strip().strip("'\"")
        if val and val not in ("null", "~", "{}", "[]", "changeme", "CHANGEME", "TODO") and "{{" not in val \
                and not val.startswith(("${", "<")) and not m.group(1).strip().lower().startswith(("existing", "secretname", "secretref")):
            out.append(F("SC015", "critical", "Default secret value in values.yaml", "Leave empty and reference an existing Secret or external secret store",
                         "values.yaml", m.group(0).strip()[:60]))

    uniq, seen = [], set()
    for f in out:
        key = (f["id"], f["file"], f["line"])
        if key not in seen:
            seen.add(key)
            uniq.append(f)
    uniq.sort(key=lambda f: RANK[f["severity"]])
    return meta, uniq


def report(chart, meta, findings, fmt):
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES}
    score = max(0, 100 - sum(DEDUCT[f["severity"]] for f in findings))
    result = {"score": score, "chart": meta.get("name", chart.name), "version": meta.get("version", "unknown"),
              "appVersion": meta.get("appVersion", "unknown"), "finding_counts": counts, "findings": findings}
    if fmt == "json":
        print(json.dumps(result, indent=2))
        return
    print(f"Chart analysis: {result['chart']} {result['version']} (app {result['appVersion']})")
    print(f"  score {score}/100 | findings: " + " | ".join(f"{counts[s]} {s}" for s in SEVERITIES))
    for f in findings:
        loc = f["file"] + (f": {f['line']}" if f["line"] else "")
        print(f"\n  [{f['id']}] {f['severity'].upper()} {loc}\n    {f['message']}\n    fix: {f['fix']}")
    if not findings:
        print("  no findings")


def main():
    ap = argparse.ArgumentParser(description="Chart static analyzer (stdlib only, no rendering, no network).")
    ap.add_argument("chartdir", nargs="?")
    ap.add_argument("--output", "-o", choices=["text", "json"], default="text")
    ap.add_argument("--security", action="store_true", help="Only security (SC*) findings and critical/high items")
    ap.add_argument("--fail-on", choices=["none"] + SEVERITIES, default="none")
    ap.add_argument("--demo", action="store_true", help="Analyze a built-in sample chart")
    args = ap.parse_args()

    def run(chart):
        meta, findings = analyze(chart)
        if args.security:
            findings = [f for f in findings if f["id"].startswith("SC") or RANK[f["severity"]] <= RANK["high"]]
        report(chart, meta, findings, args.output)
        return 1 if args.fail_on != "none" and any(RANK[f["severity"]] <= RANK[args.fail_on] for f in findings) else 0

    if args.demo:
        with tempfile.TemporaryDirectory() as tmp:
            chart = Path(tmp) / "demo-app"
            for rel, text in DEMO_FILES.items():
                (chart / rel).parent.mkdir(parents=True, exist_ok=True)
                (chart / rel).write_text(text, encoding="utf-8")
            return run(chart)
    if not args.chartdir:
        ap.print_usage(sys.stderr)
        return 2
    chart = Path(args.chartdir)
    if not chart.is_dir():
        print(f"error: not a directory: {chart}", file=sys.stderr)
        return 2
    return run(chart)


if __name__ == "__main__":
    sys.exit(main())
