#!/usr/bin/env python3
"""Deterministic release helpers for the changelog-release method.

Subcommands (all read-only except `notes --write`):
  range   resolve the release range: last tag (or the root) .. target ref
  lint    check commit subjects against Conventional Commits
  next    compute the semantic version bump and the next version
  notes   render a Keep a Changelog entry (markdown or JSON); --write prepends it
  refs    list tracked files that carry a version string; --verify checks a bump

Parsing, version arithmetic and rendering are separate functions so each can be
tested and reviewed on its own. Commit input comes from git (default) or from
--input (one subject per line, optionally prefixed by a short or full SHA).
Author e-mail addresses are read only to derive @usernames from GitHub noreply
addresses and are never printed.

Requires: python3 3.9+ and git. No network access.
"""

import argparse
import datetime as _dt
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

CONVENTIONAL_TYPES = {
    "feat", "fix", "perf", "refactor", "docs", "test", "build", "ci", "chore", "style",
    "revert", "security", "deprecated", "deprecate", "remove", "removed",
}
SECTION_BY_TYPE = {
    "feat": "Added",
    "fix": "Fixed",
    "perf": "Changed",
    "refactor": "Changed",
    "security": "Security",
    "deprecated": "Deprecated",
    "deprecate": "Deprecated",
    "remove": "Removed",
    "removed": "Removed",
    "revert": "Removed",
    "docs": "Internal",
    "test": "Internal",
    "build": "Internal",
    "ci": "Internal",
    "chore": "Internal",
    "style": "Internal",
}
SECTION_ORDER = ["Security", "Added", "Changed", "Deprecated", "Removed", "Fixed", "Internal", "Other"]
BUMP_BY_TYPE = {
    "feat": "minor",
    "fix": "patch",
    "perf": "patch",
    "refactor": "patch",
    "security": "patch",
    "revert": "patch",
    "deprecated": "patch",
    "deprecate": "patch",
    "remove": "patch",
    "removed": "patch",
}
BUMP_RANK = {"none": 0, "patch": 1, "minor": 2, "major": 3}
PRERELEASE_RANK = {"alpha": 0, "beta": 1, "rc": 2}

HEADER_RE = re.compile(
    r"^(?P<type>[A-Za-z]+)(?:\((?P<scope>[^()]+)\))?(?P<bang>!)?:\s+(?P<summary>\S.*)$"
)
REVERT_RE = re.compile(r'^Revert "(?P<target>.+)"$')
PR_SUFFIX_RE = re.compile(r"\s*\(#(?P<num>\d+)\)\s*$")
MERGE_PR_RE = re.compile(r"^Merge pull request #(?P<num>\d+) from (?P<user>[^/\s]+)/")
BREAKING_FOOTER_RE = re.compile(r"^BREAKING[ -]CHANGE:\s*(?P<text>.*)$", re.MULTILINE)
NOREPLY_RE = re.compile(r"^(?:\d+\+)?(?P<user>[^@]+)@users\.noreply\.github\.com$", re.IGNORECASE)
SHA_LINE_RE = re.compile(r"^(?P<sha>[0-9a-f]{7,40})\s+(?P<subject>.+)$")
BOT_RE = re.compile(r"(\[bot\]$|dependabot|renovate|github-actions)", re.IGNORECASE)
LINT_RE = re.compile(
    r"^(?:" + "|".join(sorted(CONVENTIONAL_TYPES)) + r")(?:\([a-z0-9._/-]+\))?!?:\s+\S.{0,118}$"
)
SEMVER_RE = re.compile(
    r"^v?(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<pre>alpha|beta|rc)(?:\.(?P<num>\d+))?)?$"
)
CHANGELOG_NAME_RE = re.compile(r"^(CHANGELOG|CHANGES|HISTORY|RELEASES?|NEWS)([._-].*)?$", re.IGNORECASE)
LOCKFILE_NAMES = {
    "package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb",
    "Cargo.lock", "poetry.lock", "uv.lock", "Pipfile.lock", "Gemfile.lock", "composer.lock", "go.sum",
}
MANIFEST_NAMES = {
    "package.json", "pyproject.toml", "setup.py", "setup.cfg", "Cargo.toml", "VERSION", "version.txt",
    "__init__.py", "_version.py", "version.py", "pom.xml", "build.gradle", "build.gradle.kts",
    "Chart.yaml", "plugin.json", "marketplace.json", "manifest.json", "mix.exs", "pubspec.yaml",
}


