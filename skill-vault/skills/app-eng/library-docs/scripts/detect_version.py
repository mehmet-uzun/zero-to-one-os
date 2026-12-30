#!/usr/bin/env python3
"""Find the version of a package a project uses, from manifests, lockfiles and local installs.

Read-only, standard library only, no network.

Usage:
  python3 detect_version.py <package> [--root DIR] [--depth N] [--json]

<package> is the registry name: npm (`react`, `@scope/name`), PyPI (`django`), gem, crate,
Go module path, Composer `vendor/name`, NuGet id, or Maven `artifact` / `group:artifact`.

Output rows: kind, version or range, file:line.
  lock       exact resolved version from a lockfile
  installed  exact version found in a local install (node_modules, .venv)
  manifest   declared range or pin; not necessarily what is installed
Exit code: 0 found, 1 nothing found, 2 usage error.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "vendor", "dist", "build", "target",
             "__pycache__", ".next", ".nuxt", ".tox", ".mypy_cache", ".gradle", "out"}


def pep503(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def line_of(text, needle):
    i = text.find(needle)
    return text.count("\n", 0, i) + 1 if i >= 0 else 0


def scan_lines(text, pattern, kind):
    """Line matches; the version is the first non-empty capture group, else '(any)'."""
    out = []
    for no, line in enumerate(text.splitlines(), 1):
        m = pattern.search(line)
        if m:
            ver = next((g.strip() for g in m.groups() if g and g.strip()), "(any)")
            out.append((kind, ver, no))
    return out


def toml_blocks(text, pkg, normalize=False):
    """[[package]] blocks in Cargo.lock, poetry.lock, uv.lock."""
    out = []
    want = pep503(pkg) if normalize else pkg
    for block in text.split("[[package]]")[1:]:
        name = re.search(r'^name\s*=\s*"([^"]+)"', block, re.M)
        ver = re.search(r'^version\s*=\s*"([^"]+)"', block, re.M)
        if name and ver:
            got = pep503(name.group(1)) if normalize else name.group(1)
            if got == want:
                out.append(("lock", ver.group(1), line_of(text, block[:60])))
    return out


def parse(path, pkg):
    name = path.name
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    q = re.escape(pkg)
    py = re.escape(pkg).replace(r"\-", "[-_.]").replace(r"\_", "[-_.]").replace(r"\.", "[-_.]")
    artifact = re.escape(pkg.split(":")[-1])

    if name in ("package.json", "composer.json"):
        try:
            data = json.loads(text)
        except ValueError:
            return []
        out = []
        for sec in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies",
                    "require", "require-dev"):
            spec = (data.get(sec) or {}).get(pkg)
            if spec:
                out.append(("manifest", "%s (%s)" % (spec, sec), line_of(text, '"%s"' % pkg)))
        return out
    if name == "package-lock.json":
        try:
            data = json.loads(text)
        except ValueError:
            return []
        v = (data.get("packages", {}).get("node_modules/" + pkg) or {}).get("version") \
            or (data.get("dependencies", {}).get(pkg) or {}).get("version")
        return [("lock", v, line_of(text, '"node_modules/%s"' % pkg) or line_of(text, '"%s"' % pkg))] if v else []
    if name == "composer.lock" or name == "Pipfile.lock":
        try:
            data = json.loads(text)
        except ValueError:
            return []
        out = []
        if name == "composer.lock":
            for p in data.get("packages", []) + data.get("packages-dev", []):
                if p.get("name") == pkg:
                    out.append(("lock", p.get("version", "?"),
                                line_of(text, '"name": "%s"' % pkg) or line_of(text, '"%s"' % pkg)))
        else:
            for sec in ("default", "develop"):
                for k, p in (data.get(sec) or {}).items():
                    if pep503(k) == pep503(pkg):
                        out.append(("lock", str(p.get("version", "?")).lstrip("="), line_of(text, '"%s"' % k)))
        return out
    if name == "yarn.lock":
        out = []
        for m in re.finditer(r'^"?%s@[^\n]*:\n(?:[ \t]+[^\n]*\n)*?[ \t]+version:?\s+"?([^"\s]+)"?' % q, text, re.M):
            out.append(("lock", m.group(1), text.count("\n", 0, m.start()) + 1))
        return out
    if name == "pnpm-lock.yaml":
        return scan_lines(text, re.compile(r"^\s+'?/?%s[@/](\d[^\s:()']*)" % q), "lock")
    if name in ("Cargo.lock",):
        return toml_blocks(text, pkg)
    if name in ("poetry.lock", "uv.lock"):
        return toml_blocks(text, pkg, normalize=True)
    if re.match(r"(requirements|constraints).*\.(txt|in)$", name):
        return scan_lines(text, re.compile(r"^\s*%s(?![\w.-])\s*(?:\[[^\]]*\])?\s*([=<>!~][^#;]*)?" % py, re.I), "manifest")
    if name == "pyproject.toml":
        return scan_lines(text, re.compile(
            r"""^\s*["']?%s(?![\w.-])(?:\[[^\]]*\])?\s*(?:=\s*)?(?:\{[^}]*version\s*=\s*)?["']?([<>=!~^*][^"',}]*|\d[^"',}]*)?""" % py,
            re.I), "manifest")
    if name == "Pipfile":
        return scan_lines(text, re.compile(r'^\s*"?%s(?![\w.-])"?\s*=\s*"?([^"\n]*)' % py, re.I), "manifest")
    if name == "Gemfile":
        return scan_lines(text, re.compile(r"""^\s*gem\s+['"]%s['"]\s*(?:,\s*['"]([^'"]+)['"])?""" % q), "manifest")
    if name == "Gemfile.lock":
        return scan_lines(text, re.compile(r"^    %s \(([^)]+)\)" % q), "lock")
    if name == "go.mod":
        return scan_lines(text, re.compile(r"^\s*(?:require\s+)?%s\s+(v\S+)" % q), "manifest")
    if name == "Cargo.toml":
        return scan_lines(text, re.compile(r'^\s*%s\s*=\s*(?:"([^"]+)"|\{[^}]*version\s*=\s*"([^"]+)")' % q), "manifest")
    if name.endswith((".csproj", ".fsproj", ".vbproj")) or name in ("Directory.Packages.props", "packages.config"):
        return scan_lines(text, re.compile(r"""(?:Include|id)\s*=\s*"%s"[^>]*?[Vv]ersion\s*=\s*"([^"]+)\"""" % q, re.I),
                          "manifest")
    if name == "pom.xml":
        out = []
        for m in re.finditer(r"<dependency>(.*?)</dependency>", text, re.S):
            if re.search(r"<artifactId>\s*%s\s*</artifactId>" % artifact, m.group(1)):
                v = re.search(r"<version>\s*([^<]+?)\s*</version>", m.group(1))
                out.append(("manifest", v.group(1) if v else "(managed)", text.count("\n", 0, m.start()) + 1))
        return out
    if name in ("build.gradle", "build.gradle.kts", "libs.versions.toml"):
        return scan_lines(text, re.compile(r"""['"][\w.-]+:%s:([^'"]+)['"]""" % artifact), "manifest")
    return []


