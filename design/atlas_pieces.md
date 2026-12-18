# Atlas miniatures

The source for these 48 original miniatures lives in
[`artifacts/atlas/pieces`](../artifacts/atlas/pieces). Each collection has an
editable Blender scene and a labeled contact sheet. The scene camera shows
the pieces at 58° elevation, except for the dice at 34° to show the decorated
one face. Ink strokes, banners, colored panels and pip inlays are polygon
geometry. The Blender materials add a wash to the render. The game uses
vertex colors with lighter variation so it needs no external textures.

| Collection | Contents | Models | Triangles per model |
| --- | --- | ---: | ---: |
| [Cabinet](../artifacts/atlas/pieces/cabinet.png) | 12 special squares, four current-suit dials, six additional plot studies | 22 | 436–2,918 |
| [Curios](../artifacts/atlas/pieces/curios.png) | Chest, hourglass, egg, bottled ship, book, catapult, well, drawbridge, owl and feather | 10 | 678–3,600 |
| [Vehicles](../artifacts/atlas/pieces/vehicles.png) | Carriage, carpet, gondola, minecart, sleigh, airship, locomotive and longship | 8 | 1,620–4,424 |
| [Dice](../artifacts/atlas/pieces/dice.png) | Ivory, royal, fire, glacier, floral, celestial, haunted and mechanical d6 | 8 | 1,214–1,592 |

The [catalog](../web/src/atlas/catalog.ts) maps square types to model names.
The live plot models cover the vacant sign, checkpoint and tax office.
Circus, balloonport, shrine, home, woodshop and pet shop are concept art.
Curios, vehicles and dice are display assets. This collection adds no
construction rules, movement options or randomness.

## Runtime contract

The web build serves each slug as `/atlas/pieces/<slug>.glb` and its
transparent 180 × 146 thumbnail as `/atlas/plates/<slug>.png`. Each GLB
contains one mesh with one or two material primitives. The camera, floor,
lighting, display rotation and labels stay in the master. The 48 GLBs
together occupy about 6.2 MB before transfer compression.

Models rest at Y = 0 with their horizontal bounding boxes centered at the
origin. Width, height and depth fit within 2.95 × 2.70 × 2.12 board units.
Blender's −Y front becomes +Z after export. Vehicle bows and bumpers point
along +X, with a 19° turn toward the viewer only in the previews.

| Material | Usage |
| --- | --- |
| `Paint` | Fixed vertex colors on every miniature. Keep the material white. |
| `Owner` | Eight developed plots and all vehicles. Replace the neutral `#99a4b0` with a player color. In Blender, adjust the object's display color for the rendered preview. |
| `Portal` | Backstreet and doorway spirals. Replace the default `#56cfff` with the square's six-digit color override. |
| `Glass` | Hourglass and bottle. Preserve glTF alpha blending. |
| `Pips` | The 21 separate dots on each cosmetic die. Preserve their vertex colors. |

All dice share a 2 × 2 × 2 envelope with flat symmetric landing rims.
Illustrations and pips sit below those rims. For rotation about the center
use the local pivot (0, 1, 0). For a physics preview use a uniform cube
collider. The visual layers have no mass. Face normals follow
[`TrodainDie.tsx`](../web/src/trodain/TrodainDie.tsx), with +Z/−Z showing
1/6, +Y/−Y showing 2/5 and +X/−X showing 3/4.

## Rebuild and verify

From the repository root, use Blender 4.5 with its bundled glTF exporter.
The following loop regenerates the four collections in sequence. It
overwrites the generated masters, so save hand edits separately first.

```sh
for collection in cabinet curios vehicles dice; do
  blender -b --factory-startup -t 2 --python-exit-code 1 --python artifacts/atlas/pieces/build.py -- "$collection"
  blender -b --factory-startup -t 2 --python-exit-code 1 --python artifacts/atlas/pieces/build.py -- "$collection" plates
done
node --test web/tests/atlasPieces.test.ts
```

Add `draft` after the collection name for a low-sample proof in
`.runtime/piece-review`. Add `low` or `top` to that proof for the 26° or 82°
inspection views. The `master` option rebuilds just the editable scene.
The `plates` option rebuilds only thumbnails and checks their transparent
margins. The full build reopens each saved master, checks GLB bounds and
material slots, and matches exported triangle counts to the Blender meshes.
The web tests load every model through Three.js, verify mapping and tint
behavior, and count the connected pip discs on each of the six die faces.
