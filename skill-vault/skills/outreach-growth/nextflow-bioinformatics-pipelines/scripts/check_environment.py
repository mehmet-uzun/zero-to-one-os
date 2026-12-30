#!/usr/bin/env python3
"""Preflight check for nf-core pipeline runs.

Required: a container runtime (Docker, or Singularity/Apptainer), Nextflow >= 23.04,
Java >= 11. Optional: sra-tools. Every PASS carries real evidence (a version string
printed by the tool); every FAIL carries a documentation link, never an install
command that pipes a remote script into a shell. Exit code 1 if a required check fails.

Usage: python3 check_environment.py
"""

import platform
import re
import shutil
import subprocess
import sys

MIN_NEXTFLOW = (23, 4)
MIN_JAVA = 11


def run(cmd):
    """Run an argument list (no shell); return (rc, combined output)."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
        return p.returncode, (p.stdout + p.stderr).strip()
    except FileNotFoundError:
        return 127, ""
    except subprocess.TimeoutExpired:
        return 124, "(timed out)"


def check_container():
    docker = shutil.which("docker")
    if docker:
        rc, out = run(["docker", "info"])
        if rc == 0:
            return True, f"Docker OK ({docker}), daemon reachable.", None
        first = out.splitlines()[0] if out else "<no output>"
        fix = (
            "Daemon not running or no permission. Start the Docker service or Docker Desktop;\n"
            "for 'permission denied' add your user to the docker group per\n"
            "https://docs.docker.com/engine/install/linux-postinstall/ and log in again.\n"
            f"(docker info said: {first})"
        )
        docker_msg = "Docker binary found but the daemon is not reachable."
    else:
        fix = ""
        docker_msg = "Docker is not installed."
    for name in ("apptainer", "singularity"):
        path = shutil.which(name)
        if path:
            return True, f"{name} OK ({path}); use -profile singularity.", None
    if not fix:
        fix = (
            "Install Docker: https://docs.docker.com/get-docker/\n"
            "or Apptainer (HPC, no root): https://apptainer.org/docs/admin/main/installation.html\n"
            "Without root and without a container runtime a real run is not possible here."
        )
    return False, docker_msg + " No Singularity or Apptainer either.", fix


def check_nextflow():
    path = shutil.which("nextflow")
    if not path:
        return False, "Nextflow is not installed.", "Install: https://www.nextflow.io/docs/latest/install.html"
    rc, out = run(["nextflow", "-version"])
    m = re.search(r"version\s+(\d+)\.(\d+)", out)
    if not m:
        return False, f"Nextflow found ({path}) but the version could not be parsed from: {out!r}", "Try: nextflow self-update"
    ver = (int(m.group(1)), int(m.group(2)))
    if ver < MIN_NEXTFLOW:
        return (
            False,
            f"Nextflow {ver[0]}.{ver[1]:02d} found, >= {MIN_NEXTFLOW[0]}.{MIN_NEXTFLOW[1]:02d} required.",
            "Update: nextflow self-update (see https://www.nextflow.io/docs/latest/install.html)",
        )
    return True, f"Nextflow {ver[0]}.{ver[1]:02d} OK ({path}).", None


def check_java():
    path = shutil.which("java")
    if not path:
        return (
            False,
            "Java is not installed (Nextflow needs it).",
            f"Install a JRE >= {MIN_JAVA} with the system package manager or https://adoptium.net/",
        )
    rc, out = run(["java", "-version"])
    m = re.search(r'version "(\d+)(?:\.(\d+))?', out)
    if not m:
        return False, f"Java found ({path}) but the version could not be parsed from: {out!r}", "Check: java -version"
    major = int(m.group(1))
    if major == 1 and m.group(2):  # legacy "1.8.0" style
        major = int(m.group(2))
    if major < MIN_JAVA:
        return (
            False,
            f"Java {major} found, >= {MIN_JAVA} required.",
            "Install a newer JRE and put it first on PATH, or set NXF_JAVA_HOME.",
        )
    return True, f"Java {major} OK ({path}).", None


def check_sra_tools():
    prefetch = shutil.which("prefetch")
    fasterq = shutil.which("fasterq-dump")
    if prefetch and fasterq:
        return True, f"sra-tools OK (prefetch={prefetch}, fasterq-dump={fasterq}).", None
    return (
        False,
        "sra-tools (prefetch, fasterq-dump) not found.",
        "Only needed to download by SRA accession; direct FASTQ URLs (for example from ENA) do not need it.\n"
        "https://github.com/ncbi/sra-tools/wiki",
    )


def main():
    checks = [
        ("Container runtime", check_container, True),
        ("Nextflow", check_nextflow, True),
        ("Java", check_java, True),
        ("sra-tools (optional)", check_sra_tools, False),
    ]
    print(f"Platform: {platform.system()} {platform.release()} ({platform.machine()})")
    if platform.system() == "Darwin":
        print("Note: on macOS containers run in a VM; raise Docker Desktop memory for human-genome steps.")
    print("-" * 60)
    all_ok = True
    for label, fn, required in checks:
        ok, msg, fix = fn()
        status = "PASS" if ok else ("FAIL" if required else "WARN (optional)")
        print(f"[{status}] {label}: {msg}")
        if not ok and fix:
            print("  Fix:")
            for line in fix.splitlines():
                print(f"    {line}")
        if not ok and required:
            all_ok = False
        print()
    print("-" * 60)
    if all_ok:
        print("All required checks passed. Proceed to pipeline selection.")
        return 0
    print("A required check failed. Do not run a pipeline; report this status as is, never simulate output.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
