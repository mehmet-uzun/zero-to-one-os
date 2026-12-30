---
name: local-diffusion-workflows
description: "Run open-source diffusion workflow JSON on a local GPU server: install missing nodes and models, check VRAM, img2img, inpaint masks, seed sweeps, offline batch generation. Yerel difüzyon sunucusu, iş akışı JSON'u çalıştır, eksik düğüm, tohum taraması."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Local diffusion workflows

Generate images (and optionally video, audio or 3D) offline on the user's own GPU with an open-source node-graph diffusion server (ComfyUI): check the hardware, install and launch the server, take a workflow in API format, expose its controllable parameters, install what it is missing, run it with injected parameters, and download the outputs safely.

## When to use

- The user wants free, offline, fully controlled generation: SD 1.5, SDXL, Flux, SD3, video models.
- Running a specific workflow JSON file, or chaining steps (txt2img → upscale → face fix).
- img2img, inpainting with a mask, ControlNet, LoRA, IPAdapter pipelines.
- Seed sweeps, parameter sweeps, or batches of variations.
- Managing the server: queue, missing custom nodes, model downloads, "why did my job fail".
- The `image-generate-edit` method picked the local backend.

## When not to use

- A one-off image where the host already has an image tool and offline control does not matter: use `image-generate-edit`.
- Banners, social posts, OG images with editable text: `banner-social-graphics`. Logos and icon sets: `logo-icon-identity`.
- Training or fine-tuning models.

## Requirements

- Python 3.10+. Scripts are standard library only; `requests` (better redirects and multipart upload, needed for `--input-image`) and `websocket-client` (live progress) are optional.
- The server and its official CLI `comfy-cli` (installed by `scripts/server_setup.sh` via an existing `comfy`, `uvx`, `pipx` or `pip --user`).
- A supported accelerator: NVIDIA with >= 6 GB VRAM (8 GB for SDXL, 12 GB+ for Flux and video), AMD with ROCm on Linux, or Apple Silicon with >= 16 GB unified memory (32 GB recommended). 25 GB+ free disk.
- Optional: a model-hub access token for gated models, read from `HF_TOKEN` / `CIVITAI_API_TOKEN` environment variables only.
- Optional and paid: the vendor's hosted cloud, used only when local hardware is insufficient and the user explicitly approves the cost (`$COMFY_CLOUD_API_KEY`, `--host <cloud base URL>`; see [references/rest-api.md](references/rest-api.md)).
- No server possible at all: the serverless Python path in [references/python-diffusers.md](references/python-diffusers.md).

All commands below run from this skill's folder (`scripts/...`, `workflows/...`).

## Architecture: two layers

| Layer | Tool | Does |
|---|---|---|
| 1. Lifecycle | `comfy-cli` ([references/cli.md](references/cli.md)) | install, launch/stop, custom nodes, model downloads |
| 2. Execution | REST/WebSocket API through `scripts/` ([references/rest-api.md](references/rest-api.md)) | parameter injection, submit, monitor, download |

The CLI has almost no workflow execution; the scripts fill that gap.

| Script | Purpose |
|---|---|
| `hardware_check.py` | GPU, VRAM, unified memory, RAM, disk → verdict `ok` / `marginal` / `insufficient` (exit 0/1/2) |
| `server_setup.sh` | hardware check → install CLI and server → launch on 127.0.0.1 → verify |
| `health_check.py` | CLI on PATH, server reachable, checkpoints present, optional workflow deps and smoke test |
| `extract_schema.py` | Controllable parameters, output nodes, model and embedding dependencies of a workflow |
| `check_deps.py` | Missing nodes, models, embeddings against the running server (read-only) |
| `auto_fix_deps.py` | Install missing registry nodes and models from a URL list (`--dry-run` first) |
| `run_workflow.py` | Inject params, upload inputs, submit, wait (poll or `--ws`), download outputs |
| `run_batch.py` | `--count N --randomize-seed` or `--sweep '{...}'` cartesian runs |
| `ws_monitor.py` | Live event viewer, optional preview-frame capture |
| `fetch_logs.py` | Traceback and status for a `prompt_id`, or the queue |
| `_common.py` | Shared transport, catalogs, path safety (not run directly) |

## Steps

1. **Detect what exists.**

   ```bash
   command -v comfy >/dev/null 2>&1 && echo "comfy-cli: installed"
   curl -s http://127.0.0.1:8188/system_stats >/dev/null && echo "server: running"
   python3 scripts/hardware_check.py            # add --json for machine output, --check-pytorch to probe torch
   ```

