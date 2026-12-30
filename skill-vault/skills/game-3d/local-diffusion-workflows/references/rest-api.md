# REST and WebSocket API (layer 2: execution)

The scripts wrap these endpoints; use them directly only for one-off queries. Local server base URL: `http://127.0.0.1:8188` (no auth by default).

## Submit and track

```bash
# Submit (wrap the API-format workflow under "prompt")
python3 -c 'import json,uuid,sys; print(json.dumps({"prompt": json.load(open(sys.argv[1])), "client_id": str(uuid.uuid4())}))' workflow_api.json \
  | curl -s -X POST http://127.0.0.1:8188/prompt -H 'Content-Type: application/json' -d @-
# → {"prompt_id": "abc-123", "number": 1, "node_errors": {}}

curl -s http://127.0.0.1:8188/history/abc-123      # one job
curl -s http://127.0.0.1:8188/history              # all jobs
```

A non-empty `node_errors` means validation failed (missing node, bad input). History entry shape:

```json
{"<prompt_id>": {"prompt": [], "outputs": {"<node_id>": {"images": []}},
  "status": {"status_str": "success | error", "completed": true,
             "messages": [["execution_start", {}], ["execution_error", {}]]}}}
```

Check `status_str == "error"` before `completed`: both can be true for a failed run.

## Upload inputs and download outputs

```bash
curl -s -X POST http://127.0.0.1:8188/upload/image -F "image=@photo.png" -F "type=input" -F "overwrite=true"
# → {"name": "photo.png", "subfolder": "", "type": "input"}

curl -s -X POST http://127.0.0.1:8188/upload/mask -F "image=@mask.png" -F "type=input" \
  -F 'original_ref={"filename":"photo.png","subfolder":"","type":"input"}'

curl -s "http://127.0.0.1:8188/view?filename=ComfyUI_00001_.png&subfolder=&type=output" -o output.png
```

Server-supplied file names can contain `../`; `run_workflow.py` writes through `safe_path_join` and refuses anything outside `--output-dir`. Keep that protection when downloading by hand.

## Discovery, queue, system

```bash
curl -s http://127.0.0.1:8188/object_info | python3 -m json.tool   # all node types and inputs
curl -s http://127.0.0.1:8188/object_info/KSampler                 # one node
curl -s http://127.0.0.1:8188/models/checkpoints                   # installed models per folder
curl -s http://127.0.0.1:8188/embeddings
curl -s http://127.0.0.1:8188/queue
curl -s -X POST http://127.0.0.1:8188/queue -H 'Content-Type: application/json' -d '{"clear": true}'          # drop pending
curl -s -X POST http://127.0.0.1:8188/queue -H 'Content-Type: application/json' -d '{"delete": ["<id>"]}'
curl -s -X POST http://127.0.0.1:8188/interrupt                                                                # stop running job
curl -s http://127.0.0.1:8188/system_stats                                                                     # VRAM, RAM, version
curl -s -X POST http://127.0.0.1:8188/free -H 'Content-Type: application/json' -d '{"unload_models": true, "free_memory": true}'
```

## WebSocket events

Connect to `ws://127.0.0.1:8188/ws?clientId=<uuid>` (use the same `client_id` you submitted with). `scripts/ws_monitor.py` prints these and can save preview frames.

| Type | When | Key fields |
|---|---|---|
| `status` | Queue change | `status.exec_info.queue_remaining` |
| `notification` | Human-readable status string | `value` |
| `execution_start` | Workflow begins | `prompt_id` |
| `executing` | Node running; `node: null` marks the end of a local run | `node`, `prompt_id` |
| `progress` | Sampling steps | `node`, `value`, `max` |
| `progress_state` | Extended per-node progress | `nodes` |
| `executed` | Node output ready | `node`, `output` |
| `execution_cached` | Nodes skipped from cache | `nodes` |
| `execution_success` | All done | `prompt_id` |
| `execution_error` | Failure | `exception_type`, `exception_message`, `traceback`, `node_id` |
| `execution_interrupted` | Cancelled | `prompt_id` |

Binary frames: type `1` = preview image (`[type:4][image_type:4][data]`, image_type 1 JPEG, 2 PNG); type `3` = text (`[type:4][nid_len:4][nid][text]`); type `4` = preview with JSON metadata (`[type:4][meta_len:4][json][image]`).

## Payload

```json
{"prompt": {"3": {"class_type": "KSampler", "inputs": {"seed": 42, "steps": 20, "cfg": 7.5,
   "sampler_name": "euler", "scheduler": "normal", "denoise": 1.0,
   "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["5", 0]}}},
 "client_id": "unique-uuid",
 "extra_data": {"api_key_comfy_org": "only for paid partner API nodes"}}
```

`extra_data.api_key_comfy_org` is needed only when a workflow calls paid partner API nodes (`run_workflow.py --partner-key`). Those nodes send data to a third party and cost money; ask first.

## Manager endpoints (optional, ComfyUI-Manager installed)

```bash
curl -s -X POST http://127.0.0.1:8188/manager/queue/install -H 'Content-Type: application/json' \
  -d '{"git_url": "https://github.com/<owner>/<node-repo>.git"}'     # review the repository first
curl -s http://127.0.0.1:8188/manager/queue/status
curl -s -X POST http://127.0.0.1:8188/manager/queue/install_model -H 'Content-Type: application/json' \
  -d '{"url": "https://<hub>/<model>.safetensors", "path": "models/checkpoints", "filename": "<model>.safetensors"}'
```

## Hosted cloud (optional, paid, explicit approval only)

The same surface exists on the vendor's hosted cloud; the scripts detect it from `--host` (base URL in `scripts/_common.py`, `DEFAULT_CLOUD_HOST`) and route automatically. Differences that matter when calling it by hand:

| Local | Hosted cloud |
|---|---|
| No path prefix | `/api/...` prefix |
| No auth | `X-API-Key` header from `$COMFY_CLOUD_API_KEY`; WebSocket uses `&token=` |
| `/history` | `/api/history_v2` (or `/api/jobs/{id}` for the full job) |
| `/models/<folder>` returns `["a.safetensors"]` | `/api/experiment/models/<folder>` returns `[{"name": ...}]`; a 404 with `folder_not_found` means empty folder |
| `/view` returns bytes | `/api/view` returns 302 to a signed storage URL; never forward the API key there (the scripts strip it) |
| `clientId` filters WebSocket events | `clientId` ignored; filter by `prompt_id` |
| Output key `videos` | Output key `video` |

Free accounts cannot submit, upload or download (403 on `/api/prompt`, `/api/view`, `/api/upload/*`, `/api/object_info`); concurrency depends on the plan. Error types in `execution_error`: `ValidationError`, `ModelDownloadError`, `ImageDownloadError`, `OOMError`, `InsufficientFundsError`, `InactiveSubscriptionError`.
