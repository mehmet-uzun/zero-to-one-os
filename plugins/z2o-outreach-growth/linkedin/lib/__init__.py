"""Shared helpers for LinkedIn Skills.

Public surface (everything in `__all__`) is what skills import. Internal
utilities (e.g., `build_parent_comment_urn`) remain importable from their
submodules but are not re-exported here.

z2o-outreach-growth: draft-only. Upstream `publish`, `unpublish`, `repost` and the
Publora client are removed; `draft_handoff` returns the approved text for the
user to post by hand. Personal files live in the data folder (`data_dir`).
"""
from ._env import load_env, utf8_stdio
from .url_parser import parse_linkedin_url
from .approval import render_approval_card
from .data_dir import data_dir, data_file, ensure as ensure_data_file

load_env()
# Approval messages carry emoji; a Windows pipe cannot print them otherwise.
utf8_stdio()

from .backend_selector import (
    active_backend,
    image_backend,
    manual_mode_message,
    draft_handoff,
    fetch_post,
    illustrate,
    illustrate_set,
    refine,
    available_models,
    card,
    quote_card,
    available_templates,
    brand_logo,
)

# The two HTTP clients import `requests`, which manual-tier users are not
# required to install. Load them on first attribute access (PEP 562) so
# `import lib` keeps working with no dependencies at all.
_LAZY_CLIENTS = {
    "ApifyClient": "apify_client",
    "ApifyError": "apify_client",
    "PixfaroClient": "pixfaro_client",
    "PixfaroError": "pixfaro_client",
}


def __getattr__(name: str):
    module = _LAZY_CLIENTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    value = getattr(import_module(f".{module}", __name__), name)
    globals()[name] = value
    return value


__all__ = [
    "parse_linkedin_url",
    "ApifyClient",
    "ApifyError",
    "PixfaroClient",
    "PixfaroError",
    "render_approval_card",
    "active_backend",
    "image_backend",
    "manual_mode_message",
    "draft_handoff",
    "data_dir",
    "data_file",
    "ensure_data_file",
    "fetch_post",
    "illustrate",
    "illustrate_set",
    "refine",
    "available_models",
    "card",
    "quote_card",
    "available_templates",
    "brand_logo",
]
