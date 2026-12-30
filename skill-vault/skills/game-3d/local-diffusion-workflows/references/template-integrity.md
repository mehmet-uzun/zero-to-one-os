# Converting official templates to API format

Use this when starting from the official workflow-template package that ships with the server (editor format). The conversion has subtle traps that produce hard-to-read validation errors.

## Where the templates are

The package lives inside the server's Python environment, for example `<install>/.venv/lib/python3.*/site-packages/comfyui_workflow_templates_*/templates/`. Find it once:

```bash
comfy --workspace <ws> run-python -c "import comfyui_workflow_templates, pathlib; print(pathlib.Path(comfyui_workflow_templates.__file__).parent / 'templates')"
```

Templates are editor format: `nodes` / `links` inside `data['definitions']['subgraphs'][0]`. Convert them to a `node_id -> {class_type, inputs}` mapping before submitting.

## Rule 1: keep the template as close to the original as possible

- Never strip, simplify or "minimize" nodes. Dual-pass pipelines, LoRA chains, distilled sigmas and conditioning paths are intentional; removing them breaks quality.
- If an image-dependent path exists but the task is text-only, leave it wired with its bypass toggle enabled instead of deleting nodes.
- Change only prompt text, seed, and dimensions when explicitly requested.

| Never change | Why |
|---|---|
| Node topology | Designed for the specific model |
| Sigma values | Tuned for the model and sampler |
| LoRA or distilled paths | Required for quality even if they look unused |
| Model parameters (cfg, steps, shifts) | Model-specific |
| Conditioning chains (zero-out, crop guides) | Required for correct conditioning |
| Pass-through wiring | Bypass nodes; do not remove them |

## Rule 2: server validation errors are the source of truth

```json
{"node_errors": {"238": {"errors": [{"message": "Required input is missing", "details": "width",
  "extra_info": {"input_name": "resize_type.width"}}]}}}
```

`extra_info.input_name` is the exact JSON key the server wants. Use it literally; `values.a` or `resize_type.width` are real key names, not something to flatten.

## Rule 3: patch the failing nodes, do not regenerate

Regenerating from the template reintroduces the same bugs. Submit once, read the exact key names from the error, patch only those nodes in the file on disk, resubmit.

## Reroute nodes: bypass, do not delete blindly

Servers usually have no `Reroute` node type. For each Reroute:

1. Find what feeds it: links whose `target_id` is the Reroute.
2. Replace every input that references the Reroute with `[source_node_id, source_slot]`.
3. Remove the Reroute from the API mapping.

Watch the slot index. `CheckpointLoaderSimple` outputs MODEL at slot 0, CLIP at 1, VAE at 2: a VAE input rewired to `["236", 0]` fails with a type mismatch; `["236", 2]` is correct.

## Dynamic-input nodes keep dotted keys

```json
{"class_type": "ComfyMathExpression",
 "inputs": {"expression": "a/2", "values.a": ["257", 0]}}
```

```json
{"class_type": "ResizeImageMaskNode",
 "inputs": {"input": ["276", 0], "scale_method": "lanczos", "resize_type": "scale dimensions",
            "resize_type.width": 1920, "resize_type.height": 1088, "resize_type.crop": "center"}}
```

Autogrow (`values.a`, `values.b`) and dynamic-combo (`resize_type.width`) inputs stay as dotted JSON keys. Do not nest them (`{"values": {"a": ...}}`) or flatten them (`"width"`). `scale_method` options: `nearest-exact`, `bilinear`, `area`, `bicubic`, `lanczos`.

## Conversion recipe

1. Load the template from the installed package path.
2. Parse `data['definitions']['subgraphs'][0]`.
3. For each node except Reroute: resolve linked inputs from the subgraph's `links`, map `widgets_values` to input names, keep dotted names as they are.
4. Bypass Reroutes as above.
5. Change only prompt text, seed and user-requested parameters.
6. Add a `SaveVideo` terminal node if the template ends at `CreateVideo`.
7. Submit, read errors, patch the named nodes, resubmit.

## Local limits seen with large video templates

- 1920x1080 video templates with an upscaler pass can exceed even 32 GB-class GPUs; render 1280x720 locally.
- Probe `/object_info/<node>` on the local server to see a node's inputs before building a workflow around it.

## Re-encoding generated video for wide compatibility

Generated MP4s often use `yuv444p`, which many players and chat apps reject. Re-encode:

```bash
ffmpeg -y -i input.mp4 -c:v libx264 -profile:v main -preset medium -crf 13 -pix_fmt yuv420p \
  -c:a aac -b:a 192k output.mp4
```

`-pix_fmt yuv420p` is the compatibility fix; `-crf 13` keeps quality high (the default 23 is visibly lossy). To crossfade several clips, chain `xfade` (video) and `acrossfade` (audio):

```bash
ffmpeg -y -i a.mp4 -i b.mp4 -i c.mp4 -filter_complex \
 "[0:v][1:v]xfade=transition=fade:duration=1:offset=3.04[v1];[v1][2:v]xfade=transition=fade:duration=1:offset=6.08[vout];[0:a][1:a]acrossfade=duration=1:c1=tri:c2=tri[a1];[a1][2:a]acrossfade=duration=1:c1=tri:c2=tri[aout]" \
 -map "[vout]" -map "[aout]" -c:v libx264 -profile:v main -crf 13 -pix_fmt yuv420p -c:a aac -b:a 192k output.mp4
```

For equal-length clips, offset of crossfade N (0-based) = `(N+1) x (clip_duration - overlap)`; the example assumes 4.04 s clips and a 1 s overlap. Read real clip lengths with `ffprobe -v error -show_entries format=duration -of csv=p=0 a.mp4`.
