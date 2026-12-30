#!/usr/bin/env python3
"""Static analyzer for Dockerfiles (Python 3.8+, standard library only).

Reports stages, layer count, base images, size, cache and security anti-patterns
with line numbers. Does not build, pull or run anything and never uses the network.

Usage:
  python3 dockerfile_analyzer.py Dockerfile
  python3 dockerfile_analyzer.py Dockerfile --output json
  python3 dockerfile_analyzer.py Dockerfile --security --fail-on high   # CI gate
  python3 dockerfile_analyzer.py Dockerfile --context .                 # .dockerignore check
  python3 dockerfile_analyzer.py --demo

Exit codes: 0 = report written (and no finding at or above --fail-on),
1 = at least one finding at or above --fail-on, 2 = usage or input error.
"""

import argparse
import json
import re
import sys
from pathlib import Path

SEVERITIES = ["critical", "high", "medium", "low"]
RANK = {s: i for i, s in enumerate(SEVERITIES)}
DEDUCT = {"critical": 25, "high": 15, "medium": 5, "low": 2}
SECURITY_IDS = {"DF011", "DF012", "DF013", "DF016", "DF017", "DF021", "DF023"}

SECRET_NAME = re.compile(
    r"(PASSWORD|PASSWD|SECRET|TOKEN|API_?KEY|PRIVATE_?KEY|ACCESS_?KEY|CREDENTIALS?)",
    re.IGNORECASE,
)
DEP_INSTALL = re.compile(
    r"\b(npm\s+(ci|install|i)\b|yarn(\s+install)?\b|pnpm\s+install|pip3?\s+install|poetry\s+install|"
    r"uv\s+sync|go\s+mod\s+download|cargo\s+fetch|bundle\s+install|composer\s+install|"
    r"mvn\s+(-\S+\s+)*dependency:|gradle\s+(-\S+\s+)*dependencies|dotnet\s+restore)",
    re.IGNORECASE,
)
FULL_SDK_BASES = re.compile(
    r"^(?:docker\.io/)?(?:library/)?(python|node|golang|rust|openjdk|maven|gradle|ruby|php)$"
)

# Approximate compressed sizes in MB, for orientation only.
BASE_SIZES = [
    ("scratch", 0), ("distroless/static", 2), ("distroless/base", 20), ("distroless/cc", 25),
    ("alpine", 7), ("busybox", 2), ("debian-slim", 30), ("debian", 50), ("ubuntu", 30),
    ("python-alpine", 20), ("python-slim", 45), ("python", 360), ("node-alpine", 45),
    ("node-slim", 70), ("node", 380), ("golang-alpine", 90), ("golang", 300),
    ("rust-slim", 300), ("rust", 550), ("nginx-alpine", 20), ("nginx", 70),
]

DEMO = """FROM python:3.12
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
RUN apt-get update && apt-get install -y curl
ENV SECRET_KEY=demo-not-a-real-secret
EXPOSE 8000 5432 6379 9000
CMD python manage.py runserver 0.0.0.0:8000
"""


def parse(content):
    """Return instructions with line numbers; joins backslash continuations."""
    out, buf, start = [], "", None
    for no, line in enumerate(content.splitlines(), 1):
        s = line.strip()
        if not buf and (not s or s.startswith("#")):
            continue
        if buf and (not s or s.startswith("#")):
            continue  # blank and comment lines inside a continuation are skipped by the builder too
        if start is None:
            start = no
        if s.endswith("\\"):
            buf += s[:-1] + " "
            continue
        buf += s
        m = re.match(r"^(\w+)\s*(.*)$", buf.strip(), re.DOTALL)
        if m:
            out.append({"op": m.group(1).upper(), "args": m.group(2).strip(), "line": start})
        buf, start = "", None
    return out


def split_stages(ins):
    stages = []
    for i in ins:
        if i["op"] == "FROM":
            m = re.match(r"^(?:--platform=\S+\s+)?(\S+)(?:\s+AS\s+(\S+))?", i["args"], re.IGNORECASE)
            image = m.group(1) if m else i["args"]
            alias = (m.group(2) or "").lower() if m else ""
            stages.append({"image": image, "alias": alias, "line": i["line"], "ins": []})
        elif stages:
            stages[-1]["ins"].append(i)
    return stages


def image_parts(ref):
    digest = None
    if "@" in ref:
        ref, digest = ref.split("@", 1)
    name, tag = ref, None
    last = ref.rsplit("/", 1)[-1]
    if ":" in last:
        name, tag = ref.rsplit(":", 1)
    return name, tag, digest