class CLIError(Exception):
    """Expected failure with a message for the user."""


# ---------------------------------------------------------------- git access


def git(args: List[str], cwd: Optional[str] = None, check: bool = True) -> str:
    try:
        proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    except FileNotFoundError as exc:
        raise CLIError("git is not installed") from exc
    if check and proc.returncode != 0:
        raise CLIError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def is_tag(ref: str, cwd: Optional[str] = None) -> bool:
    return bool(git(["tag", "--list", ref], cwd=cwd, check=False).strip())


def resolve_range(to_ref: str = "HEAD", from_ref: Optional[str] = None, tag_pattern: str = "v*",
                  cwd: Optional[str] = None, tag_excludes: Optional[List[str]] = None) -> Dict[str, object]:
    git(["rev-parse", "--verify", f"{to_ref}^{{commit}}"], cwd=cwd)
    last_tag = None
    if from_ref:
        git(["rev-parse", "--verify", f"{from_ref}^{{commit}}"], cwd=cwd)
        start = from_ref
        if is_tag(from_ref, cwd):
            last_tag = from_ref  # an explicit start tag is the current version
    else:
        # Regenerating notes for an existing tag: look for the tag before it.
        probe = f"{to_ref}^" if is_tag(to_ref, cwd) else to_ref
        excludes = [arg for glob in (tag_excludes or []) for arg in ("--exclude", glob)]
        out = subprocess.run(
            ["git", "describe", "--tags", "--abbrev=0", "--match", tag_pattern, *excludes, probe],
            cwd=cwd, capture_output=True, text=True,
        )
        last_tag = out.stdout.strip() if out.returncode == 0 else None
        start = last_tag
    spec = f"{start}..{to_ref}" if start else to_ref
    count = int(git(["rev-list", "--count", "--no-merges", spec], cwd=cwd).strip() or 0)
    return {
        "from": start,
        "to": to_ref,
        "last_tag": last_tag,
        "from_is_root": start is None,
        "range": spec,
        "commit_count": count,
    }


@dataclass
class RawCommit:
    sha: str
    subject: str
    body: str = ""
    author: str = ""
    email: str = ""
    parents: int = 1


def read_git_commits(spec: str, path: Optional[str] = None, cwd: Optional[str] = None) -> List[RawCommit]:
    fmt = "%H%x1f%P%x1f%an%x1f%ae%x1f%s%x1f%b%x1e"
    args = ["log", "--reverse", f"--format={fmt}", spec]
    if path:
        args += ["--", path]
    out = git(args, cwd=cwd)
    commits = []
    for record in out.split("\x1e"):
        record = record.strip("\n")
        if not record.strip():
            continue
        parts = record.split("\x1f")
        if len(parts) < 6:
            continue
        sha, parents, author, email, subject, body = parts[:6]
        commits.append(RawCommit(sha=sha, subject=subject.strip(), body=body.strip(), author=author,
                                 email=email, parents=len(parents.split())))
    return commits


def read_input_commits(path: str) -> List[RawCommit]:
    try:
        text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise CLIError(f"cannot read --input: {exc}") from exc
    commits = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        match = SHA_LINE_RE.match(line)
        if match and not HEADER_RE.match(line):
            commits.append(RawCommit(sha=match.group("sha"), subject=match.group("subject").strip()))
        else:
            commits.append(RawCommit(sha="", subject=line))
    return commits


def merge_pr_map(spec: str, commits: List[RawCommit], cwd: Optional[str] = None) -> Tuple[Dict[str, int], Dict[int, str]]:
    """Map commit SHAs to PR numbers using 'Merge pull request #N from user/branch' commits."""
    sha_to_pr: Dict[str, int] = {}
    pr_author: Dict[int, str] = {}
    for commit in commits:
        if commit.parents < 2:
            continue
        match = MERGE_PR_RE.match(commit.subject)
        if not match:
            continue
        num = int(match.group("num"))
        pr_author[num] = match.group("user")
        out = git(["rev-list", f"{commit.sha}^1..{commit.sha}^2"], cwd=cwd, check=False)
        for sha in out.split():
            sha_to_pr.setdefault(sha, num)
    return sha_to_pr, pr_author


