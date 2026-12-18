import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";
import { Box3, Matrix4, Mesh, Points, Triangle, Vector3 } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { worlds, type Realm } from "../src/atlas/catalog.ts";
import { animateRealm } from "../src/atlas/environment.ts";

const folder = new URL("../public/atlas/realms/", import.meta.url);
const series = (prefix: string, n: number) => Array.from({length: n}, (_, i) => prefix + i);

// Verify the authored motion contracts, including quieter details. A particle
// system moving in front of a broken pivot must not count as a moving landmark.
const pivots: Record<Realm, string[]> = {
  "river-town": ["MillWheel"],
  "great-hall": ["Pendulum"],
  "ski-resort": ["GondolaA", "GondolaB"],
  shrine: ["Petals", "Bell"],
  "storm-plains": [...series("Orbiter_", 3), ...series("Rotor_", 6), "Drifter_Sparks"],
  frostfire: ["Drifter_Embers", "Drifter_Ash"],
  "sun-dunes": ["Cascade"],
  starfall: ["Orbiter_Armillary"],
  "sky-harbor": ["Drifter_Flagship", "Drifter_Cutter", "Drifter_Gulls"],
  clockwork: ["GearA", "GearB", "GearC", "MinuteHand", "HourHand"],
  coral: [...series("Drifter_Manta", 3), ...series("Drifter_School", 4), "Drifter_Bubbles"],
  "moon-garden": ["Drifter_Fireflies"],
  glasshouse: ["Swallowtails"],
  "pirate-cove": ["Drifter_Galleon", "Drifter_Dinghy", "Drifter_Glints"],
  honeyvale: series("Bee_", 5),
  "cloud-library": series("FlyingBook_", 4),
  "autumn-fair": ["Carousel"],
  "toy-railway": ["Locomotive", "Airplane"],
  "crystal-forge": [...series("Rotor_Gear", 4), "Drifter_Hammer", "Drifter_Cinders"],
  aurora: ["Drifter_NorthernLights", "Drifter_Longship", "Drifter_Snowfall"],
  opera: ["MoonBackdrop", "WaveFront", "WaveBack"],
  "dragon-bones": ["Drifter_Dust", "Drifter_Falcons"],
  "sugar-isles": series("WaferBoat_", 5),
  "jungle-temple": ["Drifter_Foam-1", "Drifter_Foam1"],
};

test("the 24 atlas realms each have one matching standalone GLB", () => {
  const names = worlds.map(([name]) => name).sort();
  assert.equal(names.length, 24);
  assert.deepEqual(names, Object.keys(pivots).sort());
  assert.deepEqual(readdirSync(folder).filter(f => f.endsWith(".glb")).sort(),
    names.map(name => name + ".glb"));
});

// Check the entire 36 × 36 footprint, including empty space between tiles.
// In makeTile the enamel rim reaches 0.42 below the board height of 12.8.
const floor = 12.8 - .42;
const volume = new Box3(new Vector3(-18, floor, -15.5), new Vector3(18, floor, 20.5));

function checkGeometry(node: Mesh | Points, label: string) {
  const {geometry, matrixWorld} = node;
  const position = geometry.getAttribute("position");
  assert.ok(position?.count > 0 && position.itemSize === 3, label);
  const point = new Vector3();
  const bounds = new Box3();
  for (let i = 0; i < position.count; i++) {
    point.fromBufferAttribute(position, i).applyMatrix4(matrixWorld);
    if (!Number.isFinite(point.x + point.y + point.z)) assert.fail(label + " invalid position " + i);
    bounds.expandByPoint(point);
    if (point.y >= floor && Math.abs(point.x) <= 18 && point.z >= -15.5 && point.z <= 20.5) {
      assert.fail(label + " intrudes above the board underside at " + point.toArray());
    }
  }
  if (node instanceof Points || bounds.max.y < floor) return;

  // A large face can cross the board even with all three vertices outside it.
  // Test the actual triangles against a box extending above this mesh.
  volume.max.y = bounds.max.y + 1;
  if (!bounds.intersectsBox(volume)) return;
  const indices = geometry.index;
  const count = indices?.count ?? position.count;
  const face = new Triangle();
  function vertex(v: Vector3, i: number) {
    v.fromBufferAttribute(position, indices ? indices.getX(i) : i).applyMatrix4(matrixWorld);
  }
  for (let i = 0; i < count; i += 3) {
    vertex(face.a, i);
    vertex(face.b, i + 1);
    vertex(face.c, i + 2);
    if (Math.max(face.a.y, face.b.y, face.c.y) >= floor && volume.intersectsTriangle(face)) {
      assert.fail(label + " triangle " + i / 3 + " intersects the board footprint");
    }
  }
}

for (const [slug] of worlds) {
  test(slug + " geometry, motion and board clearance over one minute", async () => {
    const file = readFileSync(new URL(slug + ".glb", folder));
    assert.equal(file.toString("ascii", 0, 4), "glTF");
    assert.equal(file.readUInt32LE(4), 2);
    assert.equal(file.readUInt32LE(8), file.length);
    const {scene} = await new GLTFLoader().parseAsync(Uint8Array.from(file).buffer, "");
    const animate = animateRealm(scene, slug);
    const moved = new Set<string>();
    const pulses = new Map<string, Set<number>>();
    const checked = new Map<Mesh, Matrix4>();
    let calls = 0, triangles = 0;

    for (let seconds = 0; seconds <= 60; seconds += 2) {
      animate(seconds);
      scene.updateMatrixWorld(true);
      scene.traverse(node => {
        const label = slug + " " + (node.name || node.type) + " at " + seconds + "s";
        assert.ok(node.matrixWorld.elements.every(Number.isFinite), label);
        if (!(node instanceof Mesh || node instanceof Points)) return;
        if (!seconds) {
          calls += Array.isArray(node.material) ? node.geometry.groups.length : 1;
          if (node instanceof Mesh) {
            const count = node.geometry.index?.count ?? node.geometry.attributes.position.count;
            assert.equal(count % 3, 0, label);
            triangles += count / 3;
          }
        }
        if (node.name.startsWith("Bolt_")) {
          const samples = pulses.get(node.name) ?? new Set<number>();
          assert.ok(node.material.transparent && Number.isFinite(node.material.opacity), label);
          samples.add(node.material.opacity);
          pulses.set(node.name, samples);
        }
        // Reuse the clearance result for static scenery only. World matrices
        // include parent transforms. Runtime particle buffers change in place.
        if (node instanceof Mesh) {
          const previous = checked.get(node);
          if (previous?.equals(node.matrixWorld)) return;
          if (previous) moved.add(node.name);
          checked.set(node, node.matrixWorld.clone());
        }
        checkGeometry(node, label);
      });
    }
    assert.ok(calls > 0 && calls < 60, calls + " draw calls");
    assert.ok(triangles > 0 && triangles < 120_000, triangles + " triangles");
    for (const name of pivots[slug]) assert.ok(moved.has(name), name + " missing or stationary");
    if (slug === "storm-plains") {
      for (const name of series("Bolt_", 3)) {
        assert.ok((pulses.get(name)?.size ?? 0) > 1, name + " missing or stationary");
      }
    }
  });
}
