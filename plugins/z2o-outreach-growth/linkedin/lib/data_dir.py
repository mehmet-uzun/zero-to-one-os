"""Where z2o-outreach-growth keeps personal files (added for z2o-outreach-growth, not upstream).

Voice profile, Story Bank and an optional `.env` are personal data. They never
live inside the plugin directory (which is a shared, versioned checkout). They
live in one per-user folder:

    $AM_LINKEDIN_DATA            if set (absolute or ~ path, outside any git working tree)
    ~/.config/z2o-outreach-growth/       otherwise

The plugin ships blank templates in `references/`. `ensure()` copies a template
into the data folder the first time a skill needs it; after that the skill reads
and writes only the copy in the data folder.

CLI:
    python3 "${CLAUDE_PLUGIN_ROOT}/scripts/data_path.py"        print the data folder and file paths
    python3 "${CLAUDE_PLUGIN_ROOT}/scripts/data_path.py" init   create the folder and copy blank templates
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = PLUGIN_ROOT / "references"
PERSONAL_FILES = ("voice-profile.md", "story-bank.md")


def git_worktree(path: Path) -> Path | None:
    """The git working tree that contains `path` (a `.git` entry in it or a parent), or None."""
    for p in (path, *path.parents):
        if os.path.lexists(p / ".git"):
            return p
    return None


def data_dir() -> Path:
    """The per-user data folder. Never inside the plugin directory or any git checkout.

    The running plugin may be an installed cache copy, so a check against
    PLUGIN_ROOT alone does not protect the versioned source checkout; any git
    working tree is refused for an explicit AM_LINKEDIN_DATA. A relative value
    is refused because it would resolve inside whatever repo the cwd is.
    """
    raw = os.environ.get("AM_LINKEDIN_DATA")
    if raw:
        given = Path(raw).expanduser()
        if not given.is_absolute():
            raise ValueError(f"AM_LINKEDIN_DATA must be an absolute path (or start with ~): {raw}")
        path = given.resolve()
    else:
        path = (Path.home() / ".config" / "z2o-outreach-growth").resolve()
    try:
        path.relative_to(PLUGIN_ROOT)
    except ValueError:
        pass
    else:
        raise ValueError(f"AM_LINKEDIN_DATA must point outside the plugin directory: {path}")
    repo = git_worktree(path) if raw else None
    if repo is not None:
        raise ValueError(f"AM_LINKEDIN_DATA must point outside any git working tree (found {repo}): {path}")
    return path


def data_file(name: str) -> Path:
    """Path of a personal file in the data folder (it may not exist yet)."""
    if name not in PERSONAL_FILES and name != ".env":
        raise ValueError(f"not a personal file: {name}")
    return data_dir() / name


def ensure(name: str) -> Path:
    """Return the data-folder copy of `name`, creating it from the template once."""
    target = data_file(name)
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(target.parent, 0o700)
        except OSError:
            pass
        template = TEMPLATES / name
        if template.is_file():
            shutil.copyfile(template, target)
            try:
                os.chmod(target, 0o600)
            except OSError:
                pass
    return target


def _main(argv: list[str]) -> int:
    if argv[:1] == ["init"]:
        paths = {n: str(ensure(n)) for n in PERSONAL_FILES}
    else:
        paths = {n: str(data_file(n)) for n in PERSONAL_FILES}
    print(json.dumps({"data_dir": str(data_dir()), "files": paths}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