# ---------------------------------------------------------------- parsing


@dataclass
class ParsedCommit:
    sha: str
    subject: str
    ctype: str
    scope: Optional[str]
    summary: str
    breaking: bool
    breaking_note: str = ""
    pr: Optional[int] = None
    revert_target: Optional[str] = None
    author: str = ""
    username: str = ""


def parse_commit(raw: RawCommit) -> Optional[ParsedCommit]:
    subject = raw.subject
    pr = None
    pr_match = PR_SUFFIX_RE.search(subject)
    if pr_match:
        pr = int(pr_match.group("num"))
        subject = subject[: pr_match.start()].rstrip()
    username = ""
    noreply = NOREPLY_RE.match(raw.email or "")
    if noreply:
        username = noreply.group("user")
    footer = BREAKING_FOOTER_RE.search(raw.body or "")
    revert = REVERT_RE.match(subject)
    if revert:
        target = revert.group("target")
        return ParsedCommit(sha=raw.sha, subject=raw.subject, ctype="revert", scope=None,
                            summary=f"Revert {target}", breaking=False, pr=pr, revert_target=target,
                            author=raw.author, username=username)
    match = HEADER_RE.match(subject)
    if not match or match.group("type").lower() not in CONVENTIONAL_TYPES:
        return None
    ctype = match.group("type").lower()
    breaking = bool(match.group("bang")) or bool(footer)
    return ParsedCommit(
        sha=raw.sha,
        subject=raw.subject,
        ctype=ctype,
        scope=match.group("scope"),
        summary=match.group("summary").strip(),
        breaking=breaking,
        breaking_note=footer.group("text").strip() if footer else "",
        pr=pr,
        author=raw.author,
        username=username,
    )


def cancel_reverts(commits: List[ParsedCommit]) -> Tuple[List[ParsedCommit], List[str]]:
    """Drop revert pairs whose net effect inside the range is zero.

    Walk newest to oldest so that a revert-of-revert cancels the revert and the
    original change survives. Input must be oldest first.
    """
    cancelled = set()
    for i in range(len(commits) - 1, -1, -1):
        if i in cancelled or not commits[i].revert_target:
            continue
        target = commits[i].revert_target
        for j in range(i - 1, -1, -1):
            if j in cancelled:
                continue
            original = PR_SUFFIX_RE.sub("", commits[j].subject).strip()
            if original == target:
                cancelled.update({i, j})
                break
    kept = [c for k, c in enumerate(commits) if k not in cancelled]
    dropped = [commits[k].subject for k in sorted(cancelled)]
    return kept, dropped


def collect(raws: List[RawCommit], sha_to_pr: Optional[Dict[str, int]] = None,
            scope_filter: Optional[str] = None) -> Dict[str, object]:
    sha_to_pr = sha_to_pr or {}
    parsed: List[ParsedCommit] = []
    unparsed: List[str] = []
    merges = 0
    for raw in raws:
        if raw.parents >= 2:
            merges += 1
            continue
        commit = parse_commit(raw)
        if commit is None:
            unparsed.append(raw.subject)
            continue
        if commit.pr is None and raw.sha in sha_to_pr:
            commit.pr = sha_to_pr[raw.sha]
        if scope_filter and commit.scope != scope_filter:
            continue
        parsed.append(commit)
    kept, cancelled = cancel_reverts(parsed)
    return {"commits": kept, "unparsed": unparsed, "cancelled_reverts": cancelled, "merges_skipped": merges}


# ---------------------------------------------------------------- versions


@dataclass(frozen=True)
class Version:
    major: int
    minor: int
    patch: int
    pre: Optional[str] = None
    num: Optional[int] = None

    @classmethod
    def parse(cls, text: str) -> "Version":
        match = SEMVER_RE.match(text.strip())
        if not match:
            raise CLIError(f"not a supported semantic version: {text!r} (expected X.Y.Z or X.Y.Z-alpha|beta|rc.N)")
        pre = match.group("pre")
        num = int(match.group("num")) if match.group("num") else (1 if pre else None)
        return cls(int(match.group("major")), int(match.group("minor")), int(match.group("patch")), pre, num)

    def __str__(self) -> str:
        base = f"{self.major}.{self.minor}.{self.patch}"
        return f"{base}-{self.pre}.{self.num}" if self.pre else base


