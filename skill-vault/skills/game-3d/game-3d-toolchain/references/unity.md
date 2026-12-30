# Unity stage

Tools come from the `unity` MCP server (Unity CLI `unity mcp`), which drives the open Editor through the project's `com.unity.pipeline` package. Check `unity status` shows the project as `ready` first.

## Order

1. Import from staging (copies into the project and imports):
   - `asset_import` with `source` = absolute staging path, `path` = `Assets/Art/Models/<Name>/<Name>.fbx`. Use `dry_run: true` first when the folder may already hold the asset; overwriting needs `confirm: true`.
2. Import settings when needed: `asset_set_import_settings` with `asset` = the path and the importer properties as a JSON string in its settings field, for example `{"globalScale": 1, "animationType": 3}` (3 = Humanoid, 2 = Generic). Use `dry_run: true` to see which keys are known.
3. Place it in the scene. `prefab_instantiate` refuses a model file ("is not a prefab asset"); instantiate the model with `script_eval`:
   ```csharp
   var model = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>("Assets/Art/Models/<Name>/<Name>.fbx");
   var go = (UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(model);
   go.name = "<Name>";
   var b = go.GetComponentInChildren<UnityEngine.Renderer>().bounds;
   return $"{go.name} size={b.size} min.y={b.min.y:F3} scale={go.transform.localScale}";
   ```
   The returned size and `min.y` prove scale and pivot.
4. `prefab_create` with `source` = `/<Name>` (hierarchy path) and `path` = `Assets/Art/Models/<Name>/<Name>.prefab`. Later placements use `prefab_instantiate` on this prefab.
5. Position with `gameobject_set_transform` when the spec gives a location.
6. Save: an untitled scene needs `scene_save` with a path first; otherwise `editor_save_all`.

## Verify

- `scene_get_hierarchy`: the instance is listed.
- `console_get` with `level: warn`: no new import errors (note the cursor before the import, read after).
- `capture_scene_view` (for example 640x360): look at the image; an untextured import shows the default material.

## Without the MCP server

`unity command`, `unity list` and `unity status` from the Unity CLI reach the same Editor; the `unity-cli` skill of the Unity plugin documents them.
