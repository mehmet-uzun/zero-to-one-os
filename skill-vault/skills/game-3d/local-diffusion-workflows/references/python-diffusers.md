# Serverless path: the Python diffusion library directly

Use when no workflow server is wanted or possible (scripted batch job, notebook, CI, a machine where the server will not install). Same models, no node graph. Requires `torch` with CUDA or MPS for usable speed.

## Install and minimal run

```bash
python3 -m pip install diffusers transformers accelerate torch   # in a virtualenv
```

```python
import torch
from diffusers import AutoPipelineForText2Image

device = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
dtype = torch.float16 if device != "cpu" else torch.float32
pipe = AutoPipelineForText2Image.from_pretrained(
    "stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=dtype, variant="fp16" if dtype == torch.float16 else None,
).to(device)

generator = torch.Generator(device="cpu").manual_seed(42)        # reproducible
image = pipe("a serene mountain lake at dawn, photorealistic",
             negative_prompt="blurry, low quality, watermark",
             num_inference_steps=30, guidance_scale=7.5,
             height=1024, width=1024, generator=generator).images[0]
image.save("out.png")
```

Key parameters: `num_inference_steps` (more = slower, usually better up to a plateau), `guidance_scale` (prompt adherence, 7-12 typical for SD-family), `height`/`width` (multiples of 8), `generator` (seed), `num_images_per_prompt` (batch).

## Scheduler choice

| Scheduler | Steps | Quality | Use |
|---|---|---|---|
| `EulerDiscreteScheduler` | 20-50 | Good | Default choice |
| `EulerAncestralDiscreteScheduler` | 20-50 | Good | More variation between seeds |
| `DPMSolverMultistepScheduler` | 15-25 | Excellent | Fast, high quality |
| `UniPCMultistepScheduler` | 15-25 | Excellent | Fast convergence |
| `DDIMScheduler` | 50-100 | Good | Deterministic, inversion work |
| `LCMScheduler` | 4-8 | Good | Very fast drafts (with an LCM adapter) |

```python
from diffusers import DPMSolverMultistepScheduler
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config)
image = pipe(prompt, num_inference_steps=20).images[0]
```

## Fast prototyping with a low-step adapter

Load a latent-consistency LoRA, switch to `LCMScheduler`, and generate in 4-8 steps with guidance near 1.0. Use it to explore composition and seeds, then re-render the keepers at full steps.

```python
from diffusers import LCMScheduler
pipe.load_lora_weights("latent-consistency/lcm-lora-sdxl")
pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config)
pipe.fuse_lora()
draft = pipe("a beautiful landscape", num_inference_steps=4, guidance_scale=1.0).images[0]
```

## Image-to-image and inpainting

```python
from diffusers import AutoPipelineForImage2Image, AutoPipelineForInpainting
from PIL import Image

i2i = AutoPipelineForImage2Image.from_pipe(pipe)          # reuses loaded weights
out = i2i("watercolor painting of the scene", image=Image.open("in.png").convert("RGB"),
          strength=0.6, num_inference_steps=30).images[0]  # strength ~ denoise: 0 keeps, 1 ignores input

inp = AutoPipelineForInpainting.from_pipe(pipe)
out = inp("a red car parked on the street", image=Image.open("photo.png").convert("RGB"),
          mask_image=Image.open("mask.png"), num_inference_steps=30).images[0]   # white = repaint
```

## LoRA adapters

```python
pipe.load_lora_weights("path/to/lora_dir", weight_name="style.safetensors", adapter_name="style")
pipe.set_adapters(["style"], adapter_weights=[0.8])
pipe.unload_lora_weights()
```

## Memory recipes (in order of cost)

| Problem | Fix |
|---|---|
| Out of memory loading or generating | `pipe.enable_model_cpu_offload()` (moves idle sub-models to CPU; small speed cost) instead of `.to("cuda")` |
| Still out of memory | `pipe.enable_sequential_cpu_offload()` (aggressive, much slower) |
| Peak memory in attention | `pipe.enable_attention_slicing()`; on recent torch, the built-in scaled-dot-product attention is already memory-efficient |
| Large images or batches at decode | `pipe.enable_vae_slicing()` and `pipe.enable_vae_tiling()` |
| Precision | `torch_dtype=torch.float16` (or `bfloat16` on recent NVIDIA GPUs) |
| Memory grows across a batch | After each image: `torch.cuda.empty_cache(); gc.collect()` |
| Loading a large model fails on RAM | `from_pretrained(..., low_cpu_mem_usage=True)` |
| Still too big | Fewer images per call, smaller size (512 for SD 1.5), or a smaller model |

## Troubleshooting

| Symptom | Check |
|---|---|
| Black or pure-noise images | dtype mismatch (keep the whole pipeline in one dtype), VAE in fp16 overflowing (load an fp16-fixed VAE or run the VAE in fp32), guidance far too high |
| Blurry output | Too few steps, wrong VAE, resolution far from the model's native size |
| Prompt ignored | Guidance too low, prompt too vague; move the subject to the front of the prompt |
| `CUDA error: no kernel image` or CUBLAS init errors | torch wheel built for a different CUDA version; reinstall torch for the installed driver |

Keep the pipeline's safety checker as the model ships it; do not disable it to "fix" black images.