def bump_level(commits: List[ParsedCommit], overrides: Optional[Dict[str, str]] = None) -> str:
    overrides = overrides or {}
    level = "none"
    for commit in commits:
        candidate = "major" if commit.breaking else overrides.get(commit.ctype, BUMP_BY_TYPE.get(commit.ctype, "none"))
        if BUMP_RANK[candidate] > BUMP_RANK[level]:
            level = candidate
    return level


def next_version(current: Version, level: str, prerelease: Optional[str] = None,
                 major_version_zero: bool = False) -> Version:
    if major_version_zero and current.major == 0 and level == "major":
        level = "minor"
    if current.pre:
        # Already on a pre-release line towards current.major.minor.patch.
        if prerelease is None:
            return Version(current.major, current.minor, current.patch)
        if prerelease == current.pre:
            return Version(current.major, current.minor, current.patch, prerelease, (current.num or 0) + 1)
        if PRERELEASE_RANK[prerelease] < PRERELEASE_RANK[current.pre]:
            raise CLIError(f"cannot go back from {current.pre} to {prerelease}")
        return Version(current.major, current.minor, current.patch, prerelease, 1)
    if level == "none":
        return current
    if level == "major":
        target = Version(current.major + 1, 0, 0)
    elif level == "minor":
        target = Version(current.major, current.minor + 1, 0)
    else:
        target = Version(current.major, current.minor, current.patch + 1)
    if prerelease:
        return Version(target.major, target.minor, target.patch, prerelease, 1)
    return target


# ---------------------------------------------------------------- rendering


def repo_url_from_remote(cwd: Optional[str] = None) -> Optional[str]:
    url = git(["remote", "get-url", "origin"], cwd=cwd, check=False).strip()
    return normalize_repo_url(url) if url else None


def normalize_repo_url(url: str) -> Optional[str]:
    url = url.strip()
    if not url:
        return None
    scp = re.match(r"^[\w.-]+@(?P<host>[^:/]+):(?P<path>.+)$", url)
    if scp:
        host, path = scp.group("host"), scp.group("path")
    else:
        match = re.match(r"^(?:https?|ssh|git)://(?:[^@/]+@)?(?P<host>[^/:]+)(?::\d+)?/(?P<path>.+)$", url)
        if not match:
            return None
        host, path = match.group("host"), match.group("path")
    path = re.sub(r"\.git/?$", "", path).strip("/")
    return f"https://{host}/{path}"


def compare_link(repo_url: Optional[str], prev_ref: Optional[str], new_ref: str) -> Optional[str]:
    if not repo_url:
        return None
    sep = "/-/compare/" if "gitlab" in repo_url else "/compare/"
    if prev_ref:
        return f"{repo_url}{sep}{prev_ref}...{new_ref}"
    if new_ref == "HEAD":
        return None
    tag_path = "/-/tags/" if "gitlab" in repo_url else "/releases/tag/"
    return f"{repo_url}{tag_path}{new_ref}"


def reference(commit: ParsedCommit) -> str:
    if commit.pr:
        return f"(#{commit.pr})"
    if commit.sha:
        return f"({commit.sha[:7]})"
    return ""


def entry_line(commit: ParsedCommit) -> str:
    text = f"**{commit.scope}**: {commit.summary}" if commit.scope else commit.summary
    ref = reference(commit)
    return f"{text} {ref}".rstrip()


@dataclass
class Entry:
    version: str
    date: str
    breaking: List[str] = field(default_factory=list)
    sections: Dict[str, List[str]] = field(default_factory=dict)
    contributors: List[str] = field(default_factory=list)
    link_label: str = ""
    link: Optional[str] = None
    bump: str = "none"
    unparsed: List[str] = field(default_factory=list)
    cancelled_reverts: List[str] = field(default_factory=list)


