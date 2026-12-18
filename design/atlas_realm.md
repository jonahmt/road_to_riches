# Atlas architecture and gardens

The nine settings in [artifacts/atlas/realm](../artifacts/atlas/realm) are standalone Blender scenes. They share a floor origin, camera orientation and color pipeline. The board, playable pieces, lights and rules remain separate. Each exported [GLB](../web/public/atlas/realms) contains only scenery and named motion pivots.

Compare the [landmark views](../artifacts/atlas/realm/contact.jpg), [overhead views](../artifacts/atlas/realm/contact-overhead.jpg) and [close gameplay views](../artifacts/atlas/realm/contact-play.jpg). Each sheet uses the order below, left to right and top to bottom. The renders show the background by itself at rest.

| Setting | Triangles | Primitives | Clearance | Animated parts |
| --- | ---: | ---: | ---: | --- |
| [Willow Quays](../artifacts/atlas/realm/river-town.png) | 92,691 | 9 | 3.12 | The flour mill’s `MillWheel` turns between the arched bridges. |
| [Hall of the Crown](../artifacts/atlas/realm/great-hall.png) | 89,224 | 6 | 6.91 | `Pendulum` swings above the throne beneath the rose window. |
| [Snowbell Summit](../artifacts/atlas/realm/ski-resort.png) | 69,847 | 10 | 2.29 | `GondolaA` and `GondolaB` travel in opposite directions over the slalom run. |
| [Shrine of Spring](../artifacts/atlas/realm/shrine.png) | 98,222 | 7 | 3.42 | `Petals` drift around the carp pond and `Bell` swings under the main roof. |
| [The Brass Quarter](../artifacts/atlas/realm/clockwork.png) | 68,032 | 11 | 2.14 | `GearA`, `GearB` and `GearC` drive the tower below `MinuteHand` and `HourHand`. |
| [The Lily Palace](../artifacts/atlas/realm/glasshouse.png) | 103,294 | 7 | 2.42 | `Swallowtails` circle the lily basins in the open conservatory. |
| [Amberleaf Fair](../artifacts/atlas/realm/autumn-fair.png) | 110,753 | 6 | 3.53 | `Carousel` carries nine carved horses around the central pole below a fixed canopy. |
| [The Nursery Express](../artifacts/atlas/realm/toy-railway.png) | 33,372 | 6 | 2.61 | `Locomotive` carries three cars on an orbit with radius 12 while `Airplane` flies the opposite way. |
| [The Velvet Stage](../artifacts/atlas/realm/opera.png) | 62,104 | 8 | 4.33 | `WaveFront` and `WaveBack` slide beneath the two sailing ships as `MoonBackdrop` revolves. |

## Meshes and pivots

The builders in [studio.py](../artifacts/atlas/realm/studio.py) construct explicit polygons and batch geometry by visual layer. Each layer remains a selectable mesh in Blender. A seven-ray hemisphere samples nearby geometry once per vertex. The resulting contact shade and painted face colors are stored in a corner attribute named `Gouache`. A single matte material reads this attribute in Blender. glTF uses `COLOR_0` with flat normals and no texture downloads.

Place the scenery at unit scale. Blender uses X east, Y north and Z up. glTF uses X east, Z south and Y up. Pivots are translations with no initial rotation or parent scaling. [Runtime motion](../web/src/atlas/environment.ts) rotates the wheel, clock hands, gears, pendulum, bell and moon around local Z. The gears have 24, 16 and 12 teeth. Their angular velocities must retain the ratio +1 to −1.5 to −2. Clock hands have a 12 to 1 speed ratio. The gondolas travel along ±(17, 1.7, −8.5) relative to their respective origins. The waves slide along X. Remaining moving meshes rotate around local Y. All motion is external to the GLBs.

## Rebuild and checks

Run from the repository root with Blender 4.5.3 on the path. The full build renders three perspectives per scene, sequentially using two threads. For one setting, substitute its slug for `all` and omit `sheet`. Use `nopic` in place of `angles sheet` for meshes and editable sources only. The central stage proof is saved alongside each blend. The two alternate camera renders are intermediate files in `.runtime/atlas-realm`.

```sh
blender -b --factory-startup -t 2 --python-exit-code 1 --python artifacts/atlas/realm/make.py -- all angles sheet
python3 artifacts/atlas/realm/check.py
```

[check.py](../artifacts/atlas/realm/check.py) reads binary buffers directly. It verifies the pivot names, identity transforms, vertex colors, triangle count below or equal to 120,000, and fewer than 60 mesh primitives per GLB. It clips every static triangle to a padded footprint spanning X from −18.5 to 18.5 and Z from −16 to 21. The height limit there is 11.6. Clearance in the table is a conservative lower bound measured from the tile underside at Y = 12.38. The check also excludes tall scenery on the southern approach above a sightline rising 32° from the front edge. It bounds the vertical sweep of rotating parts and the upper cable endpoint of each gondola. Recheck these bounds if the board, camera path or motion amplitudes change.
