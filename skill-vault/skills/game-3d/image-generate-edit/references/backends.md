# Backends: selection, preflight, keys, cost and adapter notes

Provider details change quickly. Treat model names, limits and parameters below as notes recorded from the sources; confirm against the provider's live listing or documentation before relying on them.

## Contents

- Selection rules
- Capability matrix
- Preflight probe
- Matching backend to intent
- Parameter differences
- Keys and credentials
- Cost
- Async jobs, retries and refusals
- Adapter notes

## Selection rules

1. The preflight is an availability report, not a selector. Table order below is documentation order, not preference.
2. Choose from the user's requirements: quality bar, offline or privacy needs, transparency, legible text, reference images, budget, install cost.
3. Paid or metered APIs only when the credential is already present and the user consents, or the user explicitly asked. If several credentialed paid options exist, ask which one.
4. Missing capability: use the suggest template in SKILL.md once, then fall back.
5. Never switch model or provider silently, including after an error. Never downgrade to a weaker or older model without asking.
6. No capability at all: deliver prompt-only and say so.

## Capability matrix

| Kind | Examples | Requires | Cost | Offline | Notes |
|---|---|---|---|---|---|
| Host built-in image tool | The agent host's own generate/edit tool | Nothing | Host-covered | No | Edits usually need the image visible in the conversation first; copy outputs out of the tool's default folder for project use |
| Image MCP server | Gemini-based servers, multi-model gateway servers | Server installed, its own key | Metered by the server's provider | No | Often requires choosing an aspect ratio first; may keep session image history |
| Local node-graph diffusion server | See `local-diffusion-workflows` | GPU, weights | Free | Yes | Seeds reproducible, masks, img2img, batch |
| Local Python pipeline | `diffusers` with open weights | GPU, weights, Python packages | Free | Yes | Full control; slower setup |
| Local raster tools | Pillow, OpenCV, `rembg` background removal, upscalers | Python packages or binaries | Free | Yes | Cleanup, cutouts, compositing, export |
| Hosted HTTP APIs | OpenAI Images, OpenRouter Images, Google image models, Stability, Ideogram, Recraft, Replicate, fal, Luma, Black Forest Labs | API key | Metered or paid | No | Optional adapters; see notes below |

## Preflight probe

Prints only presence, never values:

```bash
python3 - <<'PY'
import importlib.util, os, shutil
for m in ("PIL", "cv2", "rembg", "diffusers"):
    print(f"python:{m}", "yes" if importlib.util.find_spec(m) else "no")
for b in ("comfy", "magick", "cwebp", "ffmpeg", "exiftool"):
    print(f"bin:{b}", "yes" if shutil.which(b) else "no")
for e in ("OPENAI_API_KEY", "OPENROUTER_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY",
          "GOOGLE_AI_API_KEY", "FAL_KEY", "REPLICATE_API_TOKEN", "STABILITY_API_KEY",
          "IDEOGRAM_API_KEY", "RECRAFT_API_KEY", "BFL_API_KEY", "LUMA_API_KEY"):
    print(f"env:{e}", "set" if os.environ.get(e) else "unset")
PY
```

Also list the session's tools: a built-in image tool, and any MCP server tool whose name or description says generate, edit or image. For a local server, run its health check (`local-diffusion-workflows`).

## Matching backend to intent

| Need | Prefer |
|---|---|
| Photorealism, general prompt adherence, native editing | Current top-tier general image models (built-in tool, Gemini-family, GPT-image-family) |
| Legible text inside the image | Models documented for typography (for example Ideogram or Recraft); still verify every character |
| Vector or SVG output | A vector-output model, or draw it in code |
| Brand or character consistency across many images | Multi-reference models; pass the approved anchor as a reference |
| Artistic or stylized exploration | Open diffusion models with styles, or art-focused hosted models |
| Cheap prompt iteration | Fast/lite model at low resolution, then render the final on the quality model |
| Offline, private, reproducible seeds | Local diffusion |
| Background removal | Native alpha model, chroma key + `remove_chroma_key.py`, or local `rembg` |