def contributors_of(commits: List[ParsedCommit], pr_author: Optional[Dict[int, str]] = None) -> List[str]:
    names = {}
    for commit in commits:
        label = f"@{commit.username}" if commit.username else commit.author
        if commit.pr and pr_author and commit.pr in pr_author and not commit.username:
            label = f"@{pr_author[commit.pr]}"
        if not label or BOT_RE.search(label):
            continue
        names.setdefault(label.lower(), label)
    return [names[k] for k in sorted(names)]


def build_entry(collected: Dict[str, object], version: str, date: str, include_internal: bool = False,
                include_unconventional: bool = False, with_contributors: bool = False,
                pr_author: Optional[Dict[int, str]] = None, link: Optional[str] = None,
                overrides: Optional[Dict[str, str]] = None) -> Entry:
    commits: List[ParsedCommit] = collected["commits"]  # type: ignore[assignment]
    sections: Dict[str, List[str]] = {name: [] for name in SECTION_ORDER}
    seen_pr_sections = set()
    breaking: List[str] = []
    for commit in commits:
        if commit.breaking:
            note = commit.breaking_note or "TODO(migration): describe the required change for users"
            breaking.append(f"{entry_line(commit)}. Migration: {note}")
        section = SECTION_BY_TYPE.get(commit.ctype, "Other")
        if section == "Internal" and not include_internal:
            continue
        if commit.pr is not None:
            key = (section, commit.pr)
            if key in seen_pr_sections:
                continue  # one bullet per PR and section
            seen_pr_sections.add(key)
        sections[section].append(entry_line(commit))
    if include_unconventional:
        sections["Other"].extend(collected["unparsed"])  # type: ignore[arg-type]
    return Entry(
        version=version,
        date=date,
        breaking=breaking,
        sections={k: v for k, v in sections.items() if v},
        contributors=contributors_of(commits, pr_author) if with_contributors else [],
        link_label=version,
        link=link,
        bump=bump_level(commits, overrides),
        unparsed=list(collected["unparsed"]),  # type: ignore[arg-type]
        cancelled_reverts=list(collected["cancelled_reverts"]),  # type: ignore[arg-type]
    )


def render_markdown(entry: Entry, with_link: bool = True) -> str:
    header = "## [Unreleased]" if entry.version == "Unreleased" else f"## [{entry.version}] - {entry.date}"
    lines = [header, ""]
    if entry.breaking:
        lines.append("### Breaking changes")
        lines.extend(f"- {item}" for item in entry.breaking)
        lines.append("")
    for name in SECTION_ORDER:
        items = entry.sections.get(name)
        if not items:
            continue
        lines.append(f"### {name}")
        lines.extend(f"- {item}" for item in items)
        lines.append("")
    if entry.contributors:
        lines.append("### Contributors")
        lines.append(", ".join(entry.contributors))
        lines.append("")
    if with_link and entry.link:
        lines.append(f"[{entry.link_label}]: {entry.link}")
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------- CHANGELOG writing

PREAMBLE = (
    "# Changelog\n\n"
    "All notable changes to this project are documented in this file.\n"
    "The format follows Keep a Changelog and the project uses Semantic Versioning.\n"
)
SECTION_HEADER_RE = re.compile(r"^## ")
LINK_REF_RE = re.compile(r"^\[[^\]]+\]:\s")


def version_header_re(version: str) -> re.Pattern:
    return re.compile(r"^## \[?v?" + re.escape(version) + r"\]?(\s|$)")


class ExistsError(CLIError):
    pass


