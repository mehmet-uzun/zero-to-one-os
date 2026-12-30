# comfy-cli reference (layer 1: install, lifecycle, nodes, models)

The official CLI manages installation, the server process, custom nodes and models. It has only minimal workflow execution; use the skill's scripts for that.

## Install the CLI

Order of preference:

```bash
pipx install comfy-cli              # isolated environment (recommended)
uvx --from comfy-cli comfy --help   # no install, runs through uv
python3 -m pip install --user comfy-cli   # fallback; fails on externally managed Pythons, use pipx then
```

`scripts/server_setup.sh` picks the first available method. Disable the analytics prompt non-interactively before first use:

```bash
comfy --skip-prompt tracking disable
```

## Global options

| Option | Description |
|---|---|
| `--workspace <path>` | Target a specific install |
| `--recent` | Use the most recently used workspace |
| `--here` | Use the current directory as workspace |
| `--skip-prompt` | No interactive prompts (defaults) |
| `-v` / `--version` | Print version |

Workspace resolution order: `--workspace`, `--recent`, `--here`, `comfy set-default` path, most recently used, then the default location (`~/comfy/ComfyUI` on Linux, `~/Documents/comfy/ComfyUI` on macOS and Windows).

## Lifecycle

```bash
comfy --skip-prompt install --nvidia              # NVIDIA (CUDA)
comfy --skip-prompt install --amd                 # AMD (ROCm, Linux)
comfy --skip-prompt install --m-series            # Apple Silicon (MPS)
comfy --skip-prompt install --cpu                 # CPU only (very slow)
comfy --skip-prompt install --nvidia --fast-deps  # uv-based dependency resolution
comfy --workspace /data/comfy install --nvidia    # custom location
```

| Install option | Description |
|---|---|
| `--cuda-version` | 11.8, 12.1, 12.4, 12.6, 12.8, 12.9, 13.0 |
| `--rocm-version` | 6.1, 6.2, 6.3, 7.0, 7.1 |
| `--fast-deps` | uv-based dependency resolution |
| `--skip-manager` | Do not install ComfyUI-Manager |
| `--skip-torch-or-directml` | Skip the PyTorch install |
| `--version <ver>` / `--commit <hash>` | Pin a release or commit |
| `--restore` | Restore dependencies of an existing install |

```bash
comfy launch --background                        # background server on 127.0.0.1:8188
comfy launch --background -- --port 8190         # custom port
comfy launch -- --lowvram                        # 6 GB cards
comfy launch -- --cpu                            # force CPU
comfy stop
comfy which                                      # show the targeted workspace
comfy set-default /path/to/ComfyUI
comfy update                                     # update core
```

Extra server args after `--`: `--port`, `--lowvram`, `--novram`, `--cpu`, `--fp16-vae`, `--force-fp32`, `--disable-cuda-malloc`. `--listen 0.0.0.0` exposes the server (and its custom-node code execution) to the network; do not use it unless the user asks and the network is trusted.

`comfy run --workflow w.json` submits a raw workflow without parameter injection or output download; prefer `scripts/run_workflow.py`.

## Custom nodes

Custom nodes are third-party Python that runs inside the server. Install only what a workflow needs, from the registry where possible, and show the list to the user first.

```bash
comfy node show installed
comfy node simple-show installed
comfy node install <package>                     # registry slug, e.g. comfyui-videohelpersuite
comfy node install <package> --uv-compile        # Manager v4.1+ unified resolver
comfy node uninstall <package>
comfy node update <package> | all
comfy node enable <package> | disable <package>
comfy node fix <package>                         # repair broken dependencies
comfy node install-deps --workflow=workflow.json # everything a workflow needs
comfy node deps-in-workflow --workflow=w.json --output=deps.json
comfy node save-snapshot                         # before risky changes
comfy node restore-snapshot <file>
comfy node bisect start | good | bad | reset     # binary-search a broken node
```

| Dependency flag | Description |
|---|---|
| `--fast-deps` | comfy-cli uv resolver |
| `--uv-compile` | Manager v4.1+ unified resolver (recommended) |
| `--no-deps` | Skip dependency install |

Make the unified resolver the default: `comfy manager uv-compile-default true`. Restart the server after installing nodes (`comfy stop && comfy launch --background`).

## Models

```bash
comfy model list
comfy model list --relative-path models/checkpoints
comfy model download --url <https-url> --relative-path models/checkpoints
comfy model download --url <https-url> --relative-path models/loras --filename custom_name.safetensors
comfy model remove --relative-path models/checkpoints --model-names "model.safetensors"
```

| Option | Description |
|---|---|
| `--url` | Direct HTTPS download URL from a model hub |
| `--relative-path` | Folder under the workspace (`models/checkpoints`, `models/loras`, ...) |
| `--filename` | Save name; must match the workflow exactly |
| `--set-hf-api-token`, `--set-civitai-api-token` | Persist a hub token in comfy-cli's config (gated models) |
| `--downloader` | `httpx` (default) or `aria2` |

Starter models (official hub pages; check each model's license before use):

| Model | Size | Folder | URL |
|---|---|---|---|
| SD 1.5 (6 GB cards) | ~4 GB | `models/checkpoints` | `https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5/resolve/main/v1-5-pruned-emaonly.safetensors` |
| SDXL base | ~6.5 GB | `models/checkpoints` | `https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/resolve/main/sd_xl_base_1.0.safetensors` |
| Flux Dev fp8 | ~12 GB | `models/checkpoints` | `https://huggingface.co/Comfy-Org/flux1-dev/resolve/main/flux1-dev-fp8.safetensors` |

Model safety: prefer `.safetensors`. Pickle-based `.ckpt`, `.pt`, `.pth` and `.bin` files can execute code when loaded; accept them only from sources the user trusts.

Standard model folders:

```
models/
├── checkpoints/        full model files
├── loras/              LoRA adapters
├── vae/                VAE models
├── controlnet/         ControlNet models
├── clip/ (text_encoders/)        CLIP / T5 text encoders
├── clip_vision/        CLIP vision encoders
├── upscale_models/     ESRGAN-class upscalers
├── embeddings/         textual inversion embeddings
├── unet/ (diffusion_models/)     standalone diffusion weights (Flux, SD3, Wan)
├── animatediff_models/ motion modules
├── ipadapter/          IPAdapter weights
└── style_models/       style adapters
```

## Manager settings

```bash
comfy manager disable-gui        # API-only
comfy manager enable-gui
comfy manager uv-compile-default true
```

## Configuration file

| OS | Path |
|---|---|
| Linux | `~/.config/comfy-cli/config.ini` |
| macOS | `~/Library/Application Support/comfy-cli/config.ini` |
| Windows | `~/AppData/Local/comfy-cli/config.ini` |

It stores default and recent workspace, background server PID, hub tokens, manager GUI mode and launch extras. Treat it as a secret-bearing file.

## Discovery

- Custom-node registry: `https://registry.comfy.org/`
- Models: public model hubs; read the license and prefer safetensors.
