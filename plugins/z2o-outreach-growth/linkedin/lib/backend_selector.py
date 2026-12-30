"""Draft hand-off and optional read/image helpers for the z2o-outreach-growth plugin.

z2o-outreach-growth is draft-only. Upstream linkedin-skills could post, comment, react and reshare
on the user's behalf through a hosted API or a custom poster command;
that write path is removed here. Nothing in this module talks to LinkedIn or
to any publishing service. On approval a skill calls `draft_handoff()`, which
returns the final text plus manual steps; the user posts it themselves. A post
the user wants scheduled for a company page becomes a draft content item for
z2o-outreach-growth (`item_root` and `page`); the user approves it only in z2o-outreach-growth on
their own terminal or phone page. z2o-outreach-growth does not publish to a personal
LinkedIn profile.

Optional, paid, and off unless a token is set (data leaves the machine):
  - read layer:  Apify (`APIFY_TOKEN`) via `fetch_post()` / `ApifyClient`
  - image layer: Pixfaro (`PIXFARO_TOKEN`) via `illustrate()` and friends
"""
from __future__ import annotations
import datetime
import hashlib
import json
import os
import re
from typing import Any, Literal, Optional

from ._env import load_env

load_env()

HandoffKind = Literal["comment", "reply", "post", "reshare"]

SCHEDULE_NOTE = (
    "To schedule it for a company page instead, save it as an z2o-outreach-growth draft: call "
    "draft_handoff again with item_root=<content root> and page=<page handle>, run the review "
    "and mark-ready steps of social-content-system, then `social_queue.py ingest <item.json>`. "
    "You approve it only in z2o-outreach-growth on your own terminal or phone page. z2o-outreach-growth does not "
    "publish to a personal LinkedIn profile: a personal post stays yours to post by hand."
)
NOT_APPROVAL = "Moving the file, an approval.md or a chat 'yes' is not approval."
ITEM_ID = re.compile(r"^[a-z0-9][a-z0-9-]{2,79}$")


def active_backend() -> Literal["manual"]:
    """Always "manual": this plugin never publishes. Kept for upstream callers."""
    return "manual"


def manual_reshare_message(target_url: str, commentary: Optional[str]) -> str:
    """Copy-paste instructions for a reshare. The user reshares by hand."""
    thoughts = f"""

Paste this above the reshare ("Repost with your thoughts"):

```
{commentary}
```""" if commentary else ""
    return f"""Ready to reshare. On LinkedIn, open the post and click **Repost -> Repost with your thoughts**:{thoughts}

**Original post:** {target_url}

You reshare it yourself; nothing is sent automatically.
"""


def manual_mode_message(
    draft_text: str,
    target_url: str,
    kind: str = "comment",
    reaction_type: Optional[str] = None,
    media_urls: Optional[list] = None,
) -> str:
    """Format the approved draft for the user to post by hand."""
    lines = [
        f"Draft ready. Copy the text below and post it as a {kind} on LinkedIn yourself:",
        "",
        "```",
        draft_text,
        "```",
        "",
        f"**Target URL:** {target_url}",
    ]
    if reaction_type:
        lines.append(f"**Suggested reaction (apply it yourself):** `{reaction_type}`")
    if media_urls:
        lines.append("**Images to attach:** " + ", ".join(str(u) for u in media_urls))
    lines += ["", f"You send the {kind} yourself; nothing is sent automatically."]
    if kind == "post":
        lines += ["", SCHEDULE_NOTE]
    return "\n".join(lines)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "page"