def write_changelog(path: Path, entry: Entry, replace: bool = False) -> str:
    body = render_markdown(entry, with_link=False).rstrip("\n").split("\n")
    text = path.read_text(encoding="utf-8") if path.exists() else PREAMBLE
    lines = text.rstrip("\n").split("\n")
    header_re = version_header_re(entry.version)
    existing = next((i for i, line in enumerate(lines) if header_re.match(line)), None)

    if existing is not None:
        if not replace:
            raise ExistsError(
                f"{path} already has a section for {entry.version}. Read it first, then choose: keep it, "
                "update specific sections by hand, or regenerate with --replace."
            )
        end = existing + 1
        while end < len(lines) and not SECTION_HEADER_RE.match(lines[end]) and not LINK_REF_RE.match(lines[end]):
            end += 1
        lines[existing:end] = body + [""]
    else:
        first_section = next((i for i, line in enumerate(lines) if SECTION_HEADER_RE.match(line)), None)
        if first_section is not None and lines[first_section].startswith("## [Unreleased]") and entry.version != "Unreleased":
            insert_at = first_section + 1
            while insert_at < len(lines) and not SECTION_HEADER_RE.match(lines[insert_at]) and not LINK_REF_RE.match(lines[insert_at]):
                insert_at += 1
        elif first_section is not None:
            insert_at = first_section
        else:
            insert_at = next((i for i, line in enumerate(lines) if LINK_REF_RE.match(line)), len(lines))
        block = body + [""]
        if insert_at > 0 and lines[insert_at - 1].strip():
            block = [""] + block
        lines[insert_at:insert_at] = block

    if entry.link:
        ref_line = f"[{entry.link_label}]: {entry.link}"
        label_re = re.compile(r"^\[" + re.escape(entry.link_label) + r"\]:\s")
        existing_ref = next((i for i, line in enumerate(lines) if label_re.match(line)), None)
        if existing_ref is not None:
            lines[existing_ref] = ref_line
        else:
            first_ref = next((i for i, line in enumerate(lines) if LINK_REF_RE.match(line)), None)
            if first_ref is None:
                lines.extend(["", ref_line])
            else:
                lines.insert(first_ref, ref_line)

    result = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).rstrip("\n") + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(result)
    os.replace(tmp, path)
    return result


# ---------------------------------------------------------------- version references


def version_pattern(version: str) -> re.Pattern:
    v = re.escape(version.lstrip("v"))
    return re.compile(r"(?:(?<=v)|(?<![0-9A-Za-z.]))" + v + r"(?![0-9A-Za-z]|\.[0-9]|-[0-9A-Za-z])")


def classify_file(rel: str) -> str:
    name = Path(rel).name
    if CHANGELOG_NAME_RE.match(name):
        return "changelog"
    if name in LOCKFILE_NAMES:
        return "lockfile"
    if name in MANIFEST_NAMES or name.endswith((".gemspec", ".csproj", ".podspec", ".nuspec")):
        return "manifest"
    return "other"


