# Workflow JSON format

## Only API format is executable

**API format** (required by `/prompt` and every script): top-level keys are string node IDs; each node has `class_type` and `inputs`.

```json
{
  "3": {"class_type": "KSampler",
        "inputs": {"seed": 156680208700286, "steps": 20, "cfg": 8, "sampler_name": "euler",
                   "scheduler": "normal", "denoise": 1.0,
                   "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["5", 0]},
        "_meta": {"title": "KSampler"}},
  "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "v1-5-pruned-emaonly.safetensors"}}
}
```

**Editor format** (the visual graph, top-level `nodes` and `links` arrays) cannot be submitted. Open it in the web UI and export with **Workflow → Export (API)** (older UIs: "Save (API Format)"). The scripts detect editor format and stop with that instruction. Most downloaded community workflows are editor format.

Some saved files wrap the workflow under `"prompt"` (the `/prompt` payload shape); `_common.unwrap_workflow()` accepts both.

## Literals and links

```json
"inputs": {"text": "a cat", "seed": 42, "clip": ["4", 1]}
```

`["4", 1]` is a link `[upstream_node_id, output_slot]`, i.e. wiring. Only literals are parameters. The injector refuses to overwrite a link with a literal and logs a warning.

## Common nodes and controllable fields

The full catalog is in `scripts/_common.py` (`PARAM_PATTERNS`, `MODEL_LOADERS`, `OUTPUT_NODES`).

| Purpose | Node class | Fields |
|---|---|---|
| Prompt | `CLIPTextEncode` | `text` |
| Prompt (SDXL) | `CLIPTextEncodeSDXL` | `text_g`, `text_l`, `width`, `height` |
| Prompt (Flux) | `CLIPTextEncodeFlux` | `clip_l`, `t5xxl`, `guidance` |
| Sampling | `KSampler` | `seed`, `steps`, `cfg`, `sampler_name`, `scheduler`, `denoise` |
| Sampling | `KSamplerAdvanced` | `noise_seed`, `steps`, `cfg`, `start_at_step`, `end_at_step` |
| Modern chain | `RandomNoise` / `BasicScheduler` / `KSamplerSelect` / `CFGGuider` | `noise_seed` / `steps`, `scheduler`, `denoise` / `sampler_name` / `cfg` |
| Flux shift | `ModelSamplingFlux` | `max_shift`, `base_shift`, `width`, `height` |
| Latent size | `EmptyLatentImage`, `EmptySD3LatentImage` | `width`, `height`, `batch_size` |
| Video latent | `EmptyHunyuanLatentVideo`, `EmptyMochiLatentVideo`, `EmptyLTXVLatentVideo` | `width`, `height`, `length` |
| Image input | `LoadImage` / `LoadImageMask` | `image` (server-side name after upload) / `image`, `channel` |
| Inpaint encode | `VAEEncodeForInpaint` | `grow_mask_by` |
| ControlNet | `ControlNetApplyAdvanced` | `strength`, `start_percent`, `end_percent` |
| IPAdapter (community pack) | `IPAdapterAdvanced` | `weight`, `start_at`, `end_at` |
| Save | `SaveImage` / `VHS_VideoCombine` | `filename_prefix` / `frame_rate`, `format`, `filename_prefix` |

Model loaders and their folders:

| Node class | Field | Folder |
|---|---|---|
| `CheckpointLoaderSimple` | `ckpt_name` | `checkpoints` |
| `LoraLoader` | `lora_name`, `strength_model`, `strength_clip` | `loras` |
| `VAELoader` | `vae_name` | `vae` |
| `ControlNetLoader` | `control_net_name` | `controlnet` |
| `CLIPLoader` / `DualCLIPLoader` / `TripleCLIPLoader` | `clip_name[1-3]` | `clip` (alias `text_encoders`) |
| `UNETLoader` | `unet_name` | `unet` (alias `diffusion_models`) |
| `UpscaleModelLoader` | `model_name` | `upscale_models` |
| `IPAdapterModelLoader` | `ipadapter_file` | `ipadapter` |
| `ADE_AnimateDiffLoaderWithContext` | `model_name`, `motion_scale` | `animatediff_models` |

Embeddings are referenced inside prompt text as `embedding:NAME` (optionally `embedding:NAME:1.2`); `extract_schema.py` and `check_deps.py` list them as dependencies.

## How the schema names parameters

1. **Prompt vs negative prompt:** traced from the sampler's `positive` / `negative` inputs back through Reroute and Primitive nodes to the text encoder; `_meta.title` words ("negative", "neg", "anti") are only a fallback.
2. **Seed:** `KSampler.seed`, `KSamplerAdvanced.noise_seed`, `RandomNoise.noise_seed`.
3. **Dimensions:** `Empty*Latent*.width/height`, multiples of 8.
4. **Steps / CFG:** steps 20-50 typical; CFG 5-15 typical. Flux uses `guidance`, not CFG.
5. **Model names:** must match an installed file exactly (case, extension).
6. **Denoise:** 0.0-1.0; 1.0 ignores the input image; 0.4-0.7 is the img2img sweet spot.
7. **Duplicates:** every duplicate gets the node-id suffix (`seed_3`, `seed_4`).

Manual injection, when you need it outside the scripts:

```python
import copy, json
wf = copy.deepcopy(json.load(open("workflow_api.json")))
wf["6"]["inputs"]["text"] = "a beautiful sunset"
wf["3"]["inputs"]["seed"] = 42
wf["5"]["inputs"]["width"], wf["5"]["inputs"]["height"] = 1024, 1024
```

## Output nodes

| Node | Output key | Content |
|---|---|---|
| `SaveImage` | `images` | `{filename, subfolder, type}` list |
| `PreviewImage` | `images` | temporary preview (not saved) |
| `VHS_VideoCombine` | `gifs` (older) or `videos` / `video` | video file refs |
| `SaveAudio` | `audio` | audio file refs |
| `SaveAnimatedWEBP` / `SaveAnimatedPNG` | `images` | animated images |
| `Save3D` / `SaveGLB` | `3d` | 3D asset refs |

After execution, outputs live under `/history/{prompt_id}` → `outputs` → `{node_id}` → `{key}`.
