# Royal Atlas

The Atlas lets artists check the new 3D models in the game renderer, compare them at tile size and audition each location's music. All 24 environments fit the existing 29-square courtyard route. They are scenery choices. The server still owns the route, events, supported developments, dice and prices.

[Illustrated guide](../artifacts/atlas/Worlds.pdf) · [Listening reel](../artifacts/atlas/music/Atlas.m4a) · [Score book and loop tests](atlas_music.md) · [Miniature inventory](atlas_pieces.md)

![The 24 worlds in gallery order](../artifacts/atlas/Worlds.jpg)

## Open and inspect

Run `venv/bin/python scripts/play_trodain.py` from the repository root. Open `/atlas` on the web port it prints (normally [5187](http://127.0.0.1:5187/atlas)). A standalone Vite server can also display the collection. Playing a match requires the game server.

| Control | Action |
| --- | --- |
| A / D, left / right | Previous and next item, wrapping at the ends |
| W / S, up / down | Cycle between views |
| Q / E | Switch between Worlds and Miniatures |
| I | Open the thumbnail index. Move with WASD and select with Space or Enter. Escape closes it. |
| C | Cycle the configurable colors of a miniature |
| M | Start or pause the soundtrack |
| Drag, scroll, + / − | Orbit and zoom |
| 0 or Escape | Reset the camera outside the index |

Space activates a focused button and cycles the view from the canvas. Use the motion button for a still composition. Motion starts paused when reduced motion is requested. The URL records the selected object. For example, `/atlas#shrine` and `/atlas#piece/shrine` refer to the location and the miniature respectively.

**Worlds** opens on scenery alone. Board overlays the current showcase with its actual shop models and labels at 58°. Specials replaces a dozen shops on a private display copy with examples of the additional square types. **Open board** opens the existing client at `/trodain?realm=<slug>`. It uses the chosen art, title and score, with the original playable board and session flow. The default `/trodain` and unknown slugs keep the castle and its original score.

**Miniatures** shows the active model flanked by its neighbors. Close-up is a lower inspection angle. On tile uses the court's actual enamel rim and label renderer. Owner and portal swatches apply only to instances. The download link provides the original neutral GLB, including its named material slots.

The 3D court loads a special piece only when that square appears. A late model fills its existing tile, with the current owner, portal color or suit. The two playable developments remain Checkpoint and Tax Office. Other plot concepts, curios, vehicles and dice are visual studies. The approved flat Boon, Take a Break and Venture icons, existing shops, characters and suit pieces remain available.

## Assets and motion

[Catalog](../web/src/atlas/catalog.ts) owns the allowlist, titles, fog colors and model mapping. [Environment](../web/src/atlas/environment.ts) binds motion to named transforms in the exported files. The gallery and the live court share this function. Keep the GLBs Y up with +Z facing the player. The board occupies X −18 to 18, Z −15.5 to 20.5. Its underside is at Y 12.38. The scenery is independent of the tile layout.

- [Architectural settings](atlas_realm.md) cover Willow Quays, the great hall, ski resort, shrine, clockwork quarter, glasshouse, autumn fair, nursery railway and opera.
- [Wilderness settings](atlas_wilds.md) cover Thunderfields, the frozen volcano, sky harbor, coral reef, moon garden, pirate cove, crystal forge, northern lights and dragon excavation.
- The six settings below share the [Meridian Blender builder](../artifacts/atlas/meridian/build.py). The script constructs explicit meshes with vertex colors, separate moving parts, a perspective camera and a two-thread render. The saved scenes can be edited independently.

| Scene | Motion | Triangles | Mesh batches |
| --- | --- | ---: | ---: |
| [The Saffron Bazaar](../artifacts/atlas/meridian/sun-dunes.blend) | Fountain cascade and dust | 92,041 | 8 |
| [Starfall Observatory](../artifacts/atlas/meridian/starfall.blend) | Brass armillary around a fixed sun, starlight | 74,254 | 10 |
| [Honeyvale](../artifacts/atlas/meridian/honeyvale.blend) | Five meandering bees, pollen | 81,003 | 10 |
| [The Cloud Archives](../artifacts/atlas/meridian/cloud-library.blend) | Four hovering books, dust motes | 97,970 | 9 |
| [The Sugar Isles](../artifacts/atlas/meridian/sugar-isles.blend) | Five rocking wafer boats | 110,794 | 8 |
| [Temple of Jade](../artifacts/atlas/meridian/jungle-temple.blend) | Twin cascades with moving foam | 61,848 | 7 |

Run Blender 4.5 from the repository root with any subset of the slugs below. Append `render` for the PNGs. The runtime exports are in [realms](../web/public/atlas/realms) and [pieces](../web/public/atlas/pieces). The per-world thumbnails are JPEGs made at 560 px on the longest side. The miniature icons use transparency. The matching filenames have different extensions so the two shrines can coexist.

```sh
blender -b -t 2 --factory-startup --python-exit-code 1 \
  -P artifacts/atlas/meridian/build.py -- sun-dunes starfall honeyvale \
  cloud-library sugar-isles jungle-temple render
sips -Z 560 -s format jpeg -s formatOptions 84 artifacts/atlas/meridian/starfall.png \
  --out web/public/atlas/plates/starfall.jpg
```

## Performance and verification

The gallery uses one WebGL renderer. It aborts stale requests and disposes superseded meshes, materials and textures. A world is 2.32–8.87 MB with 6–23 mesh batches and 33,372–110,794 triangles. Static geometry is batched by material. Small particles use one extra point draw where needed. The 48 individual miniatures total 6.20 MB. The music catalog is metadata only. The audio player fetches one recording on demand, serializes decoding and uses sample-derived loop points after the opening.

From `web`, run `pnpm build` and `node --test --test-concurrency=2 tests/atlas*.test.ts tests/trodainSound.test.ts`. The tests parse the real exports, check the named pivots, bound triangle and draw counts, and test board intersection at two-second intervals through one minute of motion. They also exercise late loads, per-instance colors, dice pips, label clearance, deep links, audio fallback and loop scheduling. The authoring checks in the individual guides provide additional sweep and sound verification.
