# Blender stage

Tools come from the `blender` MCP server. Prefer the summary tools; use `execute_blender_code` for operators and return a `result` dict, not prints. The add-on runs model-written Python without guards: inspect first, change second.

## Order

1. `get_objects_summary`: scene, collections, what is already there. Never assume an empty scene.
2. Import the source:
   ```python
   bpy.ops.import_scene.gltf(filepath=SRC)   # GLB/glTF from Meshy
   ```
3. `get_object_detail_summary` on the imported object: dimensions, modifiers, materials. It has no triangle field; count triangles with the snippet below through `execute_blender_code`.
4. Clean up (one call per step, re-read state after each):
   - scale to the contract height, then `bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)`;
   - pivot to bottom center: put the 3D cursor at the world bounding-box center in X/Y and its minimum Z, run `bpy.ops.object.origin_set(type='ORIGIN_CURSOR')`, then `obj.location = (0, 0, 0)`:
     ```python
     from mathutils import Vector
     bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
     bpy.context.scene.cursor.location = (sum(v.x for v in bb) / 8, sum(v.y for v in bb) / 8, min(v.z for v in bb))
     ```
   - decimate on a duplicate: add a `DECIMATE` modifier, set `ratio`, apply, recount triangles until at or under budget;
   - LODs: duplicates named `<Name>_LOD1`, `<Name>_LOD2` with lower ratios;
   - names: object and mesh `<Name>`, materials `M_<Name>`.
5. Export (select only what ships):
   ```python
   bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True,
       apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
       axis_forward='-Z', axis_up='Y', bake_space_transform=True,
       object_types={'MESH'}, use_mesh_modifiers=True)
   # rigged: object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False
   # glTF alternative: bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True)
   ```
   Export to the staging folder; the Unity stage imports from there.
6. `render_viewport_to_path` or `get_screenshot_of_window_as_image` for a visual check before hand-off.

## Triangle count

```python
tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
```

These export settings were checked end to end: a 0.5 m cube with its origin at the bottom arrives in Unity as size 0.5 m, `bounds.min.y = 0`, scale 1.
