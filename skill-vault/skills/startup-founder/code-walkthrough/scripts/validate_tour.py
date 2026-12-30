#!/usr/bin/env python3
"""validate_tour.py: validate CodeTour `.tour` files against the repository they describe.

Errors (exit 1):
  - invalid JSON, missing `title`, missing or empty `steps`
  - a step with no description, or with more than one anchor kind (file / directory / uri)
  - first step not anchored to a `file` or `directory`
  - more content-only steps than --max-content (default 2)
  - `file` path absolute, starting with `./`, escaping the repository, or missing
    (checked at `ref` when the tour sets one, otherwise in the working tree)
  - `line` or `selection` out of range; `pattern` that does not compile or matches no line
  - `directory` missing; `uri` without a scheme
  - `ref` that does not resolve to a commit
  - `nextTour` that names no tour title in the same directory
Warnings (exit 1 only with --strict):
  - missing `$schema`, step without `title`, more than --max-steps steps (default 18),
    more than one `isPrimary` tour in a directory

Usage:
  python3 validate_tour.py .tours/new-joiner-onboarding.tour --repo .
  python3 validate_tour.py .tours --repo . --format json
  python3 validate_tour.py            # defaults to ./.tours

Exit codes: 0 clean, 1 errors (or warnings with --strict), 2 usage error.
Standard library only (Python 3.8+); calls `git` only when a tour sets `ref`.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*:")


class Repo:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self._cache = {}

    def git(self, *args):
        try:
            proc = subprocess.run(["git", "-C", str(self.root)] + list(args),
                                  capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return 1, "", str(exc)
        return proc.returncode, proc.stdout, proc.stderr

    def ref_ok(self, ref):
        code, _, _ = self.git("rev-parse", "--verify", "--quiet", ref + "^{commit}")
        return code == 0

    def kind_at(self, ref, rel):
        """Return 'blob', 'tree' or None for a path at a ref (or the working tree when ref is None)."""
        if ref is None:
            p = self.root / rel
            if p.is_file():
                return "blob"
            if p.is_dir():
                return "tree"
            return None
        code, out, _ = self.git("cat-file", "-t", "%s:%s" % (ref, rel))
        return out.strip() if code == 0 else None

    def lines(self, ref, rel):
        key = (ref, rel)
        if key not in self._cache:
            if ref is None:
                text = (self.root / rel).read_text(encoding="utf-8", errors="replace")
            else:
                _, text, _ = self.git("show", "%s:%s" % (ref, rel))
            self._cache[key] = text.splitlines()
        return self._cache[key]


def check_path(rel):
    """Return an error message for a malformed relative path, or None."""
    if not isinstance(rel, str) or not rel.strip():
        return "path is empty"
    if rel.startswith("/") or re.match(r"^[A-Za-z]:[\\/]", rel):
        return "path '%s' is absolute; use a path relative to the repository root" % rel
    if rel.startswith("./"):
        return "path '%s' starts with './'; drop the prefix" % rel
    if ".." in PurePosixPath(rel.replace("\\", "/")).parts:
        return "path '%s' escapes the repository" % rel
    return None


def validate_tour(path, repo, titles_in_dir, max_content, max_steps):
    errors, warnings = [], []
    try:
        tour = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return ["cannot read JSON: %s" % exc], warnings, None
    if not isinstance(tour, dict):
        return ["top level must be a JSON object"], warnings, None

    title = tour.get("title")
    if not isinstance(title, str) or not title.strip():
        errors.append("missing top-level 'title'")
    if "$schema" not in tour:
        warnings.append("missing '$schema' (https://aka.ms/codetour-schema)")
    steps = tour.get("steps")
    if not isinstance(steps, list) or not steps:
        errors.append("missing or empty 'steps'")
        return errors, warnings, tour

    ref = tour.get("ref")
    ref_failed = False
    if ref is not None:
        if not isinstance(ref, str) or not ref.strip():
            errors.append("'ref' must be a non-empty string")
            ref_failed = True
        elif not repo.ref_ok(ref):
            errors.append("ref '%s' does not resolve to a commit in %s; file checks skipped" % (ref, repo.root))
            ref_failed = True
    if ref_failed:
        ref = None

    content_only = 0
    for i, step in enumerate(steps, start=1):
        where = "step %d" % i
        if not isinstance(step, dict):
            errors.append("%s: must be an object" % where)
            continue
        desc = step.get("description")
        if not isinstance(desc, str) or not desc.strip():
            errors.append("%s: no description" % where)
        if not step.get("title"):
            warnings.append("%s: no title" % where)
        kinds = [k for k in ("file", "directory", "uri") if k in step]
        if len(kinds) > 1:
            errors.append("%s: more than one anchor (%s)" % (where, ", ".join(kinds)))
        if not kinds:
            content_only += 1
            if i == 1:
                errors.append("%s: first step must be anchored to a 'file' or 'directory'" % where)
            continue
        if i == 1 and kinds[0] == "uri":
            errors.append("%s: first step must be anchored to a 'file' or 'directory', not a 'uri'" % where)

        if "uri" in step:
            if not isinstance(step["uri"], str) or not SCHEME_RE.match(step["uri"]):
                errors.append("%s: uri '%s' has no scheme" % (where, step.get("uri")))
            continue

        if "directory" in step:
            rel = step["directory"]
            bad = check_path(rel)
            if bad:
                errors.append("%s: %s" % (where, bad))
            elif not ref_failed and repo.kind_at(ref, rel.rstrip("/")) != "tree":
                errors.append("%s: directory '%s' not found%s" % (where, rel, " at ref '%s'" % ref if ref else ""))
            continue

        rel = step["file"]
        bad = check_path(rel)
        if bad:
            errors.append("%s: %s" % (where, bad))
            continue
        if ref_failed:
            continue
        if repo.kind_at(ref, rel) != "blob":
            errors.append("%s: file '%s' not found%s" % (where, rel, " at ref '%s'" % ref if ref else ""))
            continue
        lines = repo.lines(ref, rel)
        n = len(lines)
        if "line" in step:
            line = step["line"]
            if not isinstance(line, int) or isinstance(line, bool) or line < 1 or line > max(n, 1):
                errors.append("%s: line %r out of range for '%s' (%d lines)" % (where, line, rel, n))
        if "selection" in step:
            sel = step["selection"]
            try:
                s, e = int(sel["start"]["line"]), int(sel["end"]["line"])
                if s < 1 or e < s or e > max(n, 1):
                    errors.append("%s: selection %d-%d out of range for '%s' (%d lines)" % (where, s, e, rel, n))
            except (KeyError, TypeError, ValueError):
                errors.append("%s: selection needs start.line and end.line" % where)
        if "pattern" in step:
            try:
                rx = re.compile(step["pattern"])
                if not any(rx.search(l) for l in lines):
                    errors.append("%s: pattern %r matches no line in '%s'" % (where, step["pattern"], rel))
            except (re.error, TypeError) as exc:
                errors.append("%s: pattern does not compile: %s" % (where, exc))

    if content_only > max_content:
        errors.append("%d content-only steps; at most %d (intro and closing)" % (content_only, max_content))
    if len(steps) > max_steps:
        warnings.append("%d steps; deep tours stop at %d, cut to the reader's depth" % (len(steps), max_steps))
    nxt = tour.get("nextTour")
    if nxt is not None and nxt not in titles_in_dir:
        errors.append("nextTour '%s' matches no tour title in %s" % (nxt, Path(path).parent))
    return errors, warnings, tour


def collect(paths):
    files = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            files += sorted(p.glob("*.tour"))
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(str(p))
    return files


def titles_by_dir(files):
    out = {}
    for f in files:
        for sib in f.parent.glob("*.tour"):
            try:
                t = json.loads(sib.read_text(encoding="utf-8")).get("title")
            except (OSError, ValueError, AttributeError):
                t = None
            if t:
                out.setdefault(f.parent, set()).add(t)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate CodeTour .tour files.")
    ap.add_argument("paths", nargs="*", help=".tour files or directories (default: .tours)")
    ap.add_argument("--repo", default=".", help="repository root the tour paths are relative to")
    ap.add_argument("--max-content", type=int, default=2, help="allowed content-only steps (default 2)")
    ap.add_argument("--max-steps", type=int, default=18, help="warn above this step count (default 18)")
    ap.add_argument("--strict", action="store_true", help="fail on warnings too")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)

    repo = Repo(args.repo)
    try:
        files = collect(args.paths or [str(repo.root / ".tours")])
    except FileNotFoundError as exc:
        print("error: not found: %s" % exc, file=sys.stderr)
        return 2
    if not files:
        print("error: no .tour files found", file=sys.stderr)
        return 2

    titles = titles_by_dir(files)
    results, primaries = [], {}
    for f in files:
        errs, warns, tour = validate_tour(f, repo, titles.get(f.parent, set()), args.max_content, args.max_steps)
        if isinstance(tour, dict) and tour.get("isPrimary") is True:
            primaries.setdefault(f.parent, []).append(f.name)
        results.append({"file": str(f), "errors": errs, "warnings": warns})
    for d, names in primaries.items():
        if len(names) > 1:
            for r in results:
                if Path(r["file"]).parent == d and Path(r["file"]).name in names:
                    r["warnings"].append("more than one isPrimary tour in %s: %s" % (d, ", ".join(names)))

    n_err = sum(len(r["errors"]) for r in results)
    n_warn = sum(len(r["warnings"]) for r in results)
    if args.format == "json":
        print(json.dumps({"tours": results, "errors": n_err, "warnings": n_warn}, indent=2))
    else:
        for r in results:
            status = "FAIL" if r["errors"] else ("WARN" if r["warnings"] else "OK")
            print("%s %s" % (status, r["file"]))
            for e in r["errors"]:
                print("  error: %s" % e)
            for w in r["warnings"]:
                print("  warning: %s" % w)
        print("%d tour(s), %d error(s), %d warning(s)" % (len(results), n_err, n_warn))
    if n_err or (args.strict and n_warn):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
