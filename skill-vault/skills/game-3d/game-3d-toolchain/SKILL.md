---
name: game-3d-toolchain
description: "Run the Meshy, Blender and Unity toolchain for game 3D assets: generate, clean up, import, verify. TR: 3D asset hattı, Meshy Blender Unity, modeli oyuna aktar."
metadata:
  source: "z2o-vault:gamedev"
  runtime: "antigravity"
---

# Game 3D toolchain

Move a 3D game asset through Meshy (generate), Blender (clean up and export) and Unity (import and place) over their local MCP servers and CLIs, and prove each hand-off with a check.

## When to use

- A game needs a new 3D prop, character or environment piece generated from text or images and placed in a Unity scene.
- An existing model (GLB, FBX, OBJ, a Meshy task) has to be cleaned up, scaled, decimated, given LODs or re-exported before it goes into Unity.
- A studio skill (`/asset-spec`, `/prototype`, `/team-level`, `/art-bible`) reaches the point where a spec has to become a real asset in the engine.
- The user asks whether Blender, Unity or Meshy are connected and ready.

## When not to use

- Pure design or documentation work with no asset yet: `/asset-spec` and `/art-bible` write the spec first.
- Godot or Unreal projects: the Blender and Meshy stages apply, but the Unity stage does not; export to the engine's own import folder by hand.
- Physical 3D printing: use the Meshy printing skill.
- 2D sprites, UI or audio.

## Requirements

| Tool | What it needs | Paid |
|---|---|---|
| Blender 5.1+ | Blender Lab MCP add-on enabled and started; `blender` MCP server registered (`uv --directory <blender_mcp>/mcp run blender-mcp`) | No |
| Unity 6+ | Unity CLI (`unity`), an active license, the project's `com.unity.pipeline` package; `unity` MCP server registered (`unity mcp`) | No (Personal license) |
| Meshy | `meshy-cli` 0.4.0 via `npm exec`, a signed-in session (`meshy auth login --device`) | Yes, credits per task |

Meshy is the only paid stage. Skip it when the user supplies a model or a free source (their own Blender work, a licensed asset).

## Steps

1. **Preflight.** Run the read-only check and read every `next:` line:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/game-3d-toolchain/scripts/toolchain_check.py" --unity-project "<unity project root>"
   ```
   Stop at the first stage you need that is not `ready`/`signed-in` and give the user its `next:` line. Inside a restricted shell sandbox `unity status` can report no Editor even when one is open: say so and ask before concluding the Editor is down.
2. **Agree the asset contract** before any paid call: name, intended use (hero, prop, background), triangle budget, real-world height in meters, pivot (bottom center for props and characters), texture size, rig yes or no, target folder (default `Assets/Art/Models/<Name>/`). Take these from `design/` or `/asset-spec` output when it exists; otherwise ask once.
3. **Generate (Meshy, paid).** Follow [references/meshy.md](references/meshy.md): dry-run estimate with `meshy make ... --dry-run`, check `meshy balance`, state the estimated credits and the host's budget rule, wait for an explicit yes, then submit once with `create --async` and `wait` on that task. Download GLB into a staging folder outside `Assets/`. Never rerun a paid stage without a new yes.
4. **Clean up (Blender MCP).** Follow [references/blender.md](references/blender.md): import the GLB, inspect with `get_objects_summary` and `get_object_detail_summary`, then fix scale to the contract height, apply transforms, set the pivot, decimate to the triangle budget, create LOD meshes when asked, name objects `<Name>`, `<Name>_LOD1` and materials `M_<Name>`. Export FBX (or GLB) to the staging folder, not into `Assets/`. Inspect before any destructive change and keep the original GLB.
5. **Import and place (Unity MCP).** Follow [references/unity.md](references/unity.md): `asset_import` the staged file into the target folder, set import settings when needed (animation type for rigs), instantiate the model with `script_eval` (`prefab_instantiate` refuses model files), `prefab_create` next to the model, then save the scene.
6. **Verify in the engine.** `scene_get_hierarchy` shows the instance; `capture_scene_view` gives a picture to look at; `console_get` shows no import errors. Report the triangle count, file paths, prefab path and Meshy credits actually consumed.

## Verification

- Preflight JSON shows every stage used as `ready` or `signed-in`.
- The exported file exists at the contract path and its triangle count is at or under budget (the triangle-count snippet in [references/blender.md](references/blender.md), run with `execute_blender_code` after decimation; `get_object_detail_summary` has no triangle field).
- Unity: the prefab asset exists, the scene hierarchy lists the instance, the console has no new errors after import, and a scene-view capture was taken and looked at.
- Meshy: `consumed_credits` reported from the finished task, or stated as unknown.

## Pitfalls

- **Scale.** Blender works in meters; FBX export without `apply_unit_scale` and `Apply Transform` arrives 100x off in Unity. Fix scale in Blender, keep Unity's scale factor at 1.
- **Axes.** Blender is Z-up, Unity Y-up. Export FBX with forward `-Z`, up `Y`, or GLB (glTF is Y-up by spec).
- **Pivot.** Meshy models are centered on the bounding box; props end up half under the floor until the origin is moved to the bottom center.
- **Destructive edits.** Decimate and apply only on a duplicate or after saving the source; the Blender MCP runs model-written Python without guards.
- **Rig and animation.** Meshy rigs come as GLB with an armature; import as Humanoid only when the bone map validates, otherwise Generic.
- **Meshy cost.** A preview, a refine, a retexture, a remesh and a rig are separate charges. Quote the chain, not one step.
- **Unity Safe Mode.** A compile error blocks the Pipeline package; `unity status` shows the Editor as unreachable. Fix the C# error first.
- **Untextured imports.** A mesh without a material shows Unity's default material; assign a URP Lit material or bring textures through the Meshy PBR stage.
- **Licensing.** An Editor that exits right after launch with code 198 has no license; a TLS error during activation is usually a local network filter, not the account.

## References

- [references/meshy.md](references/meshy.md): commands, cost gate, download and formats.
- [references/blender.md](references/blender.md): MCP tool order, cleanup snippets, export settings.
- [references/unity.md](references/unity.md): MCP tool order, import settings, prefab and verification.