2. **Choose the path from the verdict.** Local is the default.

   | Verdict | Action |
   |---|---|
   | `ok` | Local install; use `comfy_cli_flag` from the report |
   | `marginal` | Local for light workflows (SD 1.5, careful SDXL); warn that Flux and video will be slow or fail |
   | `insufficient` | Show the report's `notes` verbatim and offer the options: lighter model, another machine, the serverless Python path, or (paid, explicit approval only) the hosted cloud. Do not install silently; `--force-local` only if the user insists |

   Other notes: `wsl: true` means confirm `nvidia-smi` works inside WSL2; `rosetta: true` means reinstall an ARM64 Python first. Platform fallbacks when the user prefers: Windows and macOS have a one-click desktop app, Windows a portable build, unsupported accelerators the manual install (links in the report's `install_urls`). For agents and headless machines the CLI path below is best.

3. **Install and launch.**

   ```bash
   bash scripts/server_setup.sh                   # auto flag from the hardware check
   bash scripts/server_setup.sh --m-series --port=8190 --workspace=/data/comfy
   python3 scripts/health_check.py                # verdict pass / warn / fail
   ```

   The server listens on 127.0.0.1 only. Then download at least one model ([references/cli.md](references/cli.md), starter table) with `comfy model download --url <https-url> --relative-path models/checkpoints`.

4. **Get a workflow in API format.** Sources: `workflows/` (SD 1.5, SDXL, Flux Dev, SDXL img2img, SDXL inpaint, 4x upscale, AnimateDiff, Wan video; see [workflows/README.md](workflows/README.md)), the web UI's **Workflow → Export (API)**, or community files (usually editor format: load in the UI and re-export). Editor format (top-level `nodes` and `links`) is rejected with that instruction. Starting from an official template: follow [references/template-integrity.md](references/template-integrity.md).

   A workflow is code: custom nodes execute Python. Read an untrusted workflow's node list before running it, as you would before running a script.

5. **See what is controllable.**

   ```bash
   python3 scripts/extract_schema.py workflow_api.json --summary-only
   python3 scripts/extract_schema.py workflow_api.json            # full: parameters, models, embeddings
   ```

   Parameter names (`prompt`, `negative_prompt`, `seed`, `steps`, `cfg`, `width`, `height`, `denoise`, `ckpt_name`, `lora_name`, ...) are what `--args` accepts. Duplicates get node suffixes (`seed_3`). Details: [references/workflow-format.md](references/workflow-format.md).

6. **Resolve dependencies.**

   ```bash
   python3 scripts/check_deps.py workflow_api.json                          # is_ready, missing_nodes/models/embeddings
   python3 scripts/auto_fix_deps.py workflow_api.json --dry-run --models-from-file urls.json
   ```

   `urls.json` maps exact file names to HTTPS download URLs (`{"sd_xl_base_1.0.safetensors": "https://..."}`); the script never guesses a URL. Show the dry-run plan (packages, models, sizes) to the user and run without `--dry-run` only after approval; restart the server after node installs. Nodes not on the registry get a search hint: review the repository before installing it through the manager.

7. **Run.**

   ```bash
   # text-to-image
   python3 scripts/run_workflow.py --workflow workflows/sdxl_txt2img.json \
     --args '{"prompt": "a lighthouse in a storm, cinematic", "seed": -1, "steps": 30}' --output-dir ./outputs

   # img2img: upload and inject in one step; denoise 0.4-0.7 keeps the composition
   python3 scripts/run_workflow.py --workflow workflows/sdxl_img2img.json \
     --input-image image=./photo.png --args '{"prompt": "watercolor", "denoise": 0.6}'

   # inpaint: white mask pixels are regenerated, black preserved
   python3 scripts/run_workflow.py --workflow workflows/sdxl_inpaint.json \
     --input-image image=./photo.png --input-image mask_image=./mask.png --args '{"prompt": "a flowerbed"}'
   ```

   `seed: -1` (or `--randomize-seed`) draws a fresh seed and logs it to stderr; record it for reproducibility. `--args @params.json` reads parameters from a file. Video workflows get a 900 s default timeout (`--timeout 1800` to extend); `--submit-only` returns the `prompt_id` immediately. Ctrl+C cancels the job on the server.

8. **Sweeps and batches.**

   ```bash
   python3 scripts/run_batch.py --workflow workflows/sdxl_txt2img.json --args '{"prompt": "abstract"}' \
     --count 8 --randomize-seed --output-dir ./outputs/batch
   python3 scripts/run_batch.py --workflow workflows/sdxl_txt2img.json --args '{"prompt": "abstract"}' \
     --sweep '{"seed": [1, 2, 3], "cfg": [5, 8]}' --output-dir ./outputs/sweep --continue-on-error
   ```

   Each run lands in `run_NNNN/`. A single local GPU runs one job at a time, so keep `--parallel 1` locally.

9. **Monitor and debug.**

   ```bash
   python3 scripts/ws_monitor.py --prompt-id <id> --previews ./previews   # needs websocket-client
   python3 scripts/fetch_logs.py <prompt_id>                              # traceback and status
   python3 scripts/fetch_logs.py --tail-queue
   curl -s -X POST http://127.0.0.1:8188/interrupt                         # stop the running job
   curl -s -X POST http://127.0.0.1:8188/free -H 'Content-Type: application/json' -d '{"unload_models": true, "free_memory": true}'
   ```

   | Symptom | Fix |
   |---|---|
   | `class_type not found` / missing node | `check_deps.py`, then approved `auto_fix_deps.py`, restart server |
   | Model not found | Name must match exactly (case, extension); `comfy model list` |
   | Out of memory | Smaller size, `batch_size` 1, fp8/fp16 model, `comfy launch -- --lowvram`, `/free` between jobs |
   | `node_errors` with dotted keys | Use `extra_info.input_name` literally ([references/template-integrity.md](references/template-integrity.md)) |
   | "no workspace found" | `comfy --workspace <path> ...` or `comfy set-default <path>` |
   | First `comfy` run hangs on a prompt | `comfy --skip-prompt tracking disable` |

10. **Present results.** The scripts print JSON with every output file (`file`, `node_id`, `type`). Report paths, the seed and key parameters used, and show the images; keep the workflow file and args next to the outputs so the run can be reproduced.

## Security notes

- Custom nodes and pickled model files (`.ckpt`, `.pt`, `.pth`, `.bin`) can execute code when loaded; two bundled examples reference such files (the AnimateDiff motion module, the upscaler), so take them only from the model's official hub page. Prefer registry nodes and `.safetensors`; review anything else before installing, and get approval.
- Keep the server on 127.0.0.1; `--listen 0.0.0.0` exposes code execution to the network.
- Output downloads are path-traversal safe and never overwrite (`_1`, `_2` suffixes) unless `--overwrite` is given.
- API keys only via environment variables. On redirects to another host the scripts drop `X-API-Key`, `Authorization` and `Cookie`. `auto_fix_deps.py` masks hub tokens in its logs; comfy-cli stores a token it receives in its config file.
- Partner API nodes (`--partner-key`) send data to a paid third party; ask first.

## Verification

- `hardware_check.py` verdict is `ok` or `marginal`, or the user explicitly chose another option.
- `python3 scripts/health_check.py --workflow <file>` returns `"verdict": "pass"` (server reachable, at least one checkpoint, workflow ready); optionally `--smoke-test` (submits and immediately cancels a tiny job).
- `check_deps.py` reports `"is_ready": true` before the real run.
- The run's JSON shows `"status": "success"` and the listed files exist in `--output-dir` with the expected dimensions.
- Script self-test (no server, no network; a stub replaces `comfy` for the setup script): `python3 -m unittest discover -s tests -v`.

## Pitfalls

1. Submitting editor-format JSON; export as API format.
2. Running before the server is up; `comfy launch --background` and wait for `/system_stats`.
3. Approximate model names; they are exact, case-sensitive, with extension.
4. Installing every suggested node pack without reading it; each is arbitrary code.
5. Reading `completed: true` as success; check `status_str == "error"` first (the scripts do).
6. Overwriting a link with a literal when editing JSON by hand; links are `[node_id, slot]` wiring.
7. Simplifying an official template; patch only the nodes the server names.
8. Free-form cloud fallback; the hosted cloud costs money and needs explicit approval every time.
9. Video timeouts at 300 s; the runner raises them automatically for known video nodes, otherwise pass `--timeout`.
10. Expecting `--parallel` to speed up a single local GPU; it only queues.

## References

- [references/cli.md](references/cli.md): every `comfy` command, starter models, model folders, config.
- [references/rest-api.md](references/rest-api.md): endpoints, WebSocket events, payload, hosted-cloud differences.
- [references/workflow-format.md](references/workflow-format.md): API vs editor format, node catalog, parameter heuristics, output nodes.
- [references/template-integrity.md](references/template-integrity.md): converting official templates, dotted keys, Reroute bypass, video re-encode.
- [references/python-diffusers.md](references/python-diffusers.md): serverless Python path, scheduler table, low-step drafts, memory recipes.
- [workflows/README.md](workflows/README.md): bundled example workflows and their model requirements.
