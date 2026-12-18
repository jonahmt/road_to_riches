# Wilds scenery for the atlas

These nine settings are independent scenery studies. The board, tiles, sound, lights and gameplay rules stay separate from the meshes. Each world has an editable Blender scene and a 1600 × 900 rendered proof in [artifacts/atlas/wilds](../artifacts/atlas/wilds). The web renderer loads one [GLB](../web/public/atlas/realms) per setting.

## Inventory

Counts below refer to indexed triangles and glTF mesh primitives in the exported background alone. The preview camera sees the landmark from the south. The last column describes the terrain visible between tiles at steeper angles.

| Setting and proof | Triangles | Primitives | Landmark and ground detail |
| --- | ---: | ---: | --- |
| [Storm Plains](../artifacts/atlas/wilds/storm-plains.png) | 58,464 | 23 | Forked lightning hits three ring collectors above mills, flooded ruins and rye. |
| [Frostfire](../artifacts/atlas/wilds/frostfire.png) | 61,898 | 14 | An ice-rimmed caldera feeds a cracked glacier crossed by basalt stepping stones. |
| [Sky Harbor](../artifacts/atlas/wilds/sky-harbor.png) | 108,922 | 8 | Striped airships pass an observatory above hanging gardens and suspended footbridges. |
| [Coral](../artifacts/atlas/wilds/coral.png) | 97,428 | 16 | A pearl shrine overlooks a mosaic tidewheel, rays and gardens of branching coral. |
| [Moon Garden](../artifacts/atlas/wilds/moon-garden.png) | 72,411 | 12 | A crescent rises over willows, glowing mushroom caps, water lilies and a stepping path. |
| [Pirate Cove](../artifacts/atlas/wilds/pirate-cove.png) | 42,276 | 14 | A galleon shelters beside a treasure arch. The trail leads from the beach past a lantern pier. |
| [Crystal Forge](../artifacts/atlas/wilds/crystal-forge.png) | 58,244 | 16 | A giant press stands between furnaces. Ore carts cross molten channels on narrow rails. |
| [Aurora](../artifacts/atlas/wilds/aurora.png) | 45,535 | 11 | A carved longship and stave hall frame the northern lights reflected between ice floes. |
| [Dragon Bones](../artifacts/atlas/wilds/dragon-bones.png) | 45,567 | 9 | A horned skull and curling ribs dwarf the striped tents, specimen grids and map tables of a canyon field camp. |

## Coordinates and performance

The authoring scripts build explicit polygon rings, strips, hulls, cut stones, folded leaves and terrain grids. Each visual layer is a single mesh. The point-domain byte color attribute named `Wash` exports as `COLOR_0`. Facet normals provide the ink-like edge contrast, and separate emissive materials distinguish bright details without a texture dependency. The Blender camera, studio lighting and render settings are added after GLB export.

Blender uses +X east, +Y north and +Z elevation. The glTF export uses +X east, −Z north and +Y elevation. Place the scenery at the origin with unit scale. The intended game surface is at Y = 12.8. For clearance checks the padded board extends over X from −18.5 to 18.5 and Z from −16 to 21. The validator clips each potentially high triangle to that rectangle and rejects geometry above Y = 11.6 within it. This leaves 1.2 units below the playing surface. It also tests the maximum vertical offset and conservative full-circle bounds for rotating parts.

## Runtime motion

The named meshes are separate objects with baked geometry and authored origins. Runtime transforms are relative to those origins. Keep `Rotor_` pivots on the hub and `Orbiter_` pivots at the collector centers. The exporter writes no animation clips.

| Node family | Intended motion in Three.js |
| --- | --- |
| `Rotor_0` through `Rotor_5`, `Rotor_Gear0` through `Rotor_Gear3` | Rotate about local Z. |
| `Orbiter_0` through `Orbiter_2` | Rotate about local Y. |
| `Bolt_0` through `Bolt_2` | Vary opacity on an independent material per bolt. |
| `Drifter_` | Oscillate vertically by up to 0.22 units. This covers ships, fish and rays, the hammer, sky ribbons, fireflies and suspended particles. |

## Rebuild and inspect

Use Blender 4.5 with its bundled glTF exporter. From the repository root, run this example to rebuild only two worlds. Replace `blender` with the application binary path if needed.

```sh
blender -b --factory-startup -t 2 --python-exit-code 1 \
  --python artifacts/atlas/wilds/build.py -- storm-plains aurora
python3 artifacts/atlas/wilds/validate.py
```

Omit the slugs to rebuild all nine sequentially. The scripts use fixed seeds, reset the scene between worlds and cap Cycles at two CPU threads. A normal build replaces the selected Blender sources, gallery PNGs and GLBs. Preserve manual edits separately or carry them into the Python generators before rebuilding.

Use `--check` after the Blender argument separator to generate and validate meshes in memory. Use `--sources-only` to regenerate just the editable scenes with relative paths. Use `--preview` instead to render smaller proofs under `.runtime/atlas-wilds/` without replacing the deliverables. Both preview and full builds render a second 800 × 450 close-up at about 58° elevation in that directory. The standalone Python validator checks all nine exported files for geometry, board clearance, color data, emission, texture independence and the budgets of fewer than 120,000 triangles and 60 primitives per setting.