Vector-first for design systems: logos, icons and illustrations start as vectors and are rasterized last. Plan the chain generate -> background removal -> composite -> export; skipping cleanup is the most common visible defect.

## Parameter differences

- Models advertise different parameter sets and different allowed values. An unsupported value is rejected, not ignored.
- Validate against the live catalog or a dry run first; the dry run should cost nothing and print the request body.
- Common splits: `size` (`WIDTHxHEIGHT`) versus `aspect_ratio` + `resolution` tiers (`512`, `1K`, `2K`, `4K`); `quality` tiers on some families only; `background=transparent` only on some models; `seed` only on some; `n` capped per model (1 on several, up to 10 on others).
- Reference image counts have a minimum as well as a maximum (from 0 or 1 up to 16): for example one style-reference model requires 1-10 references and a design-layer model exactly 1, while others are text-only. Some providers bill each reference.
- A URL reference is fetched by the service: never pass a private or credential-bearing URL; send local bytes only after the user agrees to upload them.
- `n` is an upper bound: the provider may return fewer images, so count what came back.
- `seed` is not a reproducibility guarantee. For repeatable iteration keep model, provider, prompt and every parameter fixed, and re-render when any of them changes.
- The returned media type is authoritative: name files by it (a "PNG" request may come back as JPEG or SVG). It can also be missing: then inspect the file header instead of assuming a format from the file name.
- If an option is unsupported and the user did not require it, drop it and say so. If it is required (for example true transparency), ask before switching models.

## Keys and credentials

- Keys live in environment variables or an ignored `.env` file. Never hardcode them, never write them into prompts, manifests or logs.
- Never ask the user to paste a key in chat. Ask them to set it locally and confirm.
- Check presence without printing the value (the probe above, or a `--check-key` style flag that prints only set/unset).
- Missing key: print setup steps (where to create it, which variable to set) without echoing any value.
- A built-in host tool needs no API key; do not ask for one.

## Cost

- Per-image models have a fixed price per output; token-billed models scale with resolution (about 16x from 1K to 4K) and sometimes with input references.
- Estimate before batches and high resolutions: use the provider's estimator if it has one (some gateways expose `estimate_cost`), otherwise count x current unit price. Do not hard-code prices in scripts; store dated values if you keep a table.
- Billing on several gateways is all-or-nothing: a rejected request costs nothing; a completed one is billed in full. On bring-your-own-key accounts the reported cost may read 0 while the real cost sits in an upstream field; record the real figure. When a gateway reports both its own charge and an upstream inference cost, store them as two fields and do not add them, because they can overlap.
- Record the cost of every kept and discarded render in the manifest (`--status draft|rejected` for discarded ones) or in `IMAGE_COST_LEDGER`.

## Async jobs, retries and refusals

Some APIs return a job id to poll. Poll with a deadline and backoff; never loop forever:

```python
import json, time, urllib.error, urllib.request

def poll(url, headers, timeout_s=300, interval=3.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
                body = json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                time.sleep(interval)
                interval = min(interval * 2, 30)
                continue
            raise
        state = body.get("state") or body.get("status")
        if state in ("completed", "succeeded"):
            return body
        if state in ("failed", "error", "canceled"):
            raise RuntimeError(body.get("failure_reason") or state)
        time.sleep(interval)
    raise TimeoutError("generation did not finish in time")
```

- Retry only 429 and selected 5xx, a couple of times with backoff, and honor `Retry-After` when present. A 4xx is final: the request itself must change. Do not resend after a network error during a generation call: the outcome is unknown and the provider may already have billed it. Check the provider's activity or usage log first, then resend.
- 4xx codes mean different things, so do not treat them alike: 401 bad credential, 402 no credit or a spend limit reached, 403 permission, guardrail or moderation. A refusal does not always arrive with the same code.
- Refusals arrive as content-policy errors (often 400 or 403), not as bad images. Rephrase precisely.
- Generation can take from several seconds to minutes depending on model and resolution; allow a 300 s timeout for a single call.