def write_page_draft(item_root: str, page: str, draft_text: str, item_id: Optional[str] = None,
                     objective: Optional[str] = None, media_urls: Optional[list] = None) -> str:
    """Write a draft content item (status draft, connector z2o-outreach-growth) for a LinkedIn company page.

    Never publishes and never marks it ready: review, mark-ready and the z2o-outreach-growth ingest are
    separate steps, and approval happens only in z2o-outreach-growth on the account holder's own
    terminal or phone page. Refuses an existing item. Returns the item.json path.
    """
    if not page or not str(page).strip():
        raise ValueError("page (the company page handle) is required for an z2o-outreach-growth draft")
    iid = item_id or f"linkedin-{_slug(str(page))}-{hashlib.sha256(draft_text.encode('utf-8')).hexdigest()[:8]}"
    if not ITEM_ID.match(iid):
        raise ValueError("item_id must be kebab-case, 3-80 characters")
    at = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    item = {
        "schema_version": 1, "id": iid, "platform": "linkedin",
        "account": {"handle": str(page).strip(), "connector": "z2o-outreach-growth"},
        "format": "post", "objective": objective or "LinkedIn company page post",
        "copy": draft_text, "status": "draft", "approvals": [],
        "history": [{"from": None, "to": "draft", "at": at, "note": "created by z2o-outreach-growth draft_handoff"}],
    }
    if media_urls:
        item["notes"] = "Images to attach: " + ", ".join(str(u) for u in media_urls)
    folder = os.path.join(os.path.abspath(os.path.expanduser(item_root)), "items", iid)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "item.json")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(item, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return path


def draft_handoff(
    kind: HandoffKind,
    draft_text: str,
    target_url: str,
    **kwargs: Any,
) -> dict:
    """Return the approved draft as a manual hand-off. Never posts anything.

    Replaces the upstream publishing wrapper. Accepted extras: `reaction_type` (shown as a
    suggestion for comments and replies), `media_urls` (listed for posts).
    For a company page post, `item_root` (content root) plus `page` (page handle), and
    optionally `item_id` and `objective`, also write a draft content item for z2o-outreach-growth
    (`item_path` in the result; `item_error` if it could not be written). Without `page`
    nothing is written: z2o-outreach-growth does not publish to a personal profile.
    Other upstream kwargs (post_urn, platform_id, parent_comment, scheduled_time)
    are accepted and ignored so old call shapes do not crash.
    """
    if kind == "reshare":
        message = manual_reshare_message(target_url, draft_text or None)
    elif kind in ("comment", "reply", "post"):
        message = manual_mode_message(
            draft_text,
            target_url,
            kind=kind,
            reaction_type=kwargs.get("reaction_type") if kind != "post" else None,
            media_urls=kwargs.get("media_urls") if kind == "post" else None,
        )
    else:
        raise ValueError(f"unknown hand-off kind: {kind!r}")
    result = {"mode": "manual", "message": message, "item_path": None}
    if kind == "post" and kwargs.get("item_root") and kwargs.get("page"):
        try:
            path = write_page_draft(kwargs["item_root"], kwargs["page"], draft_text, kwargs.get("item_id"),
                                    kwargs.get("objective"), kwargs.get("media_urls"))
        except (OSError, ValueError) as exc:
            result["item_error"] = str(exc)
        else:
            result["item_path"] = path
            result["message"] = message.replace(SCHEDULE_NOTE, "").rstrip() + (
                f"\n\nSaved as an z2o-outreach-growth draft for the company page {kwargs['page']}: {path}\n"
                "Next: review and mark-ready (social-content-system), then "
                f"`social_queue.py ingest {path}`. You approve it only in z2o-outreach-growth on your own "
                "terminal or phone page. " + NOT_APPROVAL)
    return result


def fetch_post(url: str, **kwargs: Any) -> Optional[dict]:
    """Fetch a LinkedIn post body via Apify, or return None if unavailable.

    Skills should treat `None` as "ask the user to paste the post text".
    This keeps every skill's fetch path a single line:

        post = lib.fetch_post(url) or ask_user_to_paste(url)

    Args:
        url: Any LinkedIn post URL shape (activity / ugcPost / share).
        **kwargs: Forwarded to `ApifyClient.fetch_post` (e.g. `force_refresh`).

    Returns:
        Post payload dict on success, or None if `APIFY_TOKEN` is not set
        or the Apify call errors. Callers should fall back to user-paste.
    """
    if not os.getenv("APIFY_TOKEN"):
        return None
    try:
        from .apify_client import ApifyClient

        client = ApifyClient()
        return client.fetch_post(url, **kwargs)
    except Exception:
        # Network/auth failures collapse to the same "ask user to paste" path
        # as missing-token. Skills don't need to branch on the reason.
        return None

# ─────────────────────────────────────────────────────────────────
# IMAGE LAYER (Pixfaro, optional and paid) — alongside the read layer
# (Apify). Generate an illustration, get a hosted URL, list that URL in
# `draft_handoff("post", ..., media_urls=[url])` for the user to attach.
# ─────────────────────────────────────────────────────────────────

# Warn (don't block) when the prepaid balance drops below this, so a run
# doesn't silently drain the account.
LOW_BALANCE_USD = 1.00

# Cost-guard: these bill materially more per image. `illustrate`/`refine` never
# pick them on their own - the caller must ask by name.
PREMIUM_MODELS = {"gemini-pro-image", "gpt-5-image"}

# kind -> aspect_ratio (w:h). Callers can override with aspect_ratio=.
ILLUSTRATION_ASPECTS = {
    "post": "1:1",         # generic square feed image
    "square": "1:1",
    "portrait": "4:5",     # LinkedIn/IG feed portrait
    "carousel": "4:5",     # carousel/document slide
    "quote": "4:5",        # quote-card
    "wide": "16:9",        # link-preview / wide feed image
    "link": "16:9",
    "thumbnail": "16:9",   # YouTube thumbnail
    "landscape": "16:9",
    "story": "9:16",       # story / TikTok cover
    "cover": "9:16",
}


def image_backend() -> Literal["pixfaro", "manual"]:
    """`pixfaro` when PIXFARO_TOKEN (or PIXFARO_API_KEY) is set, else `manual`."""
    if os.getenv("PIXFARO_TOKEN") or os.getenv("PIXFARO_API_KEY"):
        return "pixfaro"
    return "manual"


def _unloaded_token_note() -> str:
    """The case that looked exactly like "no key": a .env in the expected place
    DOES define PIXFARO_TOKEN, but it never reached the environment (python-dotenv
    missing, or the process started elsewhere). Until now that user was told
    "get a key" — the step they had already done. Name the file and the fix
    instead of repeating the pitch."""
    from ._env import find_unloaded_token_file

    path = find_unloaded_token_file()
    if not path:
        return ""
    return (
        f"\n\n> **Your Pixfaro key is set but was not loaded.** `{path}` defines "
        "PIXFARO_TOKEN, yet it is not in the environment. Usually that means "
        "`python-dotenv` is not installed (`pip install python-dotenv`) or the "
        "agent started from a different folder. Fix that and try again - you do "
        "not need a new key.\n"
    )


def _verify_note() -> str:
    """One line telling the user how to prove the key works, from the same folder."""
    return (
        "\nAfter adding it, verify it from the plugin root with "
        "`python3 -c 'from lib import PixfaroClient; print(PixfaroClient().whoami())'` "
        "(calls Pixfaro's GET /v1/key)."
    )


_PIXFARO_CLIENT = None
_PIXFARO_CLIENT_KEY = None


def _pixfaro_client():
    """Lazily build and reuse ONE PixfaroClient, so its LRU cache and HTTP
    session persist across illustrate/refine/available_models calls (a fresh
    client per call would make the cache always miss and re-bill).

    Keyed on the active credential: if PIXFARO_TOKEN/PIXFARO_API_KEY changes at
    runtime (account switch, key rotation), the client - and its cache - is
    rebuilt so we never bill the old account or serve its cached images."""
    global _PIXFARO_CLIENT, _PIXFARO_CLIENT_KEY
    token = os.getenv("PIXFARO_TOKEN") or os.getenv("PIXFARO_API_KEY")
    if _PIXFARO_CLIENT is None or _PIXFARO_CLIENT_KEY != token:
        from .pixfaro_client import PixfaroClient

        _PIXFARO_CLIENT = PixfaroClient()
        _PIXFARO_CLIENT_KEY = token
    return _PIXFARO_CLIENT


def manual_illustration_message(prompt: str, aspect_ratio: str) -> str:
    """Shown when no Pixfaro key is set: hand the drafted prompt to the user."""
    return (
        "No Pixfaro key set, so I can't generate the image for you (nano-banana or any local tool works too).\n"
        f"Generate it yourself (any tool) at {aspect_ratio}, then paste the URL "
        "and I'll list it in the hand-off for you to attach.\n\n"
        "Image prompt:\n"
        f"{prompt}\n\n"
        "Optional (paid, the prompt is sent to Pixfaro): set "
        "`PIXFARO_TOKEN=pf_live_...` in the environment or in the z2o-outreach-growth "
        "data folder's `.env` to generate it in one step."
        + _verify_note()
        + _unloaded_token_note()
    )


def manual_edit_message(instruction: str) -> str:
    """Shown when no Pixfaro key is set and the user asks to edit an image."""
    return _unloaded_token_note().lstrip("\n") + (
        "No Pixfaro key set, so I can't edit the image for you.\n"
        "Re-generate or edit it yourself, then paste the new URL.\n\n"
        "Edit instruction:\n"
        f"{instruction}"
    )


def _image_result(data: dict, model: str) -> dict[str, Any]:
    """Shape a Pixfaro generate/edit response + attach the cost-guard flag."""
    balance = data.get("balance_after")
    low = False
    try:
        low = balance is not None and float(balance) < LOW_BALANCE_USD
    except (TypeError, ValueError):
        low = False
    return {
        "backend": "pixfaro",
        "url": data.get("url"),
        "id": data.get("id"),
        "cost": data.get("cost"),
        "model": model,
        "balance_after": balance,
        "low_balance": low,
        "premium": model in PREMIUM_MODELS,
    }


def illustrate(
    prompt: str,
    kind: str = "post",
    *,
    aspect_ratio: Optional[str] = None,
    model: Optional[str] = None,
    resolution: str = "1K",
    overlay: Optional[dict[str, Any]] = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Generate an illustration via the active image backend.

    On success with a Pixfaro key it returns the hosted URL, which you list in
    `draft_handoff("post", text, url, media_urls=[result["url"]])` for the user
    to attach by hand.

    Args:
        prompt: The image description (1-4000 chars).
        kind: Semantic size hint mapped via ILLUSTRATION_ASPECTS
            (post/portrait/carousel/quote/wide/thumbnail/story/cover).
        aspect_ratio: Explicit "w:h" override (wins over `kind`).
        model: Pixfaro model id. Defaults to nano-banana-2 (balanced). Use
            gemini-flash-lite for cheap high volume, gemini-pro-image for
            text-heavy premium (PREMIUM_MODELS bill more - ask before using).
        resolution: "1K" | "2K" | "4K".
        overlay: Pixel-exact branding composite {text|logo_id, position,
            opacity, font, color}. Feed brand fields from the Voice & Brand
            Profile so every asset is on-brand. Text here is crisp even on a
            cheap base model (it is composited, not model-generated).

    Returns:
        - pixfaro: {"backend": "pixfaro", "url", "id", "cost", "model",
          "balance_after", "low_balance"}. Keep `id` to `refine()` later.
        - manual:  {"backend": "manual", "message": <prompt block>}.
    """
    ar = aspect_ratio or ILLUSTRATION_ASPECTS.get(kind, "1:1")
    if image_backend() == "manual":
        return {"backend": "manual", "message": manual_illustration_message(prompt, ar)}

    client = _pixfaro_client()
    used_model = model or "nano-banana-2"
    data = client.generate(
        prompt,
        model=used_model,
        aspect_ratio=ar,
        resolution=resolution,
        overlay=overlay,
        force_refresh=kwargs.get("force_refresh", False),
    )
    return _image_result(data, used_model)


LINKEDIN_MAX_IMAGES = 10  # LinkedIn multi-image grid cap (swipeable carousels are API-unsupported)


def illustrate_set(prompts, **kwargs) -> list[dict[str, Any]]:
    """Generate several illustrations for a LinkedIn multi-image grid post.

    LinkedIn supports up to 10 images in one post (a grid layout, not a swipeable
    carousel). Pass 2-10 prompts; get back a list of `illustrate()` results in
    order. Collect the pixfaro URLs and attach them all in one publish:

        shots = illustrate_set([p1, p2, p3], kind="wide", overlay=brand)
        urls = [s["url"] for s in shots if s.get("url")]
        draft_handoff("post", text, target, media_urls=urls)

    Each item is a normal `illustrate()` dict (pixfaro or manual). `kwargs` are
    forwarded to every `illustrate()` call (kind, aspect_ratio, model, overlay,
    resolution). Note LinkedIn cannot mix images with video in one post.
    """
    prompts = list(prompts)
    if len(prompts) < 2:
        raise ValueError("illustrate_set is for a 2-10 image grid; use illustrate() for a single image")
    if len(prompts) > LINKEDIN_MAX_IMAGES:
        raise ValueError(f"LinkedIn allows at most {LINKEDIN_MAX_IMAGES} images per post")
    return [illustrate(p, **kwargs) for p in prompts]


def refine(
    image_id: str,
    instruction: str,
    *,
    model: Optional[str] = None,
    aspect_ratio: Optional[str] = None,
    resolution: Optional[str] = None,
    overlay: Optional[dict[str, Any]] = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Iteratively edit a prior illustration by its `id` (not URL).

    Pass the `id` returned by `illustrate()` (or a previous `refine()`) plus a
    natural-language `instruction` ("make the sky darker", "swap the headline").
    Cheaper and more on-brand than regenerating. Omit `aspect_ratio`/`resolution`
    to keep the source shape and billing tier.

    Returns the same shape as `illustrate()` (pixfaro) or a manual message.
    """
    if image_backend() == "manual":
        return {"backend": "manual", "message": manual_edit_message(instruction)}

    client = _pixfaro_client()
    used_model = model or "nano-banana-2"
    data = client.edit(
        image_id,
        instruction,
        model=used_model,
        aspect_ratio=aspect_ratio,
        resolution=resolution,
        overlay=overlay,
        force_refresh=kwargs.get("force_refresh", False),
    )
    return _image_result(data, used_model)


def available_models() -> Optional[list[dict[str, Any]]]:
    """Live Pixfaro model catalog (id, best_for, latency, price tiers).

    Returns None only in manual mode, where there is genuinely no catalog to
    show. A configured-but-failing key raises instead: an expired token and an
    absent one used to be indistinguishable here, both returning None, so the
    agent reported "no catalog" when the real answer was "your key is
    rejected". Callers wanting the old behaviour can catch PixfaroError.
    """
    if image_backend() == "manual":
        return None
    return _pixfaro_client().list_models()


# ─────────────────────────────────────────────────────────────────
# DESIGN TEMPLATES (Pixfaro renders) — typeset cards, not model art.
# A quote-card's text is HTML-typeset server-side, so it is pixel-crisp
# every time; use `card`/`quote_card` for text-led visuals and keep
# `illustrate` for scenes. Same result shape, same publish flow.
# ─────────────────────────────────────────────────────────────────


def manual_card_message(template: str, slots: dict[str, Any], size: str) -> str:
    """Shown when no Pixfaro key is set and the user asks for a card."""
    lines = "\n".join(f"  {k}: {v}" for k, v in slots.items())
    return (
        "No Pixfaro key set, so I can't render the card for you.\n"
        f"Make a {size} card yourself (any design tool) with this content, "
        "then paste the URL and I'll list it in the hand-off for you to attach.\n\n"
        f"Template: {template}\n{lines}\n\n"
        "Optional (paid, the content is sent to Pixfaro): set "
        "`PIXFARO_TOKEN=pf_live_...` in the environment or in the z2o-outreach-growth "
        "data folder's `.env` to render it in one step."
        + _verify_note()
        + _unloaded_token_note()
    )


def card(
    template: str,
    slots: dict[str, Any],
    *,
    size: Optional[str] = None,
    style: Optional[Any] = None,
    overlay: Optional[Any] = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Render a design template via the active image backend.

    The template analogue of `illustrate()`: returns the same result dict, so
    the URL is listed via `draft_handoff(..., media_urls=[r["url"]])`. Discover
    templates + slots with `available_templates()`.

    Args:
        template: Template id (e.g. "quote-card", "post-card").
        slots: Slot values keyed by slot name. Text slots `name`/`handle` and
            the `avatar` image slot accept "default" to pull from the account's
            Pixfaro brand identity.
        size: Template size id ("1:1", "4:5", "16:9", "og"); server default
            when omitted.
        style: "auto" (server rotates looks between calls), "brand", or an
            explicit {palette, font, layout, shadow} dict.
        overlay: Corner overlay dict as in `illustrate`, or "default" for the
            account's saved brand kit.
    """
    if image_backend() == "manual":
        return {"backend": "manual", "message": manual_card_message(template, slots, size or "1:1")}

    client = _pixfaro_client()
    data = client.render(
        template,
        slots,
        size=size,
        style=style,
        overlay=overlay,
        scale=kwargs.get("scale"),
        force_refresh=kwargs.get("force_refresh", False),
    )
    return _image_result(data, template)


def quote_card(
    quote: str,
    *,
    name: Optional[str] = None,
    handle: Optional[str] = None,
    avatar: Optional[str] = None,
    size: str = "1:1",
    style: Optional[Any] = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Render the pulled hook line as a typeset quote-card.

    Sugar over `card("quote-card", ...)` — the common LinkedIn case. Put the
    HOOK LINE here rather than into an `illustrate` prompt or overlay: the
    template typesets it, so long lines wrap and stay sharp.

    `name`/`handle`/`avatar` are optional attribution; pass "default" to pull
    them from the account's Pixfaro brand identity. `quote` is capped at 280
    chars by the template.
    """
    slots: dict[str, Any] = {"quote": quote}
    if name:
        slots["name"] = name
    if handle:
        slots["handle"] = handle
    if avatar:
        slots["avatar"] = avatar
    return card("quote-card", slots, size=size, style=style, **kwargs)


def available_templates() -> Optional[list[dict[str, Any]]]:
    """Live Pixfaro template catalog (id, slots, sizes, price), or None in
    manual mode / on error. The catalog endpoint is public and free."""
    if image_backend() == "manual":
        return None
    try:
        return _pixfaro_client().list_templates()
    except Exception:
        return None


def brand_logo(path: str, *, name: Optional[str] = None) -> dict[str, Any]:
    """One-time brand-logo upload; the returned `logo_id` makes `overlay`
    stamp a real logo instead of text.

    On success returns {"backend": "pixfaro", "logo": {"id": "logo_...", ...}}
    — save the id under "Logo" in the Voice & Brand Profile §6, then pass
    `overlay={"logo_id": ..., "position": ...}` to `illustrate`/`card`.

    Uploading needs a FULL-scope key; with a generate-scope key Pixfaro
    answers 403 and the returned message says to upload in the dashboard
    (pixfaro.com/dashboard) instead — generation keeps working either way.
    """
    if image_backend() == "manual":
        return {
            "backend": "manual",
            "message": (
                "No Pixfaro key set, so I can't upload the logo. "
                "Upload it in the Pixfaro dashboard, or set PIXFARO_TOKEN "
                "and retry."
            ),
        }

    from .pixfaro_client import PixfaroError

    client = _pixfaro_client()
    try:
        logo = client.upload_logo(path, name=name)
    except PixfaroError as e:
        if getattr(e, "status_code", None) == 403:
            return {
                "backend": "pixfaro",
                "error": "insufficient_scope",
                "message": (
                    "This PIXFARO_TOKEN is generate-scope, and logo upload needs "
                    "a full-scope key. Upload the logo once in the dashboard "
                    "(pixfaro.com/dashboard) and paste the logo_id into the "
                    "Voice & Brand Profile §6 — or switch to a full-scope key."
                ),
            }
        raise
    return {"backend": "pixfaro", "logo": logo}



if __name__ == "__main__":
    print(f"Publishing:    manual only (z2o-outreach-growth is draft-only)")
    print(f"Image backend: {image_backend()}")
    print()
    print(draft_handoff(
        "comment",
        "This is a great draft for LinkedIn.",
        "https://www.linkedin.com/posts/someone-activity-123",
        reaction_type="INTEREST",
    )["message"])
