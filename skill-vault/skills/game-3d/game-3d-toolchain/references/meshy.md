# Meshy stage

Paid stage. Every `create` spends credits; estimates come from the CLI, not from memory.

## Runner

`meshy` if it is on PATH and reports 0.4.x, otherwise:

```bash
npm exec --yes --package=meshy-cli@0.4.0 -- meshy <command>
```

Business commands take `--output-schema v1 --format json --no-update-check`. Sign-in is `meshy auth login --device`; the browser approval stays with the user.

## Cost gate (before any create)

1. Estimate the whole chain, not one step:
   ```bash
   meshy make "MODEL_DESCRIPTION" --dry-run --output-schema v1 --format json --no-update-check
   ```
   Read `steps[]` and `estimated_credits`.
2. Check the balance: `meshy balance --output-schema v1 --format json --no-update-check`.
3. Tell the user the chain, the estimated credits and the balance; apply the host's budget rule for paid calls; wait for an explicit yes.
4. A new stage, a second variant or a rerun is a new cost and needs a new yes.

## Common chains for games

| Goal | Chain |
|---|---|
| Prop from text | `text-to-3d create --mode preview` then `--mode refine --preview-task-id ID --enable-pbr true` |
| Prop from a concept image | `image-to-3d create --image-url PATH --should-texture true --enable-pbr true` |
| Low-poly game mesh | `image-to-3d ... --model-type smart-topology --target-polycount N` or `remesh create --input-task-id ID --topology triangle --target-polycount N` |
| Character with rig | textured model, then `rigging create --input-task-id ID --height-meters 1.7`, optional `animate create --rig-task-id ID --action-id ID` |

Always pass `--target-formats glb --async`, keep the returned task id, then `wait` on that task. Do not submit twice after a timeout; follow the CLI's troubleshooting for unknown submissions.

## Download

```bash
meshy download --task-json "PROJECT_DIR/task_ID.json" --model-format glb --output "STAGING/<Name>.glb" --project "PROJECT_DIR" --stage delivered --workspace "WORKSPACE" --output-schema v1 --format json --no-update-check
```

Download to a staging folder outside the Unity `Assets/` tree; Blender reads it from there. Report `consumed_credits` from the finished task.
