# Spatial data (GeoPandas 1.x)

Tested against GeoPandas 1.2: Python 3.11+, NumPy 2, Shapely 2.1+, pyproj 3.7+, pyogrio 0.8+.

Treat exact coordinates, addresses, parcels, trajectories and small-area joins as sensitive: report counts, categories and coarse extents; generalize before publication. Never load URLs, cloud URIs, GDAL `/vsi*` paths or archives, and never geocode addresses without explicit approval. Native geospatial libraries (GDAL, GEOS, PROJ) are a trust boundary: process untrusted files in a sandbox and record versions.

## Eight correctness gates
1. Identity and provenance: source layer, stable feature key, duplicate IDs, row count, geometry column, content hash.
2. Geometry state: count null, empty, invalid, mixed, Z/M and collapsed geometries separately. `None` is missing; an empty geometry is a real value.
3. CRS semantics: require CRS metadata. `set_crs()` assigns a label; `to_crs()` transforms coordinates. Never guess a CRS from coordinate ranges.
4. Units and operation: GeoPandas is planar. Never use geographic degrees directly for buffer, distance, area, nearest joins or tolerances; pick a suitable local or equal-area projected CRS or a geodesic method. Web Mercator is not a measurement CRS.
5. Transform quality: check axis order (use `always_xy=True` for coordinate arrays), area of use, datum pipeline, accuracy; keep PROJ network grid download off unless approved.
6. Topology and precision: validate before and after repair or overlay; `make_valid` can change geometry type; `set_precision` uses CRS units and can collapse features.
7. Cardinality: declare one-to-one, one-to-many or many-to-many before `merge`, `sjoin`, `sjoin_nearest`, then audit unmatched and multiplied rows. `sjoin_nearest` returns all equidistant matches. Predicates are directional (`within` is not `contains`; `intersects` includes boundary contact).
8. Output contract: new output path, stable feature ID, documented schema, CRS and encoding; reopen and compare counts and types. GeoParquet: missing `crs` key means OGC:CRS84, explicit null means unknown. GeoPandas 1.2 writes GeoParquet schema 1.1.0 by default; pass `schema_version="1.0.0"` for an older consumer. GeoArrow encoding and bbox covering need 1.1.0 or later. PostGIS: parameterized SQL, `if_exists="fail"` by default.

## Antimeridian
`to_crs()` treats segments as straight in the source CRS. Geometries crossing 180 degrees or a projection boundary can wrap badly: detect crossings, split or unwrap in a geographic representation, densify, transform parts, then validate.

## Migration from GeoPandas 0.x
Shapely 2 only; pyogrio replaces Fiona (set `engine=` explicitly); `sjoin(op=)` becomes `predicate=`; `unary_union` becomes `union_all()`; `sindex.query_bulk` becomes `sindex.query`; `read_file(include_fields=)` becomes `columns=`; never assign `.crs` to override metadata. In 1.2: `buffer(resolution=)` becomes `quad_segs=`, `use_pygeos` is gone, `sample_points` takes `rng=` (not `seed=`); recheck plot styling after the plotting rewrite.

## Maps
Label units, classification method, missing data, normalization and date. `explore()` can expose all attributes and contact tile servers: generalize first, use `tiles=None`, `tooltip=False`, `popup=False` for local drafts.

## Local audit CLIs (`scripts/spatial/`)
Deterministic, local-only, bounded; imports are lazy so `--help` works without the stack; output has no coordinates or record IDs.
```
python3 scripts/spatial/vector_inventory.py --help
python3 scripts/spatial/crs_reprojection_plan.py --source-crs EPSG:4326 --target-crs EPSG:32631
python3 scripts/spatial/geometry_validity_report.py data.gpkg
python3 scripts/spatial/spatial_join_audit.py points.gpkg zones.gpkg --predicate within --left-id point_id --right-id zone_id
python3 scripts/spatial/export_plan.py data.gpkg result.parquet --format geoparquet --schema-version 1.0.0 --stable-id-column feature_id --id-unique-verified
python3 scripts/spatial/sensitive_coordinates_checklist.py --public-output --precise-points --contains-addresses
```
`export_plan.py` defaults to the widely readable schema 1.0.0; pass `--schema-version 1.1.0` when every consumer supports it. Requires geopandas, shapely, pyproj, pyogrio for the runtime checks.