LOOK = re.compile(r"^(package\.json|package-lock\.json|yarn\.lock|pnpm-lock\.yaml|composer\.(json|lock)|"
                  r"(requirements|constraints).*\.(txt|in)|pyproject\.toml|poetry\.lock|uv\.lock|Pipfile(\.lock)?|"
                  r"Gemfile(\.lock)?|go\.mod|Cargo\.(toml|lock)|.*\.(cs|fs|vb)proj|Directory\.Packages\.props|"
                  r"packages\.config|pom\.xml|build\.gradle(\.kts)?|libs\.versions\.toml)$")


def installed(directory, pkg):
    out = []
    nm = directory / "node_modules" / pkg / "package.json"
    if nm.is_file():
        try:
            out.append(("installed", json.loads(nm.read_text(encoding="utf-8")).get("version", "?"), nm, 0))
        except (OSError, ValueError):
            pass
    for env in (".venv", "venv"):
        for info in (directory / env).glob("lib/python*/site-packages/*.dist-info"):
            dist, _, ver = info.name[:-len(".dist-info")].partition("-")
            if pep503(dist) == pep503(pkg):
                out.append(("installed", ver, info, 0))
    return out


def walk(root, depth):
    root = root.resolve()
    for cur, dirs, files in os.walk(root):
        rel = Path(cur).relative_to(root)
        if len(rel.parts) >= depth:
            dirs[:] = []
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        yield Path(cur), [f for f in files if LOOK.match(f)]


def main():
    ap = argparse.ArgumentParser(description="Find the version of a package a project uses (read-only, no network).")
    ap.add_argument("package")
    ap.add_argument("--root", default=".", help="project root (default: current directory)")
    ap.add_argument("--depth", type=int, default=3, help="directory depth to scan (default 3)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of a table")
    a = ap.parse_args()
    root = Path(a.root)
    if not root.is_dir():
        print("not a directory: %s" % root, file=sys.stderr)
        return 2
    rows = []
    for directory, files in walk(root, a.depth):
        for kind, ver, path, no in installed(directory, a.package):
            rows.append({"kind": kind, "version": ver, "where": str(Path(path).relative_to(root.resolve()))})
        for f in sorted(files):
            p = directory / f
            for kind, ver, no in parse(p, a.package):
                rows.append({"kind": kind, "version": ver,
                             "where": "%s:%d" % (p.relative_to(root.resolve()), no)})
    seen, unique = set(), []
    for r in rows:  # one row per kind, version and file (pnpm lists a package in two sections)
        k = (r["kind"], r["version"], r["where"].rsplit(":", 1)[0])
        if k not in seen:
            seen.add(k)
            unique.append(r)
    rows = unique
    order = {"lock": 0, "installed": 1, "manifest": 2}
    rows.sort(key=lambda r: (order.get(r["kind"], 9), r["where"]))
    if a.json:
        print(json.dumps({"package": a.package, "found": rows}, indent=2))
    elif rows:
        for r in rows:
            print("%-9s  %-28s  %s" % (r["kind"], r["version"], r["where"]))
    else:
        print("no entry for %r under %s (depth %d)" % (a.package, root, a.depth))
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())
