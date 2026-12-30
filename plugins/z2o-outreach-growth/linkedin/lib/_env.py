"""Internal helper to load .env when python-dotenv is available.

z2o-outreach-growth change: upstream searched upward from the cwd and the bundle root
for a `.env`, which could pull an unrelated project's secrets into the process.
Here the only `.env` read is the one in the z2o-outreach-growth data folder
(`$AM_LINKEDIN_DATA/.env`, default `~/.config/z2o-outreach-growth/.env`). Variables
already in the environment always win.
"""
from __future__ import annotations

from pathlib import Path

_ENV_LOADED = False
_LOADED_PATHS: list[str] = []


def env_candidates() -> list[Path]:
    """Where `load_env` looks: only the z2o-outreach-growth data folder."""
    from .data_dir import data_dir

    return [data_dir() / ".env"]


def loaded_env_paths() -> list[str]:
    """The .env files `load_env` actually read (empty when python-dotenv is missing)."""
    return list(_LOADED_PATHS)


def find_unloaded_token_file(var_names=("PIXFARO_TOKEN", "PIXFARO_API_KEY")) -> str | None:
    """A .env in the data folder that DEFINES one of `var_names` while the
    variable is absent from the environment — the silent-manual-mode case
    (python-dotenv not installed). Returns the path to name in the message,
    or None."""
    import os

    if any(os.getenv(v) for v in var_names):
        return None
    for path in env_candidates():
        try:
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                stripped = line.strip()
                if stripped.startswith("#") or "=" not in stripped:
                    continue
                key, _, value = stripped.partition("=")
                if key.strip() in var_names and value.strip().strip("\"'"):
                    return str(path)
        except OSError:
            continue
    return None


def load_env(force: bool = False) -> None:
    """Load the data-folder .env if python-dotenv is installed.

    Safe no-op if python-dotenv is missing or the file does not exist,
    preserving zero-dependency operation. Existing environment variables are
    preserved.
    """
    global _ENV_LOADED
    if _ENV_LOADED and not force:
        return

    try:
        from dotenv import load_dotenv

        for env_path in env_candidates():
            if env_path.is_file():
                load_dotenv(env_path)
                _LOADED_PATHS.append(str(env_path))
    except (ImportError, ValueError):
        pass

    _ENV_LOADED = True


def utf8_stdio() -> None:
    """Make stdout and stderr UTF-8 when they are not already.

    On Windows a pipe or a redirected file defaults to the ANSI code page
    (cp1252 on most installs), which cannot encode the emoji and arrows in this
    bundle's messages. Agents capture output through a pipe, so this was the
    normal case, not an edge.

    A console, Linux and macOS are UTF-8 already and are left alone, as is any
    stream without `reconfigure` (a test's StringIO, a notebook).
    """
    import codecs
    import sys

    for stream in (sys.stdout, sys.stderr):
        encoding = getattr(stream, "encoding", None)
        if encoding and hasattr(stream, "reconfigure") and codecs.lookup(encoding).name != "utf-8":
            stream.reconfigure(encoding="utf-8")