## Adapter notes

### OpenAI Images API (optional, `OPENAI_API_KEY`)

- Endpoints: `POST /v1/images/generations`, `POST /v1/images/edits`. Response: `data[].b64_json`.
- Core parameters: `prompt`, `model`, `n` (1-10), `size`, `quality` (`low|medium|high|auto`), `background` (`transparent|opaque|auto`), `output_format` (`png|jpeg|webp`), `output_compression` (0-100, jpeg/webp), `moderation`.
- Edits: up to 16 input images; optional `mask` (same size and format as the first image, must have alpha, under 50 MB); masking is prompt-guided.
- Recorded constraints for `gpt-image-2`: size `auto` or `WIDTHxHEIGHT` with max edge <= 3840, both edges multiples of 16, long:short ratio <= 3:1, total pixels between 655,360 and 8,294,400; image inputs always high fidelity (do not send `input_fidelity`); `background=transparent` not supported, so use chroma key or ask before using a model that supports it. Transparency is advertised on `gpt-image-1` and the 2.5 family; never combine it with a JPEG output, and check the returned file for a real alpha channel when the output format is not selectable.
- Dated note (recorded 2026-10): `gpt-image-1` is scheduled to retire on 2026-10-23, and `gpt-image-1-mini` and `gpt-image-1.5` on 2026-12-01; the suggested replacements are `gpt-image-2.5-sunburst` and `gpt-image-2.5-flare`. Confirm against the provider's deprecation page before pinning a model name.
- Common sizes: `1024x1024`, `1536x1024`, `1024x1536`, `2048x2048`, `2048x1152`, `3840x2160`, `2160x3840`. Square is usually fastest. Use `low` quality for drafts and `medium`/`high` for finals, dense text and identity-sensitive edits.

### OpenRouter Images API (optional, `OPENROUTER_API_KEY`)

- One request shape for many image models: `POST https://openrouter.ai/api/v1/images` with `model`, `prompt`, optional `aspect_ratio`, `resolution`, `n`, `seed`, `input_references` (base64, URLs or data URLs).
- Listing models and inspecting one model's allowed values and pricing is free; validate there before billing. There is no `size` parameter; shape output with aspect ratio and resolution.
- `b64_json` is raw base64, not a data URL; `media_type` is the real format.
- An open-source CLI adapter with free `--list-models`, `--model-info` and `--dry-run` exists in the scientific-agent-skills repository (`skills/generate-image/scripts/generate_image.py`); use it only if the user wants that gateway.

### Gemini-based image MCP servers (optional, Google AI key)

- Typically: set the aspect ratio first (required), then generate or edit; edits accept a file path, `last`, or `history:N` to reuse earlier session images for character and style consistency.
- Valid ratios commonly include `1:1, 9:16, 16:9, 3:4, 4:3, 3:2, 2:3, 5:4, 4:5, 21:9`; resolution tiers `512`, `1K`, `2K`, `4K` depending on the model.

### fal MCP (optional, `FAL_KEY`)

- Tools to discover (`search`, `find`, `models`), run (`generate`), poll (`status`, `result`), `cancel`, `upload` input images, and `estimate_cost` before running.
- Use `seed` for reproducible iteration; iterate on a fast model, switch to the high-fidelity one for finals.

### Async APIs such as Luma (optional, `LUMA_API_KEY`)

- Submit, receive a generation id, poll its state until `completed` or `failed` (use the bounded poll above), then download the image URL.
- Reference weights (style or modify reference, 0.0-1.0) control how strongly a reference applies.

### Local diffusion

- Use `local-diffusion-workflows` to check hardware, run workflow JSON with injected parameters (prompt, seed, size, denoise, mask) and download outputs.
- Keep seeds and prompts in the manifest so variations are reproducible.