def estimate_size(name, tag):
    base = name.rsplit("/", 1)[-1]
    if "distroless" in name:
        for key, size in BASE_SIZES:
            if key.startswith("distroless") and key.split("/")[1] in name:
                return size
        return 20
    variant = ""
    if tag:
        for v in ("alpine", "slim"):
            if v in tag:
                variant = v
    for key, size in BASE_SIZES:
        if key == (base + "-" + variant if variant else base):
            return size
    for key, size in BASE_SIZES:
        if key == base:
            return size
    return None


def finding(fid, sev, line, msg, fix):
    return {"id": fid, "severity": sev, "line": line, "message": msg, "fix": fix}


def has_cache_mount(args, target_hint):
    return "--mount=type=cache" in args and target_hint in args


def analyze(content, dockerfile_path=None, context_dir=None):
    ins = parse(content)
    stages = split_stages(ins)
    findings = []
    aliases = set()
    for idx, st in enumerate(stages):
        name, tag, digest = image_parts(st["image"])
        is_final = idx == len(stages) - 1
        external = not ("$" in st["image"] or name.lower() in aliases or name == "scratch")
        if external:
            if tag == "latest":
                findings.append(finding("DF001", "high", st["line"], f"Base image '{st['image']}' uses :latest",
                                        "Pin a specific version tag (and a digest for CI reproducibility)"))
            elif tag is None and digest is None:
                findings.append(finding("DF002", "high", st["line"], f"Base image '{st['image']}' has no tag (defaults to :latest)",
                                        "Add a specific version tag"))
            elif digest is None and is_final:
                findings.append(finding("DF003", "low", st["line"], f"Final base image '{st['image']}' is not pinned by digest",
                                        "Pin as image:tag@sha256:<digest> and let a dependency bot update it"))
        if st["alias"]:
            aliases.add(st["alias"])

        seen_copy_all = None
        cmd_count = entry_count = 0
        for i in st["ins"]:
            op, a, ln = i["op"], i["args"], i["line"]
            low = a.lower()
            if op == "RUN":
                if re.search(r"apt-get\s+(-\S+\s+)*install", low):
                    if "rm -rf /var/lib/apt/lists" not in low and not has_cache_mount(low, "/var/lib/apt"):
                        findings.append(finding("DF004", "medium", ln, "apt-get install without cleaning /var/lib/apt/lists in the same RUN",
                                                "Append '&& rm -rf /var/lib/apt/lists/*' or use a BuildKit cache mount"))
                    if "--no-install-recommends" not in low:
                        findings.append(finding("DF005", "low", ln, "apt-get install without --no-install-recommends",
                                                "Add --no-install-recommends to skip optional packages"))
                if re.search(r"\bapk\s+add\b", low) and "--no-cache" not in low and not has_cache_mount(low, "/var/cache/apk"):
                    findings.append(finding("DF006", "medium", ln, "apk add without --no-cache keeps the package index",
                                            "Use 'apk add --no-cache <pkgs>'"))
                if re.search(r"\bpip3?\s+install\b", low) and "--no-cache-dir" not in low and "--mount=type=cache" not in low:
                    findings.append(finding("DF007", "low", ln, "pip install without --no-cache-dir keeps the pip cache in the layer",
                                            "Add --no-cache-dir or use '--mount=type=cache,target=/root/.cache/pip'"))
                if re.search(r"\bnpm\s+(install|i)(\s+-{1,2}[\w=-]+)*\s*($|&&|;)", low):
                    findings.append(finding("DF008", "medium", ln, "npm install in a build ignores the lockfile contract",
                                            "Use 'npm ci' (add --omit=dev in the runtime stage)"))
                if re.search(r"(curl|wget)[^|;&]*\|\s*(sudo\s+)?(ba|z)?sh\b", low):
                    findings.append(finding("DF016", "high", ln, "Remote script piped straight into a shell",
                                            "Download a pinned version, verify its checksum or signature, then run it"))
                if re.search(r"\bsudo\b", low):
                    findings.append(finding("DF017", "medium", ln, "sudo inside RUN (build steps already run as the current USER)",
                                            "Run privileged steps before switching USER; do not install sudo in images"))
                if re.search(r"apt-get\s+(-\S+\s+)*(dist-)?upgrade", low):
                    findings.append(finding("DF018", "low", ln, "apt-get upgrade makes builds non-reproducible",
                                            "Rebuild on a newer patched base image instead"))
                if re.match(r"^cd\s", low):
                    findings.append(finding("DF020", "low", ln, "RUN starts with cd", "Use WORKDIR to set the directory"))
                if re.search(r"chmod\s+(-R\s+)?777", low):
                    findings.append(finding("DF021", "medium", ln, "chmod 777 makes files world-writable",
                                            "Grant the minimum mode to the runtime user (e.g. chown + 0750)"))
                if seen_copy_all and DEP_INSTALL.search(low):
                    findings.append(finding("DF012", "medium", seen_copy_all, "COPY of the whole context before dependency install busts the cache on every change",
                                            "Copy only dependency manifests and lockfiles, install, then copy the source"))
                    seen_copy_all = None
            elif op in ("COPY", "ADD"):
                parts = [p for p in a.split() if not p.startswith("--")]
                srcs = parts[:-1]
                if op == "ADD" and srcs and not any(s.startswith(("http://", "https://", "git@")) for s in srcs) \
                        and not any(re.search(r"\.(tar|tgz|tar\.gz|tar\.xz|tar\.bz2)$", s) for s in srcs):
                    findings.append(finding("DF009", "low", ln, "ADD used for local files", "Use COPY unless you need tar auto-extraction"))
                if "." in srcs and not a.startswith("--from"):
                    seen_copy_all = ln
            elif op in ("ENV", "ARG"):
                pairs = re.findall(r"([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\"[^\"]*\"|'[^']*'|\S+)", a)
                if not pairs and op == "ENV":
                    m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s+(.+)$", a)
                    pairs = [(m.group(1), m.group(2))] if m else []
                if not pairs and op == "ARG":
                    pairs = [(a.split()[0], "")] if a else []
                for key, val in pairs:
                    if SECRET_NAME.search(key) and not re.search(r"_(FILE|PATH|DIR)$", key, re.IGNORECASE):
                        if op == "ENV" and val.strip("\"'") and not val.startswith("$"):
                            findings.append(finding("DF011", "critical", ln, f"Secret-looking ENV '{key}' is baked into the image",
                                                    "Inject at runtime, or use 'RUN --mount=type=secret,id=...' at build time"))
                        elif op == "ARG":
                            findings.append(finding("DF011", "high", ln, f"Secret-looking build ARG '{key}' is visible in image history",
                                                    "Use 'RUN --mount=type=secret,id=...' and 'docker build --secret'"))
            elif op == "CMD":
                cmd_count += 1
            elif op == "ENTRYPOINT":
                entry_count += 1
            elif op == "EXPOSE" and len(a.split()) > 3:
                findings.append(finding("DF019", "low", ln, "Many ports exposed", "Expose only the ports the process listens on"))
            if op in ("CMD", "ENTRYPOINT") and a and not a.startswith("["):
                findings.append(finding("DF015", "low", ln, f"Shell form {op}: the process is not PID 1 and misses SIGTERM",
                                        f'Use exec form: {op} ["executable", "arg"] (add a tiny init if it spawns children)'))

        if is_final:
            if seen_copy_all:
                findings.append(finding("DF012", "low", seen_copy_all, "Final stage copies the whole build context",
                                        "Copy only built artifacts (COPY --from=build ...) and keep a strict .dockerignore"))
            if cmd_count > 1:
                findings.append(finding("DF010", "medium", st["line"], f"{cmd_count} CMD instructions in the final stage; only the last applies",
                                        "Keep one CMD"))
            if entry_count > 1:
                findings.append(finding("DF010", "medium", st["line"], f"{entry_count} ENTRYPOINT instructions in the final stage",
                                        "Keep one ENTRYPOINT"))
            users = [i for i in st["ins"] if i["op"] == "USER"]
            nonroot_base = "nonroot" in st["image"].lower()
            if users:
                last = users[-1]["args"].split(":")[0].strip()
                if last in ("root", "0"):
                    findings.append(finding("DF013", "critical", users[-1]["line"], "Final USER is root",
                                            "Switch to a dedicated non-root user (numeric UID works across distros)"))
            elif not nonroot_base and st["image"] != "scratch":
                findings.append(finding("DF013", "critical", st["line"], "No USER in the final stage: the container runs as root",
                                        "Create a user and add 'USER <uid>' after root-only steps"))
            if not any(i["op"] == "HEALTHCHECK" for i in st["ins"]):
                findings.append(finding("DF014", "low", st["line"], "No HEALTHCHECK (fine on Kubernetes, which uses probes instead)",
                                        "For Compose or plain engine runs add HEALTHCHECK with a cheap endpoint or command"))
            if len(stages) == 1 and external and FULL_SDK_BASES.match(name) and not (tag and re.search(r"slim|alpine", tag)):
                findings.append(finding("DF022", "medium", st["line"], f"Single-stage build on full SDK image '{st['image']}'",
                                        "Build in a named stage and copy artifacts into a slim, alpine or distroless runtime stage"))

    if dockerfile_path is not None:
        ctx = Path(context_dir) if context_dir else Path(dockerfile_path).resolve().parent
        ignore = ctx / ".dockerignore"
        if not ignore.exists():
            findings.append(finding("DF023", "medium", 0, f"No .dockerignore in build context {ctx}",
                                    "Add one; exclude at least .git, .env, .env.*, dependency and build output folders"))
        else:
            text = ignore.read_text(encoding="utf-8", errors="replace")
            for needed in (".git", ".env"):
                if not re.search(r"^\s*(\*\*/)?" + re.escape(needed) + r"(\s|$|\*|/)", text, re.MULTILINE):
                    findings.append(finding("DF023", "low", 0, f".dockerignore does not exclude {needed}",
                                            f"Add '{needed}' (and '{needed}*' variants) to .dockerignore"))

    layer_ops = {"RUN", "COPY", "ADD"}
    final = stages[-1] if stages else None
    fname, ftag, _ = image_parts(final["image"]) if final else ("unknown", None, None)
    summary = {
        "stages": len(stages),
        "multi_stage": len(stages) > 1,
        "final_base": final["image"] if final else "unknown",
        "final_base_size_mb_estimate": estimate_size(fname, ftag) if final else None,
        "final_stage_layers": sum(1 for i in final["ins"] if i["op"] in layer_ops) if final else 0,
        "total_layer_instructions": sum(1 for i in ins if i["op"] in layer_ops),
    }
    uniq, seen = [], set()
    for f in findings:
        key = (f["id"], f["line"], f["message"])
        if key not in seen:
            seen.add(key)
            uniq.append(f)
    uniq.sort(key=lambda f: (RANK[f["severity"]], f["line"]))
    return summary, uniq