def find_version_refs(version: str, excludes: List[str], cwd: Optional[str] = None) -> List[Dict[str, object]]:
    pattern = version_pattern(version)
    hits = []
    root = Path(cwd or ".")
    for rel in git(["ls-files"], cwd=cwd).splitlines():
        if any(Path(rel).match(glob) for glob in excludes):
            continue
        path = root / rel
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
                continue
            data = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in data[:8192]:
            continue
        text = data.decode("utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), start=1):
            if pattern.search(line):
                hits.append({"file": rel, "line": number, "kind": classify_file(rel), "text": line.strip()[:200]})
    return hits


# ---------------------------------------------------------------- commands


def gather(args) -> Tuple[Dict[str, object], Dict[str, object], Dict[int, str]]:
    if getattr(args, "input", None):
        raws = read_input_commits(args.input)
        return {"from": None, "to": None, "last_tag": None, "from_is_root": True, "range": None}, collect(
            raws, scope_filter=getattr(args, "scope", None)
        ), {}
    rng = resolve_range(args.to, args.from_ref, args.tag_pattern, tag_excludes=args.tag_exclude)
    raws = read_git_commits(rng["range"], getattr(args, "path", None))  # type: ignore[arg-type]
    sha_to_pr, pr_author = merge_pr_map(rng["range"], raws)  # type: ignore[arg-type]
    return rng, collect(raws, sha_to_pr, scope_filter=getattr(args, "scope", None)), pr_author


def parse_overrides(items: List[str]) -> Dict[str, str]:
    out = {}
    for item in items or []:
        if "=" not in item:
            raise CLIError(f"--type-bump expects type=level, got {item!r}")
        key, level = item.split("=", 1)
        if level not in BUMP_RANK:
            raise CLIError(f"unknown bump level {level!r}")
        out[key.strip().lower()] = level
    return out


def current_version(args, rng: Dict[str, object]) -> Version:
    if args.current:
        return Version.parse(args.current)
    tag = rng.get("last_tag")
    if tag:
        text = str(tag)
        if args.tag_prefix and text.startswith(args.tag_prefix):
            text = text[len(args.tag_prefix):]
        try:
            return Version.parse(text)
        except CLIError as exc:
            raise CLIError(f"{exc}; tag {tag!r} is not a version, pass --current X.Y.Z") from exc
    return Version(0, 0, 0)


def cmd_range(args) -> int:
    print(json.dumps(resolve_range(args.to, args.from_ref, args.tag_pattern, tag_excludes=args.tag_exclude), indent=2))
    return 0


def cmd_lint(args) -> int:
    if args.input:
        subjects = [c.subject for c in read_input_commits(args.input)]
    else:
        rng = resolve_range(args.to, args.from_ref, args.tag_pattern, tag_excludes=args.tag_exclude)
        subjects = [c.subject for c in read_git_commits(rng["range"]) if c.parents < 2]  # type: ignore[arg-type]
    violations = [
        s for s in subjects
        if not (LINT_RE.match(s) or REVERT_RE.match(PR_SUFFIX_RE.sub("", s).strip()))
        or s.startswith(("fixup!", "squash!"))
    ]
    report = {"total": len(subjects), "valid": len(subjects) - len(violations), "invalid": len(violations),
              "violations": violations}
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(f"conventional commit lint: {report['valid']}/{report['total']} valid")
        for v in violations:
            print(f"  invalid: {v}")
    return 1 if (args.strict and violations) else 0


def cmd_next(args) -> int:
    rng, collected, _ = gather(args)
    commits: List[ParsedCommit] = collected["commits"]  # type: ignore[assignment]
    level = bump_level(commits, parse_overrides(args.type_bump))
    current = current_version(args, rng)
    nxt = next_version(current, level, args.prerelease, args.major_version_zero)
    result = {
        "range": rng.get("range"),
        "current": str(current),
        "bump": level,
        "next": str(nxt),
        "tag": f"{args.tag_prefix}{nxt}",
        "release_needed": str(nxt) != str(current),
        "breaking": [c.subject for c in commits if c.breaking],
        "features": [c.subject for c in commits if c.ctype == "feat" and not c.breaking],
        "commit_count": len(commits),
        "unparsed": collected["unparsed"],
    }
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(f"current {result['current']} -> next {result['next']} (bump: {level}, tag: {result['tag']})")
        if collected["unparsed"]:
            print(f"warning: {len(collected['unparsed'])} non-conventional commit(s) ignored; review them by hand")
    return 0


def cmd_notes(args) -> int:
    rng, collected, pr_author = gather(args)
    if not collected["commits"] and not (args.include_unconventional and collected["unparsed"]):
        raise CLIError(
            "no conventional commits in range"
            + (f" {rng.get('range')}" if rng.get("range") else "")
            + "; nothing to write (non-conventional commits: "
            + str(len(collected["unparsed"]))  # type: ignore[arg-type]
            + ")"
        )
    version = args.version.lstrip("v") if args.version != "Unreleased" else "Unreleased"
    repo_url = repo_url_from_remote() if args.repo_url == "auto" else args.repo_url
    prev = args.prev_ref or rng.get("from")
    new_ref = "HEAD" if version == "Unreleased" else f"{args.tag_prefix}{version}"
    link = compare_link(repo_url, prev if prev else None, new_ref) if repo_url else None  # type: ignore[arg-type]
    entry = build_entry(
        collected, version, args.date, include_internal=args.include_internal,
        include_unconventional=args.include_unconventional, with_contributors=args.contributors,
        pr_author=pr_author, link=link, overrides=parse_overrides(args.type_bump),
    )
    if args.format == "json":
        print(json.dumps(asdict(entry), indent=2))
    else:
        sys.stdout.write(render_markdown(entry))
    if entry.unparsed and not args.include_unconventional:
        sys.stderr.write(f"warning: {len(entry.unparsed)} non-conventional commit(s) not in the notes; see --format json\n")
    if args.write:
        write_changelog(Path(args.write), entry, replace=args.replace)
        sys.stderr.write(f"wrote {args.write}\n")
    return 0


def cmd_refs(args) -> int:
    excludes = list(args.exclude or [])
    hits_new = find_version_refs(args.version, excludes)
    result: Dict[str, object] = {"version": args.version.lstrip("v"), "hits": hits_new}
    code = 0
    if args.verify:
        if not args.old:
            raise CLIError("--verify needs --old <previous version>")
        hits_old = [h for h in find_version_refs(args.old, excludes) if h["kind"] not in ("changelog", "lockfile")]
        new_manifests = sorted({h["file"] for h in hits_new if h["kind"] == "manifest"})
        result.update({"old": args.old.lstrip("v"), "old_remaining": hits_old, "new_in_manifests": new_manifests})
        result["ok"] = not hits_old and bool(hits_new)
        code = 0 if result["ok"] else 1
    print(json.dumps(result, indent=2))
    return code


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Release helpers: range, lint, next, notes, refs.")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_range_args(p):
        p.add_argument("--to", default="HEAD", help="Release source ref (pin it; default HEAD)")
        p.add_argument("--from", dest="from_ref", help="Start ref (exclusive); default: last matching tag")
        p.add_argument("--tag-pattern", default="v*", help="Glob for release tags (default v*)")
        p.add_argument("--tag-exclude", action="append", default=[],
                       help="Glob of tags to skip when finding the last tag, e.g. '*-*' for pre-releases (repeatable)")

    def add_commit_args(p):
        add_range_args(p)
        p.add_argument("--input", help="File with commit subjects ('-' for stdin) instead of git")
        p.add_argument("--path", help="Only commits touching this path (monorepo package)")
        p.add_argument("--scope", help="Only commits with this conventional scope")
        p.add_argument("--tag-prefix", default="v", help="Tag prefix in front of the version (default v)")
        p.add_argument("--type-bump", action="append", default=[], help="Override, e.g. refactor=none")

    p = sub.add_parser("range", help="Resolve the release range")
    add_range_args(p)
    p.set_defaults(func=cmd_range)

    p = sub.add_parser("lint", help="Lint commit subjects")
    add_range_args(p)
    p.add_argument("--input")
    p.add_argument("--strict", action="store_true", help="Exit 1 when violations exist")
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.set_defaults(func=cmd_lint)

    p = sub.add_parser("next", help="Compute the next version")
    add_commit_args(p)
    p.add_argument("--current", help="Current version; default: from the last tag, else 0.0.0")
    p.add_argument("--prerelease", choices=["alpha", "beta", "rc"])
    p.add_argument("--major-version-zero", action="store_true", help="While 0.y.z, breaking changes bump minor")
    p.add_argument("--format", choices=["text", "json"], default="json")
    p.set_defaults(func=cmd_next)

    p = sub.add_parser("notes", help="Render a changelog entry")
    add_commit_args(p)
    p.add_argument("--version", default="Unreleased", help="Version label, e.g. 1.4.0 (default Unreleased)")
    p.add_argument("--date", default=_dt.date.today().isoformat(), help="Release date YYYY-MM-DD")
    p.add_argument("--repo-url", help="Repository web URL for compare links, or 'auto' (origin remote)")
    p.add_argument("--prev-ref", help="Previous tag for the compare link (default: range start)")
    p.add_argument("--include-internal", action="store_true", help="Add an Internal section (docs, ci, chore...)")
    p.add_argument("--include-unconventional", action="store_true", help="List non-conventional commits under Other")
    p.add_argument("--contributors", action="store_true", help="Add a Contributors section (names or @usernames, never e-mails)")
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p.add_argument("--write", help="Prepend the entry into this changelog file")
    p.add_argument("--replace", action="store_true", help="With --write: replace an existing section for this version")
    p.set_defaults(func=cmd_notes)

    p = sub.add_parser("refs", help="Find or verify version strings in tracked files")
    p.add_argument("--version", required=True)
    p.add_argument("--old", help="Previous version (for --verify)")
    p.add_argument("--verify", action="store_true", help="Exit 1 unless the old version is gone and the new one present")
    p.add_argument("--exclude", action="append", help="Glob of paths to skip (repeatable)")
    p.set_defaults(func=cmd_refs)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ExistsError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3
    except CLIError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