def report(summary, findings, fmt):
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES}
    score = max(0, 100 - sum(DEDUCT[f["severity"]] for f in findings))
    result = {"score": score, "summary": summary, "finding_counts": counts, "findings": findings}
    if fmt == "json":
        print(json.dumps(result, indent=2))
        return result
    print("Dockerfile analysis")
    print(f"  score {score}/100 | stages {summary['stages']} | multi-stage {'yes' if summary['multi_stage'] else 'no'}")
    size = summary["final_base_size_mb_estimate"]
    print(f"  final base {summary['final_base']} (~{size if size is not None else '?'} MB) | "
          f"final-stage layers {summary['final_stage_layers']} | all layer instructions {summary['total_layer_instructions']}")
    print("  findings: " + " | ".join(f"{counts[s]} {s}" for s in SEVERITIES))
    for f in findings:
        where = f"line {f['line']}" if f["line"] else "context"
        print(f"\n  [{f['id']}] {f['severity'].upper()} ({where})\n    {f['message']}\n    fix: {f['fix']}")
    if not findings:
        print("  no findings")
    return result


def main():
    ap = argparse.ArgumentParser(description="Static Dockerfile analyzer (stdlib only, no network).")
    ap.add_argument("dockerfile", nargs="?", help="Path to a Dockerfile")
    ap.add_argument("--output", "-o", choices=["text", "json"], default="text")
    ap.add_argument("--security", action="store_true", help="Report only security findings and critical/high items")
    ap.add_argument("--context", help="Build context directory for the .dockerignore check (default: Dockerfile folder)")
    ap.add_argument("--fail-on", choices=["none"] + SEVERITIES, default="none",
                    help="Exit 1 when a finding at or above this severity exists (CI gate)")
    ap.add_argument("--demo", action="store_true", help="Analyze a built-in sample Dockerfile")
    args = ap.parse_args()

    if args.demo:
        summary, findings = analyze(DEMO)
    elif args.dockerfile:
        path = Path(args.dockerfile)
        if not path.is_file():
            print(f"error: file not found: {path}", file=sys.stderr)
            return 2
        summary, findings = analyze(path.read_text(encoding="utf-8", errors="replace"), path, args.context)
    else:
        ap.print_usage(sys.stderr)
        return 2
    if args.security:
        findings = [f for f in findings if f["id"] in SECURITY_IDS or RANK[f["severity"]] <= RANK["high"]]
    report(summary, findings, args.output)
    if args.fail_on != "none" and any(RANK[f["severity"]] <= RANK[args.fail_on] for f in findings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
